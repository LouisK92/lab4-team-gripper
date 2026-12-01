"""Transfer the plate, read it, and log the validated wash check."""

import json
import math
from statistics import mean

from prefect import runtime
from prefect.input import RunInput
from unitelabs.sdk import get_logger, phase

from shared.steps.tecan import extend_carrier, read_plate, retract_carrier
from shared.utils.operator_input import ask_operator

from .state import PAUSE_TIMEOUT, READ, SHAKE, WELLS, RunState, now

THRESHOLD = 0.005


class ReaderLoaded(RunInput):
    barcode: str


@phase(name="02: Load reader and measure absorbance", validate_parameters=False)
async def phase_read(state: RunState):
    logger = get_logger()
    state.action = "extend reader carrier for loading"
    await extend_carrier(state.reader)
    state.carrier = "extended"
    state.action = "confirm reader load and barcode"
    state.operator_at_reader = True
    state.record("UNKNOWN")
    prompt = (
        f"Move the washed plate from {state.shaker} to the extended carrier of {state.reader}, "
        "lid off, A1 back-left. Enter the plate barcode only after the plate is seated and your hands "
        "are clear. The carrier retracts on submission."
    )
    answer = await ask_operator(prompt, ReaderLoaded, timeout=PAUSE_TIMEOUT, description=prompt)
    if not answer.barcode.strip():
        raise ValueError("Operator must confirm reader load with a nonempty barcode")
    state.barcode = answer.barcode.strip()
    state.answers["barcode"] = answer.barcode
    state.operator_at_reader = False
    state.record(state.reader)
    state.action = "retract loaded carrier"
    state.carrier = "UNKNOWN"
    await retract_carrier(state.reader)
    state.carrier = "retracted"

    state.action = "read plate"
    read_started = now()
    state.read_state = "read outcome unknown"
    raw = await read_plate(state.reader, **READ)
    read_finished = now()
    state.read_state = "idle"
    logger.info("Raw absorbance reply %r", raw)
    state.action = "validate reader reply"
    well_ids, values = raw["WellIds"], raw["Absorbances"]
    if len(well_ids) != len(WELLS) or set(well_ids) != set(WELLS) or len(values) != len(WELLS):
        raise ValueError("Reader reply must contain one value for each requested well")
    if raw["Wavelength"] != READ["wavelength"] or raw["Bandwidth"] != READ["bandwidth"]:
        raise ValueError("Reader reply wavelength or bandwidth differs from request")

    readings = {}
    flags = ["threshold_below_real_instrument_accuracy"]
    for well, value in zip(well_ids, values, strict=True):
        if value == "OVER":
            readings[well] = None
            flags.append(f"over_range:{well}")
        elif (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not 0 <= value <= 4
        ):
            raise ValueError(f"Invalid absorbance at {well}: {value!r}")
        else:
            readings[well] = value
    if all(len({readings[f"{row}{col}"] for row in "ABCDEFGH"}) == 1 for col in range(1, 13)):
        flags.append("identical_values_within_columns")
    above = [well for well in WELLS if readings[well] is not None and readings[well] > THRESHOLD]
    has_over_range = None in readings.values()
    result = {
        "protocol": "L1",
        "plate": state.barcode,
        "wavelength_nm": READ["wavelength"],
        "readings": readings,
        "mean": None if has_over_range else mean(readings.values()),
        "above_threshold": above,
        "passed": not above and not has_over_range,
        "threshold": THRESHOLD,
        "run_id": runtime.flow_run.parent_flow_run_id,
        "started_at": state.started.isoformat(),
        "measurement_finished_at": read_finished.isoformat(),
        "shake_finished_at": state.stopped.isoformat(),
        "read_started_at": read_started.isoformat(),
        "shake_to_read_seconds": (read_started - state.stopped).total_seconds(),
        "devices": {"shaker": state.shaker, "reader": state.reader},
        "parameters": {"shake": SHAKE, "read": READ},
        "operator_answers": state.answers,
        "raw_reading": raw,
        "flags": flags,
        "plate_history": state.history,
    }
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
