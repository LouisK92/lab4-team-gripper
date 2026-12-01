from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_shaker


@step(name="Mix plate on BioShake", cache_policy=NONE)
async def mix_plate(device: str, speed: int, duration: int) -> None:
    shaker, _client = await get_shaker(device)
    logger = get_logger()
    logger.info("Mixing plate at %d rpm for %d seconds", speed, duration)
    await shaker.configuration_service.leave_eco_mode()
    await shaker.clamp_controller.secure()
    try:
        await shaker.shaker_controller.start_for_time(speed=speed, acceleration=5, duration=duration)
    finally:
        await shaker.clamp_controller.release()
    logger.info("Mix complete and clamp released")
