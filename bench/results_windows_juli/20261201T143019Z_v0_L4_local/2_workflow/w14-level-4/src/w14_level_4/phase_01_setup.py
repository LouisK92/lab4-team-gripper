from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.steps.pf400 import prepare_arm
from shared.utils.operator_input import ask_operator


class PlateLoaded(RunInput):
    barcode: str


@phase(name="01: Setup")
async def phase_setup() -> tuple[str, dict]:
    answer = await ask_operator(
        "Confirm that P1 is on IN_1 and its balanced counterweight CW is on IN_2. Enter the P1 barcode.",
        PlateLoaded,
    )
    return answer.barcode, await prepare_arm()
