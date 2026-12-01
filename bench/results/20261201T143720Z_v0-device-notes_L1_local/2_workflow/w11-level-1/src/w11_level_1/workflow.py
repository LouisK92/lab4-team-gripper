import json

from unitelabs.sdk import get_logger, workflow

from shared.devices import DEVICE_SETS, current_device_set

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read


@workflow(name="Wash Check")
async def wash_check_flow() -> None:
    logger = get_logger()
    suffix = DEVICE_SETS[current_device_set()]
    shaker = f"BioShake 3000-T elm - {suffix}"
    reader = f"Infinite 200 Pro - {suffix}"
    logger.info("Starting Level 1 wash check")
    await phase_mix(shaker)
    result = await phase_read(shaker, reader)
    logger.info("Level 1 wash check complete")
    logger.info(f"RESULT {json.dumps(result, allow_nan=False)}")
