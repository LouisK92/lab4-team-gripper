"""Orchestrate the Level 1 wash check."""

import asyncio

from prefect.runtime import flow_run
from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read
from .phase_03_unload import phase_unload
from .phase_04_recover import phase_recover
from .phase_05_close import phase_close
from .state import WashCheck


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    run = WashCheck()
    logger.info("Starting Level 1 wash check")
    try:
        await phase_mix(run)
        await phase_read(run, flow_run.id)
        await phase_unload(run)
    except (Exception, asyncio.CancelledError) as error:
        logger.error("Run failed during %s: %s: %s", run.action, type(error).__name__, error)
        try:
            await phase_recover(run)
        except (Exception, asyncio.CancelledError):
            logger.exception("Shaker recovery failed")
        logger.error(
            "RUN FAILED during %s (%s: %s). %s Keep hands clear and verify plate and device "
            "positions before issuing commands. If the carrier is extended, check for a plate.",
            run.action, type(error).__name__, error, run.status(),
        )
        raise
    finally:
        try:
            await phase_close(run)
        except (Exception, asyncio.CancelledError):
            logger.exception("Device connection cleanup phase failed")
    logger.info("Wash check completed. %s", run.status())
