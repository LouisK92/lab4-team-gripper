from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import mix_plate


@step(name="Mix plate on BioShake", cache_policy=NONE)
async def mix_plate_step(device: str, speed: int, acceleration: int, duration: int) -> None:
    logger = get_logger()
    logger.info(f"Mixing plate on {device} for {duration} s at {speed} rpm")
    await mix_plate(device, speed, acceleration, duration)
    logger.info("Mix complete and clamp released")
