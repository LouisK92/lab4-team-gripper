from datetime import UTC, datetime

from prefect.runtime import flow_run
from unitelabs.sdk import get_logger, workflow

from shared.devices import current_device_set
from shared.steps._helpers import device_connections

from .common import log_result
from .phase_01_mix_and_weigh import phase_mix_and_weigh
from .phase_02_spin import phase_spin
from .phase_03_read_and_return import phase_read_and_return


@workflow(name="Spin Down")
async def spin_down_flow() -> None:
    logger = get_logger()
    number = current_device_set().split("-")[1]
    shaker = f"BioShake 3000-T elm - Sim {number}"
    centrifuge = f"SBS 300 Robotic - Sim {number}"
    reader = f"Infinite 200 Pro - Sim {number}"
    logger.info(
        "Level 2 run %s started at %s using %s, %s, %s",
        flow_run.id, datetime.now(UTC).isoformat(), shaker, centrifuge, reader,
    )

    async with device_connections():
        plate, weighings, balanced = await phase_mix_and_weigh(shaker)
        if balanced:
            spin = await phase_spin(centrifuge, plate)
            await phase_read_and_return(centrifuge, reader, plate, weighings, spin)
        else:
            log_result(plate, weighings)
    logger.info("Level 2 run %s completed at %s", flow_run.id, datetime.now(UTC).isoformat())
