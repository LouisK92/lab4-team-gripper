from unitelabs.sdk import phase

from shared.steps.bioshake import mix_plate_step
from shared.utils.operator_input import operator_confirm


@phase(name="01: Mix plate")
async def phase_mix(shaker: str) -> None:
    await operator_confirm(
        f"Place the coated, washed 96-well plate on {shaker}, with A1 at the back left. "
        "Clear the shaker nest and confirm."
    )
    await mix_plate_step(shaker, speed=500, acceleration=5, duration=60)
