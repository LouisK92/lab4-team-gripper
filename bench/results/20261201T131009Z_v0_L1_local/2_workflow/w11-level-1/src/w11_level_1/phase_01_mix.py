from unitelabs.sdk import phase

from shared.devices import current_device_set
from shared.steps.bioshake import mix_plate
from shared.utils.operator_input import operator_confirm


@phase(name="01: Mix plate")
async def phase_mix() -> None:
    number = current_device_set().split("-")[1]
    shaker = f"BioShake 3000-T elm - Sim {number}"
    await operator_confirm(f"Place the coated and washed 96-well plate on the {shaker} and confirm.")
    await mix_plate(shaker, speed=500, duration=60)
