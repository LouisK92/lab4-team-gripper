"""Level 1 wash check orchestration."""

from prefect.runtime import flow_run
from shared.devices import current_device_set
from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read
from .phase_03_return import phase_return
from .run_state import RunState


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    number = current_device_set().split("-")[1]
    state = RunState(
        run_id=flow_run.id,
        shaker=f"BioShake 3000-T elm - Sim {number}",
        reader=f"Infinite 200 Pro - Sim {number}",
    )
    logger.info("Starting Level 1 run %s", state.run_id)
    try:
        await phase_mix(state)
        await phase_read(state)
        await phase_return(state)
    except Exception as error:
        logger.error(
            "Level 1 FAILED during %s: %s: %s",
            state.action, type(error).__name__, error,
        )
        logger.error(
            "%s. Keep hands clear of both devices. Check the plate and carrier position before issuing any motion.",
            state.summary(),
        )
        raise
    logger.info("Level 1 complete. %s", state.summary())
