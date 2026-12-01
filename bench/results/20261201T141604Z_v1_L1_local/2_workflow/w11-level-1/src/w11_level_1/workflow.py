"""Level 1 workflow entry point."""

from datetime import UTC, datetime

from prefect.runtime import flow_run
from unitelabs.sdk import get_logger, workflow

from shared.devices import current_device_set

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read
from .phase_03_return import phase_return


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    suffix = current_device_set().split("-")[1]
    shaker = f"BioShake 3000-T elm - Sim {suffix}"
    reader = f"Infinite 200 Pro - Sim {suffix}"
    started = datetime.now(UTC).isoformat()
    logger.info("Starting Level 1 on %s and %s", shaker, reader)
    shake_settings = await phase_mix(shaker)
    barcode = await phase_read(reader, shaker, shake_settings, flow_run.id, started)
    await phase_return(reader, barcode)
    logger.info("Completed Level 1 at %s", datetime.now(UTC).isoformat())
