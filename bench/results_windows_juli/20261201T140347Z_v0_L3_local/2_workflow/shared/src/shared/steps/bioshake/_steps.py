"""Tracked BioShake operations."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Mix plate on BioShake", cache_policy=NONE)
async def mix_plate(device: str, speed: int, duration: int) -> None:
    logger = get_logger()
    logger.info("Mixing plate at %s rpm for %s seconds", speed, duration)
    service, client = await _helpers.get_bioshake_service(device)
    try:
        await _helpers.shake_plate(service, speed, duration)
    finally:
        await client.close()
    logger.info("Mix complete and clamp released")
