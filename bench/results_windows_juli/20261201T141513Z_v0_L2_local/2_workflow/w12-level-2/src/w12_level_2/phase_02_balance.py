from decimal import Decimal

from prefect.input import RunInput
from pydantic import FiniteFloat
from unitelabs.sdk import get_logger, phase

from shared.utils.operator_input import ask_operator


class Barcode(RunInput):
    barcode: str


class Weighing(RunInput):
    sample_plate_g: FiniteFloat
    counterweight_g: FiniteFloat


@phase(name="02: Balance")
async def phase_balance() -> tuple[str, list[dict[str, float]], bool]:
    plate = await ask_operator(
        "Remove the sample plate from the BioShake and enter its barcode.", Barcode
    )
    prompt = "Weigh the sample plate and the water-filled counterweight plate separately in grams."
    weighings = []
    logger = get_logger()
    for attempt in range(1, 4):
        answer = await ask_operator(prompt, Weighing)
        weighings.append({
            "sample_plate_g": answer.sample_plate_g,
            "counterweight_g": answer.counterweight_g,
        })
        difference = abs(Decimal(str(answer.sample_plate_g)) - Decimal(str(answer.counterweight_g)))
        if difference <= 2:
            return plate.barcode, weighings, True
        logger.warning("Weighing %d differs by %s g (limit 2 g)", attempt, difference)
        prompt = "Adjust the water in the counterweight, then weigh both plates again in grams."
    logger.warning("Stopping after three out-of-tolerance weighings with both plates at the balance.")
    return plate.barcode, weighings, False
