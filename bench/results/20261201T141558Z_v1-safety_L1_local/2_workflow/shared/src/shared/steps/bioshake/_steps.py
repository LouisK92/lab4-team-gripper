"""Device steps."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import call_device


@step(name="Leave eco mode", cache_policy=NONE)
async def leave_eco_mode(device: str) -> None:
    """Leave eco mode on the assigned device."""
    get_logger().info("Leave eco mode on %s", device)
    await call_device(device, "configuration_service", "leave_eco_mode")


@step(name="Release clamp", cache_policy=NONE)
async def release_clamp(device: str) -> None:
    """Release clamp on the assigned device."""
    get_logger().info("Release clamp on %s", device)
    await call_device(device, "clamp_controller", "release")


@step(name="Secure clamp", cache_policy=NONE)
async def secure_clamp(device: str) -> None:
    """Secure clamp on the assigned device."""
    get_logger().info("Secure clamp on %s", device)
    await call_device(device, "clamp_controller", "secure")


@step(name="Shake plate", cache_policy=NONE)
async def shake_plate(device: str, *, speed: int, acceleration: int, duration: int) -> None:
    """Run a timed shake on the assigned shaker."""
    get_logger().info("Shake on %s at %d rpm for %d s", device, speed, duration)
    await call_device(
        device, "shaker_controller", "start_for_time", speed=speed, acceleration=acceleration, duration=duration
    )


@step(name="Stop shaker", cache_policy=NONE)
async def stop_shaker(device: str) -> None:
    """Stop shaker on the assigned device."""
    get_logger().info("Stop shaker on %s", device)
    await call_device(device, "shaker_controller", "stop")


@step(name="Home shaker", cache_policy=NONE)
async def home_shaker(device: str) -> None:
    """Home shaker on the assigned device."""
    get_logger().info("Home shaker on %s", device)
    await call_device(device, "shaker_controller", "home")
