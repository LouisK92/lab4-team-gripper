from unitelabs.sdk import phase

from shared.steps.bioshake import shake_plate
from shared.steps.pf400 import transfer_plate


@phase(name="02: Mix")
async def phase_mix(points: dict) -> list[dict]:
    move = await transfer_plate(points, "P1", "IN_1", "BIOSHAKE")
    await shake_plate(speed=500, duration=60)
    return [move]
