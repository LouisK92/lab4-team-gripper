"""BioShake clamp and mixing steps."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import run_command


@step(name="Secure BioShake Clamp", cache_policy=NONE)
async def secure_clamp(device: str) -> None:
    get_logger().info("Securing the BioShake clamp")
    await run_command(device, "clamp_controller", "secure")


@step(name="Mix Plate on BioShake", cache_policy=NONE)
async def mix_plate(device: str, *, speed: int, acceleration: int, duration: int) -> None:
    get_logger().info("Mixing at %d rpm for %d seconds", speed, duration)
    await run_command(
        device, "shaker_controller", "start_for_time",
        speed=speed, acceleration=acceleration, duration=duration,
    )


@step(name="Stop BioShake", cache_policy=NONE)
async def stop_shaker(device: str) -> None:
    get_logger().info("Stopping the BioShake after a failed mix")
    await run_command(device, "shaker_controller", "stop")


@step(name="Release BioShake Clamp", cache_policy=NONE)
async def release_clamp(device: str) -> None:
    await run_command(device, "clamp_controller", "release")
    get_logger().info("BioShake clamp released")
