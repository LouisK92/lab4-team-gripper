from datetime import UTC, datetime

from unitelabs.sdk import get_logger, workflow

from shared.devices import current_device_set

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read_and_return


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    started = datetime.now(UTC)
    suffix = current_device_set().split("-")[1]
    shaker = f"BioShake 3000-T elm - Sim {suffix}"
    reader = f"Infinite 200 Pro - Sim {suffix}"
    get_logger().info("Starting Level 1 wash check")
    mix = await phase_mix(shaker)
    await phase_read_and_return(shaker, reader, started, mix)
    get_logger().info("Level 1 completed. Plate with operator, reader empty and retracted, shaker idle and open.")
