from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_reader


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier() -> None:
    reader = await get_reader()
    await reader.carrier_controller.extend()


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier() -> None:
    reader = await get_reader()
    await reader.carrier_controller.retract()


@step(name="Read full plate absorbance", cache_policy=NONE)
async def read_absorbance(wavelength_nm: int) -> dict[str, float]:
    reader = await get_reader()
    wells = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]
    get_logger().info("Reading 96 wells at %s nm", wavelength_nm)
    result = await reader.measurement_controller.read_absorbance(
        wavelength=wavelength_nm,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=wells,
    )
    readings = dict(zip(result["WellIds"], result["Absorbances"], strict=True))
    if readings.keys() != set(wells):
        raise ValueError("The reader did not return all 96 expected wells")
    return readings
