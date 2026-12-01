from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_reader

WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    reader, _client = await get_reader(device)
    await reader.carrier_controller.extend()
    get_logger().info("Reader carrier extended")


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    reader, _client = await get_reader(device)
    await reader.carrier_controller.retract()
    get_logger().info("Reader carrier retracted")


@step(name="Read plate absorbance", cache_policy=NONE)
async def read_plate(device: str, wavelength: int) -> dict[str, float]:
    reader, _client = await get_reader(device)
    logger = get_logger()
    logger.info("Reading 96 wells at %d nm", wavelength)
    result = await reader.measurement_controller.read_absorbance(
        wavelength=wavelength,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=WELLS,
    )
    readings = dict(zip(result["WellIds"], result["Absorbances"], strict=True))
    if len(result["WellIds"]) != len(WELLS) or readings.keys() != set(WELLS):
        raise ValueError("Reader response does not contain exactly one reading per well")
    logger.info("Read all 96 wells")
    return readings
