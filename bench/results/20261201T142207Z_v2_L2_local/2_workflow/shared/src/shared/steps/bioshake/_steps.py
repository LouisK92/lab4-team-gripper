"""Tracked device steps."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Leave eco mode", cache_policy=NONE)
async def leave_eco_mode(device: str):
    get_logger().info("Leave eco mode on %s", device)
    return await _helpers.leave_eco_mode(device)


@step(name="Verify shaker is idle", cache_policy=NONE)
async def verify_idle(device: str) -> None:
    state = await _helpers.shaker_state(device)
    get_logger().info("Shaker state on %s is %r", device, state)
    if state != "stop":
        raise RuntimeError(f"{device} is not idle and homed: {state!r}")


@step(name="Release clamp", cache_policy=NONE)
async def release_clamp(device: str):
    get_logger().info("Release clamp on %s", device)
    return await _helpers.release_clamp(device)


@step(name="Secure clamp", cache_policy=NONE)
async def secure_clamp(device: str):
    get_logger().info("Secure clamp on %s", device)
    return await _helpers.secure_clamp(device)


@step(name="Shake", cache_policy=NONE)
async def shake(device: str, **parameters):
    get_logger().info("Shake on %s", device)
    return await _helpers.shake(device, **parameters)


@step(name="Stop shake", cache_policy=NONE)
async def stop_shake(device: str):
    get_logger().info("Stop shake on %s", device)
    return await _helpers.stop_shake(device)


@step(name="Home shaker", cache_policy=NONE)
async def home_shaker(device: str):
    get_logger().info("Home shaker on %s", device)
    return await _helpers.home_shaker(device)
