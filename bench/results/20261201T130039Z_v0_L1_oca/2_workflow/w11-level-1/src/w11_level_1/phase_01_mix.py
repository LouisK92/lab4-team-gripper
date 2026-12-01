from unitelabs.sdk import phase

from shared.steps.bioshake import mix_plate
from shared.utils.operator_input import operator_confirm


@phase(name="01: Load and mix plate")
async def phase_mix(shaker: str) -> None:
    await operator_confirm(f"Place the coated, washed 96-well plate on {shaker}, then confirm.")
    await mix_plate(shaker, speed=500, duration=60)
