import json
import math
from datetime import UTC, datetime
from statistics import fmean

from prefect.input import RunInput
from prefect.runtime import flow_run
from unitelabs.sdk import get_logger, phase

from shared.steps.infinite_reader import (
    close_infinite_reader,
    connect_infinite_reader,
    extend_carrier,
    read_absorbance,
    retract_carrier,
)
from shared.utils.operator_input import OperatorConfirmation, ask_operator

from .phase_01_mix import SHAKE_ACCELERATION, SHAKE_SPEED


WELLS = tuple(f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13))
THRESHOLD = 0.005


class ReaderLoad(RunInput):
    barcode: str


def checked_readings(reply: dict) -> dict:
    ids = reply["WellIds"]
    values = reply["Absorbances"]
    if len(ids) != len(WELLS) or len(values) != len(WELLS) or set(ids) != set(WELLS):
        raise ValueError("Reader reply must contain exactly one result for each requested well")
    if any(type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 4 for value in values):
        raise ValueError("Reader returned a nonnumeric, nonfinite or out-of-range OD")
    return dict(zip(ids, values, strict=True))


@phase(name="02: Measure and return")
async def phase_read_and_return(shaker: str, reader: str, started: datetime, mix: dict) -> None:
    logger = get_logger()
    location = shaker
    carrier = "unknown"
    barcode = "unidentified barcoded plate"
    action = "connect to reader"
    history = ["bench", shaker]
    params = {
        "wavelength": 492, "reference_wavelength": 0, "bandwidth": 10, "flashes": 10,
        "settle_time": 0, "plate_layout": "96", "wells": list(WELLS),
    }
    client = None
    try:
        service, client = await connect_infinite_reader(reader)
        action = "extend carrier for loading"
        await extend_carrier(service)
        carrier = "extended"
        action = "confirm reader loading"
        location = "UNKNOWN"
        prompt = (
            f"Move the coated, washed plate from {shaker} to the extended carrier of {reader}, "
            "A1 back-left, lid off. Clear your hands and submit its barcode to retract the carrier and start the read."
        )
        answer = await ask_operator(prompt, ReaderLoad, timeout=90, description=prompt)
        if not answer.barcode.strip():
            raise ValueError("A nonblank plate barcode is required")
        barcode = answer.barcode
        location = f"{reader} carrier"
        history.append(location)
        action = "retract loaded carrier"
        carrier = "motion outcome unknown"
        await retract_carrier(service)
        carrier = "retracted"
        action = "measure absorbance"
        read_started = datetime.now(UTC)
        reply = await read_absorbance(service, **params)
        read_ended = datetime.now(UTC)
        logger.info("RAW READER %r", reply)
        action = "validate absorbance reply"
        readings = checked_readings(reply)
        if reply["Wavelength"] != params["wavelength"]:
            raise ValueError(f"Unexpected reader wavelength: {reply['Wavelength']}")
        above = [well for well in WELLS if readings[well] > THRESHOLD]
        result = {
            "protocol": "L1", "plate": barcode, "wavelength_nm": reply["Wavelength"],
            "readings": readings, "mean": fmean(readings.values()), "above_threshold": above, "passed": not above,
        }
        flags = ["threshold_below_real_reader_accuracy"]
        if all(len({readings[f"{row}{column}"] for row in "ABCDEFGH"}) == 1 for column in range(1, 13)):
            flags.append("identical_OD_within_each_column")
        logger.info("PROVENANCE %s", json.dumps({
            "run_id": flow_run.root_flow_run_id or flow_run.id,
            "started_utc": started.isoformat(),
            "mix_started_utc": mix["started"].isoformat(),
            "mix_ended_utc": mix["ended"].isoformat(),
            "read_started_utc": read_started.isoformat(),
            "read_ended_utc": read_ended.isoformat(),
            "mix_end_to_read_s": (read_started - mix["ended"]).total_seconds(),
            "devices": [shaker, reader],
            "shake": {"speed": SHAKE_SPEED, "acceleration": SHAKE_ACCELERATION, "duration": mix["duration"]},
            "read": params,
            "barcode": barcode,
            "operator_answers": {"shaker_load_confirmed": True, "barcode": barcode},
            "plate_history": history,
            "threshold_od": THRESHOLD,
            "flags": flags,
        }, allow_nan=False))
        logger.info("RESULT " + json.dumps(result, allow_nan=False))
        action = "extend carrier for plate return"
        carrier = "motion outcome unknown"
        await extend_carrier(service)
        carrier = "extended"
        action = "confirm plate return"
        location = "UNKNOWN"
        prompt = (
            f"Remove plate {barcode} from the extended carrier of {reader} and return it to the bench, "
            "A1 back-left, lid off. Clear your hands and confirm to retract the empty carrier."
        )
        answer = await ask_operator(prompt, OperatorConfirmation, timeout=90, description=prompt)
        if not answer.confirmed:
            raise RuntimeError("Plate return was not confirmed")
        location = "with operator at bench"
        history.append(location)
        action = "retract empty carrier"
        carrier = "motion outcome unknown"
        await retract_carrier(service)
        carrier = "retracted"
        logger.info("Plate %s returned. History %s. Reader empty and retracted at %s.",
                    barcode, history, datetime.now(UTC).isoformat())
    except Exception as error:
        logger.error("Level 1 FAILED during %s: %s: %s", action, type(error).__name__, error)
        logger.error(
            "Plate %s location %s. %s carrier %s. %s idle with clamp open and heater untouched. "
            "Check the plate and keep hands clear before commanding carrier motion.",
            barcode, location, reader, carrier, shaker,
        )
        raise
    finally:
        if client is not None:
            try:
                await close_infinite_reader(client)
            except Exception:
                logger.exception("Device client cleanup step failed")
