"""Orchestrate the Level 3 standard-curve protocol."""

import json

from shared.devices import DEVICE_SETS, current_device_set
from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read
from .phase_03_analyze import phase_analyze


@workflow(name="Level 3")
async def standard_curve_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 3 standard curve")
    suffix = DEVICE_SETS[current_device_set()]
    shaker = f"BioShake 3000-T elm - {suffix}"
    reader = f"Infinite 200 Pro - {suffix}"
    await phase_mix(shaker)
    barcode, reads = await phase_read(shaker, reader)
    result = await phase_analyze(barcode, reads)
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
    logger.info("Finished Level 3 standard curve")
