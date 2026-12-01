from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import measure_plate, move_carrier

WELLS_96 = tuple(f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13))


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    get_logger().info("Extending the carrier of %s", device)
    await move_carrier(device, extend=True)


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    get_logger().info("Retracting the carrier of %s", device)
    await move_carrier(device, extend=False)


@step(name="Read plate absorbance", cache_policy=NONE)
async def read_absorbance(device: str, wavelength: int) -> dict[str, float]:
    get_logger().info("Reading 96 wells at %d nm on %s", wavelength, device)
    result = await measure_plate(device, wavelength, list(WELLS_96))
    well_ids = result["WellIds"]
    if len(well_ids) != len(WELLS_96) or set(well_ids) != set(WELLS_96):
        raise ValueError("Reader returned an unexpected set of well IDs")
    return dict(zip(well_ids, result["Absorbances"], strict=True))
