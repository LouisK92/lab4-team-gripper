from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Shake sample plate", cache_policy=NONE)
async def shake_plate() -> None:
    get_logger().info("Mixing for 120 s at 800 rpm")
    await _helpers.shake()
    get_logger().info("Mix complete and clamp released")
