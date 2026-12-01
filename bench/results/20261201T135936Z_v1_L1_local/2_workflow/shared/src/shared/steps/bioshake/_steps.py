"""Tracked instrument actions."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Leave eco mode", cache_policy=NONE)
async def leave_eco_mode(device: str):
    get_logger().info("Leave eco mode on %s", device)
    return await _helpers.leave_eco_mode(device)


@step(name="Secure clamp", cache_policy=NONE)
async def secure_clamp(device: str):
    get_logger().info("Secure clamp on %s", device)
    return await _helpers.secure_clamp(device)


@step(name="Release clamp", cache_policy=NONE)
async def release_clamp(device: str):
    get_logger().info("Release clamp on %s", device)
    return await _helpers.release_clamp(device)


@step(name="Shake plate", cache_policy=NONE)
async def shake_plate(device: str, *, speed: int, acceleration: int, duration: int):
    get_logger().info("Shake plate on %s", device)
    return await _helpers.shake_plate(device, speed=speed, acceleration=acceleration, duration=duration)


@step(name="Stop shaker", cache_policy=NONE)
async def stop_shaker(device: str):
    get_logger().info("Stop shaker on %s", device)
    return await _helpers.stop_shaker(device)


@step(name="Home shaker", cache_policy=NONE)
async def home_shaker(device: str):
    get_logger().info("Home shaker on %s", device)
    return await _helpers.home_shaker(device)


@step(name="Read shaker state", cache_policy=NONE)
async def read_shaker_state(device: str) -> str:
    get_logger().info("Read shaker state on %s", device)
    return await _helpers.read_shaker_state(device)
