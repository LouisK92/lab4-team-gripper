from prefect.cache_policies import NONE
from unitelabs.sdk import step

from ._helpers import get_service


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier() -> None:
    reader, _ = await get_service()
    await reader.carrier_controller.extend()


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier() -> None:
    reader, _ = await get_service()
    await reader.carrier_controller.retract()


@step(name="Read absorbance at 492 nm", cache_policy=NONE)
async def read_plate() -> dict[str, float]:
    reader, _ = await get_service()
    wells = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]
    result = await reader.measurement_controller.read_absorbance(
        wavelength=492,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=wells,
    )
    readings = dict(zip(result["WellIds"], result["Absorbances"], strict=True))
    if len(result["WellIds"]) != len(wells) or readings.keys() != set(wells):
        raise ValueError("Reader did not return one absorbance for every well")
    return readings
