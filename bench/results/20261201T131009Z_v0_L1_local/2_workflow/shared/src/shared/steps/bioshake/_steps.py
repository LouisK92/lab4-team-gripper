from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_service, shake_plate


@step(name="Mix plate on BioShake", cache_policy=NONE)
async def mix_plate(device: str, speed: int, duration: int) -> None:
    logger = get_logger()
    logger.info("Mixing on %s at %d rpm for %d seconds", device, speed, duration)
    service, _client = await get_service(device)
    await shake_plate(service, speed, duration)
    logger.info("Mix complete and clamp released")
