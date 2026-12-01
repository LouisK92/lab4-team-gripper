from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier() -> None:
    await _helpers.extend()


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier() -> None:
    await _helpers.retract()


@step(name="Read 96 wells at 492 nm", cache_policy=NONE)
async def read_plate() -> dict[str, float]:
    get_logger().info("Reading all 96 wells at 492 nm")
    return await _helpers.read()
