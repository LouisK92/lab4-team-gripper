from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    get_logger().info("Extend reader carrier on %s", device)
    await _helpers.extend_carrier(device)


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    get_logger().info("Retract reader carrier on %s", device)
    await _helpers.retract_carrier(device)


@step(name="Read absorbance", cache_policy=NONE)
async def read_absorbance(device: str, parameters: dict[str, int | str | list[str]]) -> dict:
    get_logger().info("Read absorbance on %s", device)
    return await _helpers.read_absorbance(device, parameters)
