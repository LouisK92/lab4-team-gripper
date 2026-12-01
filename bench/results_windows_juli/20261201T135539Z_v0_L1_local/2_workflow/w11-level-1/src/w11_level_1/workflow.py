import json
from statistics import mean

from unitelabs.sdk import get_logger, workflow

from shared.devices import DEVICE_SETS, current_device_set
from shared.steps.plate_reader import WAVELENGTH_NM

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read
from .phase_03_unload import phase_unload


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 1 wash check")
    suffix = DEVICE_SETS[current_device_set()]
    reader = f"Infinite 200 Pro - {suffix}"
    await phase_mix(f"BioShake 3000-T elm - {suffix}")
    plate, readings = await phase_read(reader)
    await phase_unload(reader)

    above_threshold = [well for well, reading in readings.items() if reading > 0.005]
    result = {
        "protocol": "L1",
        "plate": plate,
        "wavelength_nm": WAVELENGTH_NM,
        "readings": readings,
        "mean": mean(readings.values()),
        "above_threshold": above_threshold,
        "passed": not above_threshold,
    }
    logger.info("RESULT %s", json.dumps(result))
    logger.info("Level 1 wash check complete")
