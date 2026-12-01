import json
from statistics import mean

from unitelabs.sdk import get_logger, workflow

from shared.devices import current_device_set

from .phase_01_mix import phase_mix
from .phase_02_read import WAVELENGTH_NM, phase_read

THRESHOLD = 0.005


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 1 wash check")
    number = current_device_set().split("-")[1]
    shaker = f"BioShake 3000-T elm - Sim {number}"
    reader = f"Infinite 200 Pro - Sim {number}"

    await phase_mix(shaker)
    barcode, readings = await phase_read(shaker, reader)
    above_threshold = [well for well, value in readings.items() if value > THRESHOLD]
    result = {
        "protocol": "L1",
        "plate": barcode,
        "wavelength_nm": WAVELENGTH_NM,
        "readings": readings,
        "mean": mean(readings.values()),
        "above_threshold": above_threshold,
        "passed": not above_threshold,
    }
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
