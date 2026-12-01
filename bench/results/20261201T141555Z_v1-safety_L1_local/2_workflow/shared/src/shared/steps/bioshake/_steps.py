from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Leave shaker ECO mode", cache_policy=NONE)
async def leave_eco_mode(device: str) -> None:
    get_logger().info("Leave shaker ECO mode on %s", device)
    await _helpers.leave_eco_mode(device)


@step(name="Release shaker clamp", cache_policy=NONE)
async def release_clamp(device: str) -> None:
    get_logger().info("Release shaker clamp on %s", device)
    await _helpers.release_clamp(device)


@step(name="Secure shaker clamp", cache_policy=NONE)
async def secure_clamp(device: str) -> None:
    get_logger().info("Secure shaker clamp on %s", device)
    await _helpers.secure_clamp(device)


@step(name="Shake plate", cache_policy=NONE)
async def shake_plate(device: str, parameters: dict[str, int]) -> None:
    get_logger().info("Shake plate on %s", device)
    await _helpers.shake_plate(device, parameters)


@step(name="Stop shaker", cache_policy=NONE)
async def stop_shaker(device: str) -> None:
    get_logger().info("Stop shaker on %s", device)
    await _helpers.stop_shaker(device)


@step(name="Home shaker", cache_policy=NONE)
async def home_shaker(device: str) -> None:
    get_logger().info("Home shaker on %s", device)
    await _helpers.home_shaker(device)


@step(name="Check shaker is idle and homed", cache_policy=NONE)
async def check_shaker_ready(device: str) -> None:
    get_logger().info("Check shaker is idle and homed on %s", device)
    await _helpers.check_shaker_ready(device)
