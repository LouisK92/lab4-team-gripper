from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_service


@step(name="Shake plate", cache_policy=NONE)
async def shake_plate(speed: int, duration: int) -> None:
    shaker, _ = await get_service()
    get_logger().info("Shaking at %s rpm for %s seconds", speed, duration)
    await shaker.clamp_controller.secure()
    try:
        await shaker.shaker_controller.start_for_time(speed=speed, acceleration=5, duration=duration)
    finally:
        await shaker.clamp_controller.release()
