"""Load and mix the washed plate."""

from prefect.input import RunInput
from unitelabs.sdk import get_logger, phase

from shared.steps.bioshake import home_shaker, leave_eco_mode, release_clamp, secure_clamp, shake_plate, stop_shaker
from shared.utils.operator_input import ask_operator

from .state import PAUSE_TIMEOUT, SHAKE, RunState, now


class PlatePlaced(RunInput):
    plate_placed: bool


@phase(name="01: Load and mix plate", validate_parameters=False)
async def phase_mix(state: RunState):
    state.action = "leave shaker ECO mode"
    await leave_eco_mode(state.shaker)
    state.action = "stop shaker before loading"
    await stop_shaker(state.shaker)
    state.shaker_state = "stopped"
    state.action = "release shaker clamp for loading"
    await release_clamp(state.shaker)
    state.clamp = "released"

    state.action = "confirm shaker load"
    state.record("UNKNOWN")
    prompt = (
        f"Place the coated and washed plate from the bench onto {state.shaker}, lid off, A1 back-left. "
        "Confirm the plate is seated and hands are clear. The clamp closes on submission."
    )
    answer = await ask_operator(prompt, PlatePlaced, timeout=PAUSE_TIMEOUT, description=prompt)
    if not answer.plate_placed:
        raise ValueError("Operator did not confirm shaker load")
    state.answers["plate_placed"] = answer.plate_placed
    state.record(state.shaker)
    state.action = "secure shaker clamp"
    state.clamp = "UNKNOWN"
    await secure_clamp(state.shaker)
    state.clamp = "secured"
    state.action = "timed shake"
    state.shaker_state = "shake outcome unknown"
    await shake_plate(state.shaker, **SHAKE)
    state.stopped = now()
    state.shaker_state = "stopped, home unconfirmed"
    state.action = "home shaker with clamp secured"
    await home_shaker(state.shaker)
    state.shaker_state = "stopped and homed"
    state.action = "release shaker clamp after mixing"
    state.clamp = "UNKNOWN"
    await release_clamp(state.shaker)
    state.clamp = "released"
    get_logger().info("Mix ended at %s. %s", state.stopped.isoformat(), state.status())
