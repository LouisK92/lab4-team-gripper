import json
from statistics import mean

from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read
from .phase_03_return import phase_return_plate

WAVELENGTH_NM = 492
THRESHOLD = 0.005


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 1 wash check")
    await phase_mix()
    barcode, readings = await phase_read(WAVELENGTH_NM)
    await phase_return_plate()

    above_threshold = [well for well, od in readings.items() if od > THRESHOLD]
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
