from unitelabs.sdk import phase

from shared.steps.bioshake import shake_plate
from shared.utils.operator_input import operator_confirm


@phase(name="01: Mix Plate")
async def phase_mix(device: str) -> None:
    await operator_confirm(
        "Place the coated, washed 96-well plate from the bench on the BioShake "
        "with A1 at the back left, then confirm."
    )
    await shake_plate(device)
