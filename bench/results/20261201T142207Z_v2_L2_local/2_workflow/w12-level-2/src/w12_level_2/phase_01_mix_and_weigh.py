from decimal import Decimal
from math import isfinite

from prefect.input import RunInput
from unitelabs.sdk import get_logger, phase

from shared.steps import bioshake
from shared.steps._helpers import device_connections
from shared.utils.operator_input import ask_operator
from shared.utils.test_profile import scaled

from .common import PROMPT_TIMEOUT, cleanup


class Barcode(RunInput):
    barcode: str


class Weighing(RunInput):
    sample_plate_g: float
    counterweight_g: float


@phase(name="01: Mix and weigh")
async def phase_mix_and_weigh(shaker: str):
    logger = get_logger()
    plate = "UNKNOWN"
    location = "operator bench"
    clamp = "UNKNOWN"
    shaking = False
    async with device_connections():
        try:
            await bioshake.leave_eco_mode(shaker)
            await bioshake.verify_idle(shaker)
            await bioshake.release_clamp(shaker)
            clamp = "open"
            prompt = (
                f"Place the developed sample plate from the bench on {shaker}, A1 back-left, lid on. "
                "Enter its barcode and clear your hands before the clamp closes."
            )
            location = "UNKNOWN"
            answer = await ask_operator(prompt, Barcode, timeout=PROMPT_TIMEOUT, description=prompt)
            location = shaker
            plate = answer.barcode
            if not plate.strip():
                raise ValueError("Enter a nonblank sample plate barcode.")
            logger.info("Sample %s confirmed on %s", plate, shaker)
            clamp = "UNKNOWN"
            shaking = True
            await bioshake.secure_clamp(shaker)
            clamp = "secured"
            duration = scaled(120)
            logger.info("Shake speed=800 rpm acceleration=5 s duration=%s s", duration)
            await bioshake.shake(shaker, speed=800, acceleration=5, duration=duration)
            shaking = False
            clamp = "UNKNOWN"
            await bioshake.release_clamp(shaker)
            clamp = "open"

            weighings = []
            for attempt in range(1, 4):
                if attempt == 1:
                    instruction = f"Remove sample {plate} from {shaker} to the balance."
                else:
                    instruction = (
                        f"Adjust the water in the matching counterweight and reweigh sample {plate} and the counterweight."
                    )
                prompt = (
                    f"Weighing {attempt} of 3. {instruction} Weigh both plates on the balance "
                    "in their spin configuration with lids on. Return both to the bench, A1 back-left. "
                    "No device moves when you submit."
                )
                location = "UNKNOWN"
                weights = await ask_operator(prompt, Weighing, timeout=PROMPT_TIMEOUT, description=prompt)
                location = "operator bench"
                weighing = weights.model_dump(exclude={"description"})
                if any(not isfinite(weight) or weight <= 0 for weight in weighing.values()):
                    raise ValueError("Both plate weights must be finite and positive.")
                weighings.append(weighing)
                delta = abs(Decimal(str(weights.sample_plate_g)) - Decimal(str(weights.counterweight_g)))
                logger.info("Weighing %s %s, difference %s g", attempt, weighing, delta)
                if delta <= 2:
                    logger.info("Balance accepted. Both plates on operator bench. Shaker idle, clamp open.")
                    return plate, weighings, True

            logger.warning("Spin skipped after three weighings outside the 2 g limit.")
            logger.info("Sample %s and counterweight on operator bench. Shaker idle, clamp open.", plate)
            return plate, weighings, False
        except BaseException as error:
            logger.error("Mix and weigh FAILED (%s): %s", type(error).__name__, error)
            if shaking and await cleanup(bioshake.stop_shake, shaker):
                shaking = False
                if await cleanup(bioshake.home_shaker, shaker):
                    clamp = "open" if await cleanup(bioshake.release_clamp, shaker) else "UNKNOWN"
            logger.error(
                "Sample %s location %s. Counterweight bench or UNKNOWN during weighing. "
                "Shaker clamp %s, motion %s. Do not reach into the shaker until its state is verified.",
                plate, location, clamp, "UNKNOWN" if shaking else "idle or awaiting inspection",
            )
            raise
