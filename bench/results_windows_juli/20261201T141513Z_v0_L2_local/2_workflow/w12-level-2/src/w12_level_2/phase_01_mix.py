from unitelabs.sdk import phase

from shared.steps.bioshake import shake_plate
from shared.utils.operator_input import operator_confirm


@phase(name="01: Mix")
async def phase_mix() -> None:
    await operator_confirm("Place the sample plate on the BioShake and confirm it is seated.")
    await shake_plate()
