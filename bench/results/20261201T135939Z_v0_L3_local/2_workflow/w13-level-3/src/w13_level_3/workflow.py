import json

from unitelabs.sdk import get_logger, workflow

from shared.devices import DEVICE_SETS, current_device_set

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read
from .phase_03_analyze import phase_analyze


@workflow(name="Level 3")
async def standard_curve_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 3 standard curve")
    suffix = DEVICE_SETS[current_device_set()]
    await phase_mix(f"BioShake 3000-T elm - {suffix}")
    barcode, raw = await phase_read(f"Infinite 200 Pro - {suffix}")
    result = await phase_analyze(barcode, raw)
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
    logger.info("Level 3 standard curve complete")
