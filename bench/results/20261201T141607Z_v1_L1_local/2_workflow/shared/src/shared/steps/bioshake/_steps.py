from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Connect to bioshake", cache_policy=NONE)
async def connect_bioshake(device: str):
    get_logger().info("Connect to %s", device)
    return await _helpers.connect(device)


@step(name="Leave eco mode", cache_policy=NONE)
async def leave_eco_mode(service):
    get_logger().info("Leave eco mode")
    return await _helpers.leave_eco_mode(service)


@step(name="Release clamp", cache_policy=NONE)
async def release_clamp(service):
    get_logger().info("Release clamp")
    return await _helpers.release_clamp(service)


@step(name="Secure clamp", cache_policy=NONE)
async def secure_clamp(service):
    get_logger().info("Secure clamp")
    return await _helpers.secure_clamp(service)


@step(name="Shake plate", cache_policy=NONE)
async def shake_plate(service, *, speed: int, acceleration: int, duration: int):
    get_logger().info("Shake plate")
    return await _helpers.shake_plate(service, speed=speed, acceleration=acceleration, duration=duration)


@step(name="Stop shaker", cache_policy=NONE)
async def stop_shaker(service):
    get_logger().info("Stop shaker")
    return await _helpers.stop_shaker(service)


@step(name="Home shaker", cache_policy=NONE)
async def home_shaker(service):
    get_logger().info("Home shaker")
    return await _helpers.home_shaker(service)



@step(name="Close bioshake connection", cache_policy=NONE)
async def close_bioshake(client) -> None:
    await _helpers.close_connection(client)
