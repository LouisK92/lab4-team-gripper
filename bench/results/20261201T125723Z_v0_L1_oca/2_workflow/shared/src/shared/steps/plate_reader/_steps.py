"""Carrier movement and full-plate absorbance measurement."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import measure_absorbance, move_carrier

WELLS = tuple(f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13))


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    get_logger().info("Extending carrier on %s", device)
    await move_carrier(device, extend=True)


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    get_logger().info("Retracting carrier on %s", device)
    await move_carrier(device, extend=False)


@step(name="Read 96-well absorbance", cache_policy=NONE)
async def read_absorbance(device: str, wavelength: int) -> dict[str, float]:
    get_logger().info("Reading 96 wells at %d nm", wavelength)
    result = await measure_absorbance(device, wavelength, list(WELLS))
    well_ids = result["WellIds"]
    if len(well_ids) != len(WELLS) or set(well_ids) != set(WELLS):
        raise ValueError("Reader did not return each of the 96 expected wells exactly once")
    readings = dict(zip(well_ids, result["Absorbances"], strict=True))
    get_logger().info("Read all %d wells", len(readings))
    return {well: readings[well] for well in WELLS}
