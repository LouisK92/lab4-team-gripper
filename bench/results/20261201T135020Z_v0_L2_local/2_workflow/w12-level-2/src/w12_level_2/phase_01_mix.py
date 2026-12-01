from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.steps.bioshake import shake_plate
from shared.utils.operator_input import ask_operator, operator_confirm


class SamplePlate(RunInput):
    barcode: str


@phase(name="01: Mix sample plate")
async def phase_mix() -> str:
    plate = await ask_operator(
        "Place the developed sample plate on the BioShake with A1 at the back left and enter its barcode.",
        SamplePlate,
    )
    await shake_plate()
    await operator_confirm(f"Remove sample plate {plate.barcode} from the BioShake and take it to the balance.")
    return plate.barcode
