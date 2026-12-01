from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Mix plate on BioShake", cache_policy=NONE)
async def mix_plate(device: str, speed: int, duration: int) -> None:
    get_logger().info("Mixing plate for %s s at %s rpm", duration, speed)
    await _helpers.shake_plate(device, speed, duration)
