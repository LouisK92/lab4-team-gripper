"""Mix and read a washed 96-well plate."""

import json

from shared.devices import DEVICE_SETS, current_device_set
from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 1 wash check")
    suffix = DEVICE_SETS[current_device_set()]
    await phase_mix(f"BioShake 3000-T elm - {suffix}")
    result = await phase_read(f"Infinite 200 Pro - {suffix}")
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
    logger.info("Level 1 wash check complete")
