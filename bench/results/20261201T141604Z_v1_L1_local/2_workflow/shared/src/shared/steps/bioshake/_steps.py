"""Tracked commands for the bioshake."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Release clamp", cache_policy=NONE)
async def release_clamp(device: str):
    logger = get_logger()
    logger.info("release_clamp started on %s", device)
    result = await _helpers.release_clamp(device)
    logger.info("release_clamp completed on %s", device)
    return result


@step(name="Secure clamp", cache_policy=NONE)
async def secure_clamp(device: str):
    logger = get_logger()
    logger.info("secure_clamp started on %s", device)
    result = await _helpers.secure_clamp(device)
    logger.info("secure_clamp completed on %s", device)
    return result


@step(name="Shake for time", cache_policy=NONE)
async def shake_for_time(device: str, *, speed: int, acceleration: int, duration: int):
    logger = get_logger()
    logger.info("shake_for_time started on %s", device)
    result = await _helpers.shake_for_time(device, speed=speed, acceleration=acceleration, duration=duration)
    logger.info("shake_for_time completed on %s", device)
    return result


@step(name="Stop shaker", cache_policy=NONE)
async def stop_shaker(device: str):
    logger = get_logger()
    logger.info("stop_shaker started on %s", device)
    result = await _helpers.stop_shaker(device)
    logger.info("stop_shaker completed on %s", device)
    return result


@step(name="Home shaker", cache_policy=NONE)
async def home_shaker(device: str):
    logger = get_logger()
    logger.info("home_shaker started on %s", device)
    result = await _helpers.home_shaker(device)
    logger.info("home_shaker completed on %s", device)
    return result


@step(name="Leave shaker ECO mode", cache_policy=NONE)
async def leave_eco_mode(device: str) -> None:
    logger = get_logger()
    logger.info("Leaving ECO mode on %s", device)
    await _helpers.leave_eco_mode(device)
    logger.info("Leave ECO mode completed on %s", device)
