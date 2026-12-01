from datetime import UTC, datetime

from unitelabs.sdk import get_logger, phase

from shared.steps.bioshake import (
    close_bioshake,
    connect_bioshake,
    home_shaker,
    leave_eco_mode,
    release_clamp,
    secure_clamp,
    shake_plate,
    stop_shaker,
)
from shared.utils.operator_input import OperatorConfirmation, ask_operator
from shared.utils.test_profile import scaled


SHAKE_SPEED = 500
SHAKE_ACCELERATION = 5


@phase(name="01: Mix")
async def phase_mix(shaker: str) -> dict:
    logger = get_logger()
    location = "bench"
    clamp = "unknown"
    motion = "unknown"
    action = "connect to shaker"
    client = None
    try:
        service, client = await connect_bioshake(shaker)
        action = "leave ECO mode"
        await leave_eco_mode(service)
        action = "open clamp before loading"
        await release_clamp(service)
        clamp = "open"
        motion = "idle"
        action = "confirm shaker loading"
        location = "UNKNOWN"
        prompt = (
            f"Place the coated, washed barcoded plate from the bench on {shaker}, "
            "A1 back-left, lid off. Clear your hands. Confirm to close the clamp and start shaking."
        )
        answer = await ask_operator(prompt, OperatorConfirmation, timeout=90, description=prompt)
        if not answer.confirmed:
            raise RuntimeError("Shaker loading was not confirmed")
        location = shaker
        logger.info("Plate confirmed on %s", location)
        action = "secure clamp"
        clamp = "unknown"
        await secure_clamp(service)
        clamp = "secured"
        duration = scaled(60)
        action = "shake plate"
        motion = "unknown after shake failure"
        started = datetime.now(UTC)
        await shake_plate(service, speed=SHAKE_SPEED, acceleration=SHAKE_ACCELERATION, duration=duration)
        ended = datetime.now(UTC)
        motion = "idle"
        action = "release clamp after shake"
        clamp = "unknown"
        await release_clamp(service)
        clamp = "open"
        logger.info("Plate on %s. Shaker idle, clamp open, heater untouched.", location)
        return {"started": started, "ended": ended, "duration": duration}
    except Exception as error:
        logger.error("Level 1 FAILED during %s: %s: %s", action, type(error).__name__, error)
        if action == "shake plate":
            try:
                await stop_shaker(service)
                motion = "stopped"
                await home_shaker(service)
                motion = "stopped and homed"
                clamp = "unknown"
                await release_clamp(service)
                clamp = "open"
            except Exception:
                logger.exception("Shaker recovery failed")
        logger.error(
            "Plate location %s. %s motion %s, clamp %s, heater untouched. Reader unused. "
            "Keep hands clear and verify the plate and clamp before operating the shaker.",
            location, shaker, motion, clamp,
        )
        raise
    finally:
        if client is not None:
            try:
                await close_bioshake(client)
            except Exception:
                logger.exception("Device client cleanup step failed")
