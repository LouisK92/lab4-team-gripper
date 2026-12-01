from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    get_logger().info("Extending reader carrier")
    await _helpers.extend_carrier(device)


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    get_logger().info("Retracting reader carrier")
    await _helpers.retract_carrier(device)


@step(name="Read plate absorbance", cache_policy=NONE)
async def read_absorbance(device: str, wavelength: int, wells: list[str]) -> dict[str, float]:
    get_logger().info("Reading %s wells at %s nm", len(wells), wavelength)
    return await _helpers.read_absorbance(device, wavelength, wells)
