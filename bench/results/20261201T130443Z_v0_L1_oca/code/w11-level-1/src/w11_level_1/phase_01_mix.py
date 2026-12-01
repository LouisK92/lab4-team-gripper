from unitelabs.sdk import phase

from shared.steps.bioshake import mix_plate
from shared.utils.operator_input import operator_confirm


@phase(name="01: Mix Plate")
async def phase_mix() -> None:
    await operator_confirm("Place the coated, washed plate on the BioShake and confirm it is seated.")
    await mix_plate(speed=500, duration=60)
