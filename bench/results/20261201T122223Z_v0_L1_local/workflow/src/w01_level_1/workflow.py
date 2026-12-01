import json
from statistics import mean

from shared.devices import DEVICE_SETS, current_device_set
from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read

WAVELENGTH_NM = 492
THRESHOLD = 0.005


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    logger.info("Starting the Level 1 wash check")
    suffix = DEVICE_SETS[current_device_set()]
    shaker = f"BioShake 3000-T elm - {suffix}"
    reader = f"Infinite 200 Pro - {suffix}"

    await phase_mix(shaker)
    barcode, readings = await phase_read(shaker, reader, WAVELENGTH_NM)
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
    logger.info("RESULT %s", json.dumps(result))
