"""Prepare the shaker and mix the plate."""

from asyncio import CancelledError

from shared.steps.bioshake import (
    home_shaker,
    leave_eco_mode,
    read_shaker_state,
    release_clamp,
    secure_clamp,
    shake_plate,
    stop_shaker,
)
from shared.utils.operator_input import OperatorConfirmation, ask_operator
from shared.utils.test_profile import scaled
from unitelabs.sdk import get_logger, phase

from .run_state import RunState

SPEED = 500
ACCELERATION = 5
PAUSE_TIMEOUT = 120


@phase(name="01: Mix")
async def phase_mix(state: RunState) -> None:
    state.begin("Leave shaker ECO mode")
    await leave_eco_mode(state.shaker)
    state.begin("Verify shaker is stopped")
    shaker_state = await read_shaker_state(state.shaker)
    get_logger().info("Shaker state provider reported %r", shaker_state)
    if shaker_state != "stop":
        raise RuntimeError(f"Expected shaker state 'stop', got {shaker_state!r}")
    state.shaker_motion = "stopped"

    state.begin("Release clamp before loading")
    await release_clamp(state.shaker)
    state.clamp = "open"
    state.begin("Confirm plate loading onto shaker")
    prompt = (
        f"Move the coated, washed 96-well plate from the bench to {state.shaker}, "
        "lid off and A1 at the back left. Clear your hands before confirming. "
        "The shaker clamp will close when you submit."
    )
    answer = await ask_operator(
        prompt, OperatorConfirmation, timeout=PAUSE_TIMEOUT, description=prompt,
    )
    if not answer.confirmed:
        raise ValueError("Shaker loading and hands clear were not confirmed")
    state.place(state.shaker, "operator confirmed shaker loading")

    state.begin("Secure shaker clamp")
    state.clamp = "UNKNOWN"
    await secure_clamp(state.shaker)
    state.clamp = "secured"

    state.shake_duration = int(scaled(60))
    state.begin(
        f"Shake at {SPEED} rpm, acceleration {ACCELERATION} s, duration {state.shake_duration} s"
    )
    state.shaker_motion = "UNKNOWN"
    try:
        await shake_plate(
            state.shaker, speed=SPEED, acceleration=ACCELERATION, duration=state.shake_duration,
        )
    except BaseException as error:
        get_logger().error("Shake failed: %s: %s", type(error).__name__, error)
        try:
            await stop_shaker(state.shaker)
            await home_shaker(state.shaker)
            state.shaker_motion = "idle and homed"
            state.clamp = "UNKNOWN"
            await release_clamp(state.shaker)
            state.clamp = "open"
        except (Exception, CancelledError):
            get_logger().exception("Shaker recovery failed or was cancelled")
        raise
    state.shaker_motion = "idle and homed"
    state.begin("Release clamp after mixing")
    state.clamp = "UNKNOWN"
    await release_clamp(state.shaker)
    state.clamp = "open"
