from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import mix_plate


@step(name="Mix Plate", cache_policy=NONE)
async def shake_plate(device: str) -> None:
    logger = get_logger()
    logger.info("Mixing plate at 500 rpm for 60 seconds")
    await mix_plate(device)
    logger.info("Mix complete and clamp released")
