import json
from statistics import mean

from unitelabs.sdk import get_logger, workflow

from shared.devices import DEVICE_SETS, current_device_set
from shared.steps.tecan import WAVELENGTH_NM

from .phase_01_request import phase_request
from .phase_02_read import phase_read
from .phase_03_teardown import phase_teardown


@workflow(name="Level 5")
async def manual_read_flow() -> None:
    logger = get_logger()
    logger.info("Starting Level 5 manual read")
    request, lid_removed, operator_steps = await phase_request()
    carrier: list[dict] = []
    readings: dict[str, float] = {}
    spill = None
    if lid_removed:
        device = f"Infinite 200 Pro - {DEVICE_SETS[current_device_set()]}"
        readings, load_steps, read_moves = await phase_read(device, request)
        spill, unload_steps, teardown_moves = await phase_teardown(device, request.barcode)
        operator_steps = [*operator_steps, *load_steps, *unload_steps]
        carrier = [*read_moves, *teardown_moves]

    result = {
        "protocol": "L5",
        "plate": request.barcode,
        "initials": request.initials,
        "read_mode": request.read_mode,
        "wavelength_nm": WAVELENGTH_NM,
        "readings": readings,
        "mean": mean(readings.values()) if readings else None,
        "operator_steps": operator_steps,
        "spill": spill,
        "carrier": carrier,
        "carrier_retracted": True,
    }
    if not lid_removed:
        result["stopped"] = "lid"
    logger.info("RESULT %s", json.dumps(result, allow_nan=False))
