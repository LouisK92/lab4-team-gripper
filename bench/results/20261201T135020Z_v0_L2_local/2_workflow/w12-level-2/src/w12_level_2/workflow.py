import json
from statistics import mean

from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_weigh import phase_weigh
from .phase_03_spin import phase_spin
from .phase_04_read import phase_read


@workflow(name="Level 2")
async def spin_down_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 2 spin-down")
    wavelength_nm = 492
    barcode = await phase_mix()
    weighings, balanced = await phase_weigh(barcode)
    spin = await phase_spin(barcode) if balanced else None
    readings = await phase_read(barcode, wavelength_nm) if balanced else {}
    result = {
        "protocol": "L2",
        "plate": barcode,
        "weighings": weighings,
        "spin": spin,
        "wavelength_nm": wavelength_nm,
        "readings": readings,
        "mean": mean(readings.values()) if readings else None,
    }
    logger.info("Level 2 finished")
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
