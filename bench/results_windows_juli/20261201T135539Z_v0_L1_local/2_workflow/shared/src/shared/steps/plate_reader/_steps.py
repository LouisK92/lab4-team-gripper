from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import WAVELENGTH_NM, measure_plate, move_carrier


@step(name="Move Reader Carrier", cache_policy=NONE)
async def position_carrier(device: str, *, extended: bool) -> None:
    logger = get_logger()
    position = "extended" if extended else "retracted"
    logger.info("Moving reader carrier to %s position", position)
    await move_carrier(device, extended=extended)
    logger.info("Reader carrier is %s", position)


@step(name="Read Plate Absorbance", cache_policy=NONE)
async def read_plate(device: str) -> dict[str, float]:
    logger = get_logger()
    logger.info("Reading all 96 wells at %d nm", WAVELENGTH_NM)
    readings = await measure_plate(device)
    logger.info("Received absorbance for %d wells", len(readings))
    return readings
