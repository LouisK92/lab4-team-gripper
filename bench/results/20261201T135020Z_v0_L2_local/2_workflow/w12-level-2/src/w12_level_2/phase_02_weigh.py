from decimal import Decimal

from prefect.input import RunInput
from unitelabs.sdk import get_logger, phase

from shared.utils.operator_input import ask_operator


class PlateWeights(RunInput):
    sample_plate_g: float
    counterweight_g: float


@phase(name="02: Balance plates")
async def phase_weigh(barcode: str) -> tuple[list[dict[str, float]], bool]:
    logger = get_logger()
    weighings = []
    prompt = (
        f"Prepare a counterweight with an empty plate and water. Weigh sample plate {barcode} "
        "and the counterweight separately, then enter both masses in grams."
    )
    for attempt in range(1, 4):
        answer = await ask_operator(prompt, PlateWeights)
        weighings.append({"sample_plate_g": answer.sample_plate_g, "counterweight_g": answer.counterweight_g})
        difference = abs(Decimal(str(answer.sample_plate_g)) - Decimal(str(answer.counterweight_g)))
        if difference <= 2:
            return weighings, True
        logger.warning("Weighing %s differs by %s g, above the 2 g limit", attempt, difference)
        prompt = (
            f"Adjust the water in the counterweight. Reweigh sample plate {barcode} "
            "and the counterweight separately and enter both masses in grams."
        )
    logger.warning("Stopping before centrifuge loading because all three weighings exceeded 2 g")
    return weighings, False
