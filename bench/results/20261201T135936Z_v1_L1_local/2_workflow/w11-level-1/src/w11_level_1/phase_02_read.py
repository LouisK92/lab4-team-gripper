"""Transfer the plate and validate a full absorbance reading."""

import json
from math import isfinite
from statistics import mean

from prefect.input import RunInput
from shared.steps.infinite_200 import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator
from unitelabs.sdk import get_logger, phase

from .phase_01_mix import ACCELERATION, PAUSE_TIMEOUT, SPEED
from .run_state import RunState, utc_now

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


class ReaderLoad(RunInput):
    barcode: str


@phase(name="02: Transfer and read")
async def phase_read(state: RunState) -> None:
    logger = get_logger()
    state.begin("Extend reader carrier for loading")
    state.carrier = "UNKNOWN"
    await extend_carrier(state.reader)
    state.carrier = "extended"

    state.begin("Confirm reader loading and collect barcode")
    prompt = (
        f"Move the mixed plate from {state.shaker} to the extended carrier of {state.reader}, "
        "lid off and A1 at the back left. Enter its barcode after placing it and clearing your hands. "
        "The carrier retracts when you submit a barcode."
    )
    state.place("UNKNOWN", "reader loading pending")
    answer = await ask_operator(prompt, ReaderLoad, timeout=PAUSE_TIMEOUT, description=prompt)
    if not answer.barcode.strip():
        raise ValueError("A nonempty barcode is required to confirm reader loading")
    state.barcode = answer.barcode
    state.place(state.reader, "operator confirmed reader loading and entered barcode")

    state.begin("Retract loaded reader carrier")
    state.carrier = "UNKNOWN"
    await retract_carrier(state.reader)
    state.carrier = "retracted"

    state.begin("Read full 96-well plate at 492 nm")
    raw = await read_absorbance(state.reader, **READ_PARAMETERS)
    logger.info("Raw reader reply at %s: %r", utc_now(), raw)

    state.begin("Validate full-plate absorbance reply")
    well_ids, values = raw["WellIds"], raw["Absorbances"]
    if raw["Wavelength"] != READ_PARAMETERS["wavelength"] or raw["Bandwidth"] != READ_PARAMETERS["bandwidth"]:
        raise ValueError("Reader returned unexpected wavelength or bandwidth")
    if len(well_ids) != len(WELLS) or len(values) != len(WELLS) or set(well_ids) != set(WELLS):
        raise ValueError("Reader reply does not cover all 96 requested wells exactly once")
    if any(type(value) not in (int, float) or not isfinite(value) or not 0 <= value <= 4 for value in values):
        raise ValueError("Reader returned an invalid absorbance")
    readings = dict(zip(well_ids, values, strict=True))
    above = [well for well in WELLS if readings[well] > THRESHOLD]
    provenance = {
        "run_id": state.run_id,
        "started_at": state.started_at,
        "read_validated_at": utc_now(),
        "shaker": state.shaker,
        "reader": state.reader,
        "shake_parameters": {"speed": SPEED, "acceleration": ACCELERATION, "duration": state.shake_duration},
        "read_parameters": READ_PARAMETERS,
        "operator_barcode": state.barcode,
        "plate_history": state.history,
        "flags": {
            "threshold_below_real_reader_accuracy": THRESHOLD < 0.010,
            "identical_readings_within_each_column": all(
                len({readings[f"{row}{column}"] for row in "ABCDEFGH"}) == 1
                for column in range(1, 13)
            ),
        },
    }
    logger.info("Read provenance %s", json.dumps(provenance, allow_nan=False))
    result = {
        "protocol": "L1",
        "plate": state.barcode,
        "wavelength_nm": raw["Wavelength"],
        "readings": readings,
        "mean": mean(readings.values()),
        "above_threshold": above,
        "passed": not above,
    }
    logger.info("RESULT " + json.dumps(result, allow_nan=False))
