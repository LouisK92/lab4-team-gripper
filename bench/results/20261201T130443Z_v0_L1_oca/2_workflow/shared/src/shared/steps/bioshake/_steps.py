from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import shake_plate


@step(name="Mix Plate on BioShake", cache_policy=NONE)
async def mix_plate(speed: int, duration: int) -> None:
    logger = get_logger()
    logger.info("Mixing at %d rpm for %d seconds", speed, duration)
    await shake_plate(speed, duration)
    logger.info("Mix complete and clamp released")
