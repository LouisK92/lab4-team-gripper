"""Timed plate mixing on the BioShake."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import shake_plate


@step(name="Mix plate on BioShake", cache_policy=NONE)
async def mix_plate(device: str, speed: int, duration: int) -> None:
    get_logger().info("Mixing plate at %d rpm for %d seconds", speed, duration)
    await shake_plate(device, speed, duration)
    get_logger().info("Mix complete and clamp released")
