"""Orchestrate the wash check and report the result."""

import json

from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read


@workflow(name="Wash Check")
async def wash_check_flow() -> None:
    logger = get_logger()
    logger.info("Starting the Level 1 wash check")
    await phase_mix()
    result = await phase_read()
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
