from unitelabs.sdk import phase

from shared.steps.bioshake import mix_plate
from shared.utils.operator_input import operator_confirm


@phase(name="01: Mix plate")
async def phase_mix(device: str) -> None:
    await operator_confirm(
        "Place the barcode-labeled washed 96-well plate from the bench flat in the BioShake nest."
    )
    await mix_plate(device, speed=500, duration=60)
