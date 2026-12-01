from prefect.runtime import flow_run
from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read
from .phase_03_return import phase_return
from .phase_04_recover import phase_recover
from .run_state import RunState, utc_now


@workflow(name="Wash Check")
async def wash_check_flow() -> None:
    logger = get_logger()
    state = RunState()
    logger.info("Starting Level 1 wash check on %s and %s", state.shaker, state.reader)
    try:
        await phase_mix(state)
        await phase_read(state, flow_run.id)
        await phase_return(state)
    except Exception as error:
        logger.error("Wash check FAILED during %s: %s: %s", state.operation, type(error).__name__, error)
        if state.shaker_motion == "shake outcome unknown":
            try:
                await phase_recover(state)
            except Exception:
                logger.exception("Shaker recovery failed")
        logger.error(
            "Run FAILED. %s Keep hands clear and do not move either device until its state is verified. "
            "If the carrier is still extended, check for a partially placed plate.",
            state.status(),
        )
        raise
    logger.info("Wash check complete at %s. %s", utc_now().isoformat(), state.status())
