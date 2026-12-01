"""Mix the plate before reading."""

from shared.steps.bioshake import mix_plate
from shared.utils.operator_input import operator_confirm
from unitelabs.sdk import phase


@phase(name="01: Mix assay plate")
async def phase_mix(shaker: str) -> None:
    await operator_confirm(
        f"Place the prepared Level 3 assay plate on {shaker} with A1 at the back left, then confirm."
    )
    await mix_plate(shaker, speed=600, duration=60)
