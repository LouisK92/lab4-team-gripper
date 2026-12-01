from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import extend, measure_absorbance, retract

WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


@step(name="Extend Reader Carrier", cache_policy=NONE)
async def extend_carrier() -> None:
    await extend()
    get_logger().info("Reader carrier extended")


@step(name="Retract Reader Carrier", cache_policy=NONE)
async def retract_carrier() -> None:
    await retract()
    get_logger().info("Reader carrier retracted")


@step(name="Read Plate Absorbance", cache_policy=NONE)
async def read_absorbance(wavelength: int) -> dict[str, float]:
    logger = get_logger()
    logger.info("Reading 96 wells at %d nm", wavelength)
    response = await measure_absorbance(wavelength, WELLS)
    well_ids = response["WellIds"]
    if len(well_ids) != len(WELLS) or set(well_ids) != set(WELLS):
        raise ValueError("The reader did not return each of the 96 wells exactly once.")
    readings = dict(zip(well_ids, response["Absorbances"], strict=True))
    logger.info("Received absorbance for all 96 wells")
    return readings
