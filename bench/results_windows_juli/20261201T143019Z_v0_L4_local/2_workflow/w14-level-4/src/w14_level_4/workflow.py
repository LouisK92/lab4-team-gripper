import json
from statistics import mean

from unitelabs.sdk import get_logger, workflow

from .phase_01_setup import phase_setup
from .phase_02_mix import phase_mix
from .phase_03_spin import phase_spin
from .phase_04_read import phase_read
from .phase_05_unload import phase_unload


@workflow(name="Level 4")
async def lights_out_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 4")
    barcode, points = await phase_setup()
    history = await phase_mix(points)
    history.extend(await phase_spin(points))
    read_history, readings = await phase_read(points)
    history.extend(read_history)
    await phase_unload()
    result = {
        "protocol": "L4",
        "plate": barcode,
        "history": history,
        "readings": readings,
        "mean": mean(readings.values()),
    }
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
