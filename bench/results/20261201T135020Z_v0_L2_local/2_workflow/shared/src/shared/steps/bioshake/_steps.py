from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_shaker


@step(name="Shake sample plate", cache_policy=NONE)
async def shake_plate() -> None:
    shaker = await get_shaker()
    get_logger().info("Mixing at 800 rpm for 120 seconds")
    await shaker.configuration_service.leave_eco_mode()
    await shaker.clamp_controller.secure()
    try:
        await shaker.shaker_controller.start_for_time(speed=800, acceleration=5, duration=120)
    finally:
        await shaker.clamp_controller.release()
    get_logger().info("Mix complete and clamp released")
