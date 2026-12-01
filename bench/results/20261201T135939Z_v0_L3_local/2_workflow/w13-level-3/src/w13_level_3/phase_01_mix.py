from unitelabs.sdk import phase

from shared.steps.bioshake import shake_plate
from shared.utils.operator_input import operator_confirm


@phase(name="01: Mix plate")
async def phase_mix(shaker: str) -> None:
    await operator_confirm(f"Place the Level 3 standard curve plate on {shaker} with A1 at the back left.")
    await shake_plate(shaker, speed=600, duration=60)
