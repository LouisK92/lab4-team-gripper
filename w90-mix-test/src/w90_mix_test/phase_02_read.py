"""Phase 02: read a few wells on the Infinite 200 Pro and log the result."""

import json

from unitelabs.sdk import get_logger, phase

from ._steps import connect_step, list_commands_step, read_absorbance_step, retract_carrier_step


@phase(name="02: Read")
async def phase_read(wells: list[str]) -> dict:
    logger = get_logger()
    reader = await connect_step("Infinite 200 Pro")
    await list_commands_step(reader, ["measurement_controller", "carrier_controller"])

    await retract_carrier_step(reader)  # the read needs the carrier inside
    data = await read_absorbance_step(reader, wells=wells)
    logger.info(f"Raw reply from the reader: {data}")

    readings = dict(zip(data["WellIds"], data["Absorbances"], strict=True))
    result = {"protocol": "MIX-TEST", "wavelength_nm": data["Wavelength"], "readings": readings}
    logger.info("RESULT " + json.dumps(result))
    return result
