from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_shaker_service, shake_for_time


@step(name="Mix plate on BioShake", cache_policy=NONE)
async def mix_plate(device: str, speed: int, duration: int) -> None:
    logger = get_logger()
    logger.info("Mixing plate at %d rpm for %d seconds", speed, duration)
    shaker, client = await get_shaker_service(device)
    try:
        await shake_for_time(shaker, speed, duration)
    finally:
        await client.close()
    logger.info("Mix complete and clamp released")
