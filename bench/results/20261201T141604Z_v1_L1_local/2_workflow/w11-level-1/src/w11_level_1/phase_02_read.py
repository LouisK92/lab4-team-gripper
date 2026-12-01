"""Transfer the plate, measure and report the wash check."""

import json
import math
from datetime import UTC, datetime

from prefect.input import RunInput
from unitelabs.sdk import get_logger, phase

from shared.steps.reader import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator

from .operator import PAUSE_TIMEOUT

WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


class PlateLoaded(RunInput):
    barcode: str


def _validate_readings(raw: dict) -> dict[str, float]:
    well_ids, values = raw["WellIds"], raw["Absorbances"]
    if len(well_ids) != len(WELLS) or set(well_ids) != set(WELLS) or len(values) != len(WELLS):
        raise ValueError("Reader response does not contain one absorbance for each requested well")
    for well, od in zip(well_ids, values, strict=True):
        if type(od) not in (int, float) or not math.isfinite(od) or not 0 <= od <= 4:
            raise ValueError(f"Invalid absorbance at {well}: {od!r}")
    return dict(zip(well_ids, values, strict=True))


@phase(name="02: Read and analyze plate")
async def phase_read(reader: str, shaker: str, shake_settings: dict, run_id: str, started_at: str) -> str:
    logger = get_logger()
    barcode = None
    location = shaker
    carrier = "UNKNOWN"
    action = "extend carrier for loading"
    try:
        await extend_carrier(reader)
        carrier = "extended"
        action = "confirm reader loading"
        location = "UNKNOWN"
        prompt = (
            f"Move the coated, washed plate from {shaker} to the extended carrier of {reader}. "
            "Remove the lid, orient A1 back-left and clear your hands. Submitting the barcode "
            "confirms the plate is seated and hands are clear. The carrier will retract."
        )
        answer = await ask_operator(prompt, PlateLoaded, timeout=PAUSE_TIMEOUT, description=prompt)
        barcode = answer.barcode
        if not barcode.strip():
            raise ValueError("Barcode is empty")
        location = reader
        action = "retract carrier before read"
        carrier = "UNKNOWN"
        await retract_carrier(reader)
        carrier = "retracted"
        settings = dict(
            wavelength=492, reference_wavelength=0, bandwidth=10, flashes=10,
            settle_time=0, plate_layout="96", wells=WELLS,
        )
        action = "read absorbance"
        read_started = datetime.now(UTC)
        raw = await read_absorbance(reader, **settings)
        read_ended = datetime.now(UTC)
        logger.info("Raw reader reply: %r", raw)
        action = "validate and report absorbance"
        readings = _validate_readings(raw)
        threshold = 0.005
        above = [well for well in WELLS if readings[well] > threshold]
        flags = ["threshold_below_real_reader_accuracy"]
        if all(len({readings[f"{row}{col}"] for row in "ABCDEFGH"}) == 1 for col in range(1, 13)):
            flags.append("identical_readings_within_each_column")
        result = dict(
            protocol="L1", plate=barcode, wavelength_nm=settings["wavelength"],
            readings=readings, mean=math.fsum(readings.values()) / len(readings),
            above_threshold=above, passed=not above,
        )
        logger.info("Acquisition provenance: %s", json.dumps(dict(
            run_id=run_id, started_at=started_at, read_started=read_started.isoformat(),
            read_ended=read_ended.isoformat(), shaker=shaker, reader=reader, shake=shake_settings,
            read=settings, flags=flags, barcode=barcode, threshold=threshold,
            operator_actions=["shaker loading confirmed", "reader loading confirmed by barcode submission"],
            plate_history=["bench", shaker, reader],
        )))
        logger.info("RESULT " + json.dumps(result, allow_nan=False))
    except BaseException as error:
        logger.error("Run FAILED during %s: %s: %s", action, type(error).__name__, error)
        logger.error(
            "Run FAILED. Plate %r location: %s. Reader carrier: %s. Shaker idle with clamp open. "
            "Keep hands clear and verify plate and carrier before recovery.",
            barcode, location, carrier,
        )
        raise
    return barcode
