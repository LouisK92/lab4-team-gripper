from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Connect to bioshake", cache_policy=NONE, timeout=45)
async def connect_bioshake(device):
    return await _helpers.connect(device)


@step(name="Leave shaker eco mode", cache_policy=NONE, timeout=20)
async def leave_shaker_eco_mode(service):
    logger = get_logger()
    logger.info("Leave shaker eco mode started")
    result = await _helpers.leave_shaker_eco_mode(service)
    logger.info("Leave shaker eco mode completed")
    return result


@step(name="Release clamp", cache_policy=NONE, timeout=20)
async def release_clamp(service):
    logger = get_logger()
    logger.info("Release clamp started")
    result = await _helpers.release_clamp(service)
    logger.info("Release clamp completed")
    return result


@step(name="Secure clamp", cache_policy=NONE, timeout=20)
async def secure_clamp(service):
    logger = get_logger()
    logger.info("Secure clamp started")
    result = await _helpers.secure_clamp(service)
    logger.info("Secure clamp completed")
    return result


@step(name="Shake plate", cache_policy=NONE, timeout=120)
async def shake_plate(service, parameters):
    logger = get_logger()
    logger.info("Shake plate started")
    result = await _helpers.shake_plate(service, parameters)
    logger.info("Shake plate completed")
    return result


@step(name="Stop shaker", cache_policy=NONE, timeout=20)
async def stop_shaker(service):
    logger = get_logger()
    logger.info("Stop shaker started")
    result = await _helpers.stop_shaker(service)
    logger.info("Stop shaker completed")
    return result


@step(name="Home shaker", cache_policy=NONE, timeout=20)
async def home_shaker(service):
    logger = get_logger()
    logger.info("Home shaker started")
    result = await _helpers.home_shaker(service)
    logger.info("Home shaker completed")
    return result


@step(name="Close bioshake client", cache_policy=NONE, timeout=20)
async def close_bioshake(client):
    await _helpers.close_client(client)


@step(name="Check shaker is idle", cache_policy=NONE, timeout=20)
async def check_shaker_idle(service) -> None:
    idle = await _helpers.read_shaker_idle(service)
    if not idle:
        raise RuntimeError("The BioShake is busy after leaving ECO mode")
    get_logger().info("BioShake reports idle")
