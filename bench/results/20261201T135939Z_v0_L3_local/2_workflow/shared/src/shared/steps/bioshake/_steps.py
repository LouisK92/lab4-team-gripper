from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_service, shake


@step(name="Shake plate", cache_policy=NONE)
async def shake_plate(device: str, speed: int, duration: int) -> None:
    logger = get_logger()
    logger.info("Mixing at %s rpm for %s seconds", speed, duration)
    service, client = await get_service(device)
    try:
        await shake(service, speed=speed, duration=duration)
    finally:
        await client.close()
    logger.info("Mixing complete and clamp released")
