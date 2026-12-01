import json
import math
from statistics import fmean

from prefect.input import RunInput
from unitelabs.sdk import get_logger, phase

from shared.steps.plate_reader import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator

from .run_state import PAUSE_TIMEOUT, READ_PARAMETERS, SHAKE_PARAMETERS, WELLS, RunState, utc_now

THRESHOLD = 0.005


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Transfer and read plate")
async def phase_read(state: RunState, run_id: str) -> None:
    logger = get_logger()
    state.operation = "extend carrier for loading"
    state.carrier = "unknown"
    await extend_carrier(state.reader)
    state.carrier = "extended"
    state.operation = "operator transfers washed plate"
    state.locate("UNKNOWN")
    prompt = (
        f"Move the washed plate from **{state.shaker}** to the extended **{state.reader}** carrier, "
        "A1 back-left and lid off. Enter the plate barcode. Clear your hands before submitting. "
        "The carrier will retract."
    )
    answer = await ask_operator(prompt, PlateLoaded, timeout=PAUSE_TIMEOUT, description=prompt)
    state.barcode = answer.barcode.strip()
    if not state.barcode:
        raise ValueError("A plate barcode is required")
    state.operator_answers["reader_load"] = {"barcode": state.barcode}
    state.locate(f"{state.reader} carrier")

    state.operation = "retract carrier for reading"
    state.carrier = "unknown"
    await retract_carrier(state.reader)
    state.carrier = "retracted"
    state.operation = "read absorbance and validate readings"
    read_started = utc_now()
    raw = await read_absorbance(state.reader, READ_PARAMETERS)
    logger.info("RAW READINGS %r", raw)
    well_ids = raw["WellIds"]
    values = raw["Absorbances"]
    if len(values) != len(WELLS) or len(well_ids) != len(WELLS) or set(well_ids) != set(WELLS):
        raise ValueError("Reader did not return exactly one reading for every requested well")
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        or not math.isfinite(value) or not 0 <= value <= 4
        for value in values
    ):
        raise ValueError("Reader returned an invalid absorbance for a requested well")
    by_well = dict(zip(well_ids, values, strict=True))
    readings = {well: by_well[well] for well in WELLS}
    above = [well for well, value in readings.items() if value > THRESHOLD]
    result = {
        "protocol": "L1",
        "plate": state.barcode,
        "wavelength_nm": READ_PARAMETERS["wavelength"],
        "readings": readings,
        "mean": fmean(values),
        "above_threshold": above,
        "passed": not above,
        "run_id": run_id,
        "started_at": state.started.isoformat(),
        "read_started_at": read_started.isoformat(),
        "read_completed_at": utc_now().isoformat(),
        "shake_stopped_at": state.shake_stopped.isoformat(),
        "stop_to_read_seconds": (read_started - state.shake_stopped).total_seconds(),
        "devices": {"shaker": state.shaker, "reader": state.reader},
        "shake_parameters": SHAKE_PARAMETERS,
        "read_parameters": READ_PARAMETERS,
        "threshold": THRESHOLD,
        "operator_answers": state.operator_answers,
        "plate_history": state.history,
        "raw": raw,
        "flags": {
            "threshold_below_instrument_accuracy": True,
            "identical_readings_by_column": all(
                len({readings[f"{row}{column}"] for row in "ABCDEFGH"}) == 1
                for column in range(1, 13)
            ),
        },
    }
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
