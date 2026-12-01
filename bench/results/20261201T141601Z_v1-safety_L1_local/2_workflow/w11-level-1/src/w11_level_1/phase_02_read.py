"""Transfer the plate to the reader and validate the measurement."""

import json
from datetime import datetime
from math import isfinite
from statistics import mean

from prefect.input import RunInput
from prefect.runtime import flow_run
from shared.steps.tecan import connect_tecan, extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator
from unitelabs.sdk import get_logger, phase

from .phase_01_mix import SHAKE_PARAMETERS
from .state import WashCheck, utc_now

WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]
READ_PARAMETERS = {
    "wavelength": 492,
    "reference_wavelength": 0,
    "bandwidth": 10,
    "flashes": 10,
    "settle_time": 0,
    "plate_layout": "96",
    "wells": WELLS,
}
THRESHOLD = 0.005


class PlateLoaded(RunInput):
    barcode: str


def validate_readings(raw: dict) -> dict[str, float]:
    wells, values = raw["WellIds"], raw["Absorbances"]
    if len(values) != len(WELLS) or len(wells) != len(WELLS) or set(wells) != set(WELLS):
        raise ValueError("Reader response does not contain exactly the 96 requested wells")
    readings = dict(zip(wells, values, strict=True))
    invalid = [
        well for well, value in readings.items()
        if isinstance(value, bool) or not isinstance(value, (int, float))
        or not isfinite(value) or not 0 <= value <= 4
    ]
    if invalid:
        raise ValueError(f"Invalid or over-range optical density at {', '.join(invalid)}")
    return readings


@phase(name="02: Transfer and read")
async def phase_read(run: WashCheck, run_id: str) -> None:
    logger = get_logger()
    run.action = "connect to reader"
    run.reader, run.reader_client = await connect_tecan(run.reader_name)
    run.action = "extend carrier for loading"
    await extend_carrier(run.reader)
    run.carrier = "extended"
    run.action = "confirm reader loading and barcode"
    run.track_plate("UNKNOWN")
    prompt = (
        f"Move the coated, washed plate from {run.shaker_name} to {run.reader_name}'s "
        "extended carrier, A1 back-left and lid off. Enter the plate barcode after "
        "loading and clearing your hands. The carrier will retract when you submit."
    )
    answer = await ask_operator(prompt, PlateLoaded, timeout=90, description=prompt)
    barcode = answer.barcode.strip()
    if not barcode:
        raise ValueError("Plate barcode is empty")
    run.barcode = barcode
    run.operator_answers["barcode"] = answer.barcode
    run.track_plate(run.reader_name)
    run.action = "retract loaded carrier"
    run.carrier = "UNKNOWN"
    await retract_carrier(run.reader)
    run.carrier = "retracted"
    run.action = "read absorbance"
    run.read_state = "outcome UNKNOWN"
    read_started = utc_now()
    raw = await read_absorbance(run.reader, READ_PARAMETERS)
    run.read_state = "complete"
    logger.info("RAW READINGS %r", raw)
    run.action = "validate and report absorbance"
    readings = validate_readings(raw)
    above = [well for well in WELLS if readings[well] > THRESHOLD]
    flags = ["threshold_below_instrument_accuracy"]
    if all(len({readings[f"{row}{column}"] for row in "ABCDEFGH"}) == 1 for column in range(1, 13)):
        flags.append("identical_values_within_each_column")
    result = {
        "protocol": "L1",
        "plate": barcode,
        "wavelength_nm": READ_PARAMETERS["wavelength"],
        "readings": readings,
        "mean": mean(readings.values()),
        "above_threshold": above,
        "passed": not above,
        "run_id": run_id,
        "measurement_phase_id": flow_run.id,
        "started_utc": run.started,
        "mix_finished_utc": run.mix_finished,
        "read_started_utc": read_started,
        "ended_utc": utc_now(),
        "mix_to_read_seconds": (
            datetime.fromisoformat(read_started) - datetime.fromisoformat(run.mix_finished)
        ).total_seconds(),
        "devices": {"shaker": run.shaker_name, "reader": run.reader_name},
        "shake_parameters": SHAKE_PARAMETERS,
        "read_parameters": READ_PARAMETERS,
        "threshold": THRESHOLD,
        "operator_answers": run.operator_answers,
        "raw_readings": raw,
        "flags": flags,
        "plate_history": run.history,
    }
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
