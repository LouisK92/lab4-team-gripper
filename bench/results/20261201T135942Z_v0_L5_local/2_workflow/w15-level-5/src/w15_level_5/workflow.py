"""Orchestrate the operator-guided Level 5 plate read."""

import json
from statistics import mean

from shared.devices import current_device_set
from unitelabs.sdk import get_logger, workflow

from .phase_01_request import phase_request
from .phase_02_read import phase_read
from .phase_03_teardown import phase_teardown


@workflow(name="Level 5")
async def manual_read_flow() -> None:
    logger = get_logger()
    logger.info("Starting manual plate read")
    request, lid_removed, operator_steps = await phase_request()
    result = {
        "protocol": "L5",
        "plate": request["barcode"],
        "initials": request["initials"],
        "read_mode": request["read_mode"],
        "wavelength_nm": 492,
        "readings": {},
        "mean": None,
        "operator_steps": operator_steps,
        "spill": None,
        "carrier": [],
        "carrier_retracted": True,
    }
    if lid_removed:
        suffix = current_device_set().split("-", 1)[1]
        device = f"Infinite 200 Pro - Sim {suffix}"
        readings, load_log, read_carrier = await phase_read(
            device, request["barcode"], request["read_mode"], result["wavelength_nm"]
        )
        spill, unload_log, teardown_carrier = await phase_teardown(device, request["barcode"])
        result.update(
            readings=readings,
            mean=mean(readings.values()),
            operator_steps=operator_steps + load_log + unload_log,
            spill=spill,
            carrier=read_carrier + teardown_carrier,
        )
    else:
        result["stopped"] = "lid"
    logger.info("RESULT %s", json.dumps(result))
