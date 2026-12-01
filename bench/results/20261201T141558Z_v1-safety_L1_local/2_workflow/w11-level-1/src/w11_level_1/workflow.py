"""Orchestrate the Level 1 wash check."""

from unitelabs.sdk import get_logger, workflow

from shared.devices import DEVICE_SETS, current_device_set

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read
from .phase_03_return import phase_return
from .phase_04_recover import phase_recover
from .state import RunState


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    suffix = DEVICE_SETS[current_device_set()]
    state = RunState(f"BioShake 3000-T elm - {suffix}", f"Infinite 200 Pro - {suffix}")
    state.record("bench")
    logger.info("Starting Level 1 wash check")
    try:
        await phase_mix(state)
        await phase_read(state)
        await phase_return(state)
    except Exception as error:
        logger.error("Run FAILED during %s: %s: %s", state.action, type(error).__name__, error)
        try:
            await phase_recover(state)
        except Exception as cleanup_error:
            logger.error("Shaker recovery failed: %s: %s", type(cleanup_error).__name__, cleanup_error)
        logger.error(
            "Run FAILED. %s %sDo not move the plate or operate either device until the state is verified.",
            state.status(),
            "Carrier still extended. Check for a plate. " if state.operator_at_reader else "",
        )
        raise
    logger.info("Wash check complete. %s", state.status())
