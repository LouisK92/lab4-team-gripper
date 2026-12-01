from math import isfinite
from statistics import mean

from unitelabs.sdk import get_logger, phase

from shared.steps import hettich, infinite_200
from shared.steps._helpers import device_connections

from .common import WAVELENGTH, cleanup, confirm, log_result

WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


def validate_readings(reply):
    well_ids = reply["WellIds"]
    values = reply["Absorbances"]
    if len(well_ids) != len(WELLS) or set(well_ids) != set(WELLS) or len(values) != len(WELLS):
        raise ValueError("Reader did not return one value for each requested well.")
    if any(type(value) not in (int, float) or not isfinite(value) or not 0 <= value <= 4 for value in values):
        raise ValueError("Reader returned an invalid OD. Expected finite values between 0 and 4.")
    return dict(zip(well_ids, values, strict=True))


@phase(name="03: Read and return plates")
async def phase_read_and_return(centrifuge: str, reader: str, plate: str, weighings: list, spin: dict):
    logger = get_logger()
    sample_location = "HETTICH_POSITION_1"
    counterweight_location = "HETTICH_POSITION_2"
    door, carrier = "closed", "retracted at start"
    door_clear = False
    async with device_connections():
        try:
            await hettich.index_rotor(centrifuge, position=1, fast=True)
            door = "UNKNOWN"
            await hettich.open_door(centrifuge)
            door = "open"
            door_clear = True
            carrier = "UNKNOWN"
            await infinite_200.extend_carrier(reader)
            carrier = "extended"
            sample_location = "UNKNOWN"
            door_clear = False
            await confirm(
                f"Move sample {plate} from {centrifuge} position 1 to the extended {reader} carrier. "
                "Remove its lid and orient A1 back-left. Clear the carrier and rotor before the carrier retracts."
            )
            sample_location = reader
            door_clear = True
            logger.info("Sample %s confirmed on %s, lid off", plate, reader)
            carrier = "UNKNOWN"
            await infinite_200.retract_carrier(reader)
            carrier = "retracted"
            parameters = dict(
                wavelength=WAVELENGTH, reference_wavelength=0, bandwidth=10, flashes=10,
                settle_time=0, plate_layout="96", wells=WELLS,
            )
            logger.info("Absorbance read parameters %s", parameters)
            reply = await infinite_200.read_absorbance(reader, **parameters)
            logger.info("Raw reader reply %r", reply)
            readings = validate_readings(reply)
            if all(len({readings[f"{row}{column}"] for row in "ABCDEFGH"}) == 1 for column in range(1, 13)):
                logger.warning("Uniform OD within every column, consistent with simulator output.")
            log_result(plate, weighings, spin, readings, mean(readings.values()))

            carrier = "UNKNOWN"
            await infinite_200.extend_carrier(reader)
            carrier = "extended"
            sample_location = "UNKNOWN"
            door_clear = False
            await confirm(
                f"Move lid-off sample {plate} from {reader} to the operator bench, A1 back-left. "
                "Clear the carrier and centrifuge before the carrier retracts and the rotor indexes to position 2."
            )
            sample_location = "operator bench"
            door_clear = True
            logger.info("Sample %s confirmed on operator bench", plate)
            carrier = "UNKNOWN"
            await infinite_200.retract_carrier(reader)
            carrier = "retracted"

            door_clear = False
            await hettich.index_rotor(centrifuge, position=2, fast=True)
            counterweight_location = "UNKNOWN"
            await confirm(
                f"Move the lid-on counterweight from {centrifuge} position 2 to the operator bench, A1 back-left. "
                "Clear the door before it closes."
            )
            counterweight_location = "operator bench"
            door = "UNKNOWN"
            await hettich.close_door(centrifuge)
            logger.info(
                "Sample %s and counterweight returned to operator bench. Reader empty and retracted. "
                "Rotor at standstill, empty with door closed. Shaker idle, clamp open, heater untouched.", plate,
            )
        except BaseException as error:
            logger.error("Read and return FAILED (%s): %s", type(error).__name__, error)
            if door == "open" and door_clear:
                door = "closed" if await cleanup(hettich.close_door, centrifuge) else "UNKNOWN"
            logger.error(
                "Sample %s at %s, counterweight at %s. Reader carrier %s. Hettich rotor at standstill, door %s. "
                "Shaker idle with clamp open. Do not move the carrier or rotor until plate "
                "locations and clearance are verified.",
                plate, sample_location, counterweight_location, carrier, door,
            )
            raise
