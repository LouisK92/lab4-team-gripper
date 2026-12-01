from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import shake_plate


@step(name="Mix plate", cache_policy=NONE)
async def mix_plate(device: str, speed: int, duration: int) -> None:
    get_logger().info("Mixing on %s at %d rpm for %d s", device, speed, duration)
    await shake_plate(device, speed, duration)
