"""Load and mix the plate."""

from unitelabs.sdk import get_logger, phase

from shared.steps.bioshake import home_shaker, leave_eco_mode, release_clamp, secure_clamp, shake_for_time, stop_shaker
from shared.utils.test_profile import scaled

from .operator import confirm_transfer


@phase(name="01: Mix plate")
async def phase_mix(shaker: str) -> dict:
    logger = get_logger()
    location = "bench (protocol start)"
    clamp = "UNKNOWN"
    action = "leave ECO mode"
    try:
        await leave_eco_mode(shaker)
        action = "release clamp for loading"
        await release_clamp(shaker)
        clamp = "open"
        action = "confirm plate loading"
        location = "UNKNOWN"
        await confirm_transfer(
            f"Move the coated, washed plate from the bench to {shaker}, A1 back-left. "
            "Keep its lid on if supplied. Confirm the plate is seated and hands are clear. "
            "The shaker clamp will close and mixing will start."
        )
        location = shaker
        settings = dict(speed=500, acceleration=5, duration=scaled(60))
        action = "secure clamp"
        clamp = "UNKNOWN"
        await secure_clamp(shaker)
        clamp = "secured"
        action = "timed shake"
        logger.info("Shake parameters: %s", settings)
        await shake_for_time(shaker, **settings)
        action = "release clamp after shake"
        clamp = "UNKNOWN"
        await release_clamp(shaker)
    except BaseException as error:
        logger.error("Run FAILED during %s: %s: %s", action, type(error).__name__, error)
        motion = "UNKNOWN"
        if action in {"secure clamp", "timed shake"}:
            try:
                await stop_shaker(shaker)
                await home_shaker(shaker)
                motion = "stopped and homed"
                clamp = "UNKNOWN"
                await release_clamp(shaker)
                clamp = "open"
            except BaseException as cleanup_error:
                logger.error("Shaker recovery failed: %s: %s", type(cleanup_error).__name__, cleanup_error)
        elif action in {"confirm plate loading", "release clamp after shake"}:
            motion = "idle"
        logger.error(
            "Run FAILED. Plate location: %s. Shaker motion: %s, clamp: %s. "
            "Keep hands clear and verify the device and plate before recovery.",
            location, motion, clamp,
        )
        raise
    logger.info("Plate on %s; shaker idle, clamp open, heater untouched (off)", shaker)
    return settings
