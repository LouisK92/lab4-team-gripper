"""Load and mix the washed plate."""

from shared.steps.bioshake import mix_plate
from shared.utils.operator_input import operator_confirm
from unitelabs.sdk import phase


@phase(name="01: Mix plate")
async def phase_mix(device: str) -> None:
    await operator_confirm(f"Place the coated, washed 96-well plate on {device}, with A1 at the back left.")
    await mix_plate(device, speed=500, duration=60)
