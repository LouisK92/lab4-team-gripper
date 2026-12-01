from unitelabs.sdk import phase

from shared.steps.pf400 import transfer_plate
from shared.steps.reader import extend_carrier, read_plate, retract_carrier


@phase(name="04: Read")
async def phase_read(points: dict) -> tuple[list[dict], dict[str, float]]:
    await extend_carrier()
    inbound = await transfer_plate(points, "P1", "VSPIN_LOADER", "READER")
    await retract_carrier()
    readings = await read_plate()
    await extend_carrier()
    outbound = await transfer_plate(points, "P1", "READER", "OUT_1")
    await retract_carrier()
    return [inbound, outbound], readings
