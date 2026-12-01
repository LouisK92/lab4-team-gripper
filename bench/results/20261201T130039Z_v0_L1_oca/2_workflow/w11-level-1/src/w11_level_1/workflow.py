import json
from statistics import fmean

from unitelabs.sdk import get_logger, workflow

from shared.devices import current_device_set

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read


@workflow(name="Level 1")
async def wash_check_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 1 wash check")
    _, number = current_device_set().split("-")
    shaker = f"BioShake 3000-T elm - Sim {number}"
    reader = f"Infinite 200 Pro - Sim {number}"
    wavelength = 492

    await phase_mix(shaker)
    barcode, readings = await phase_read(shaker, reader, wavelength)

    above_threshold = [well for well, value in readings.items() if value > 0.005]
    result = {
        "protocol": "L1",
        "plate": barcode,
        "wavelength_nm": wavelength,
        "readings": readings,
        "mean": fmean(readings.values()),
        "above_threshold": above_threshold,
        "passed": not above_threshold,
    }
    logger.info("RESULT %s", json.dumps(result))
