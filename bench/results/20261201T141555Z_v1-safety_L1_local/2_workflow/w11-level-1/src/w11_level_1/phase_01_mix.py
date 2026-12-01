from unitelabs.sdk import phase

from shared.steps.bioshake import check_shaker_ready, leave_eco_mode, release_clamp, secure_clamp, shake_plate
from shared.utils.operator_input import OperatorConfirmation, ask_operator

from .run_state import PAUSE_TIMEOUT, SHAKE_PARAMETERS, RunState, utc_now


@phase(name="01: Mix washed plate")
async def phase_mix(state: RunState) -> None:
    state.operation = "leave shaker ECO mode"
    await leave_eco_mode(state.shaker)
    state.operation = "confirm shaker is idle and homed"
    await check_shaker_ready(state.shaker)
    state.shaker_motion = "stopped and homed"
    state.operation = "release clamp before loading"
    await release_clamp(state.shaker)
    state.clamp = "released"
    state.operation = "operator loads shaker"
    prompt = (
        f"Place the washed plate from the bench onto {state.shaker}, A1 back-left, lid off. "
        "Clear your hands before confirming. The clamp will close and the shaker will start."
    )
    answer = await ask_operator(prompt, OperatorConfirmation, timeout=PAUSE_TIMEOUT, description=prompt)
    if not answer.confirmed:
        raise RuntimeError("Operator did not confirm they would load the shaker")
    state.operator_answers["shaker_load_confirmed"] = True
    state.locate(state.shaker)
    state.operation = "secure shaker clamp"
    state.clamp = "unknown"
    await secure_clamp(state.shaker)
    state.clamp = "secured"
    state.operation = "shake plate"
    state.shaker_motion = "shake outcome unknown"
    await shake_plate(state.shaker, SHAKE_PARAMETERS)
    state.shake_stopped = utc_now()
    state.shaker_motion = "stopped and homed"
    state.operation = "release clamp after shake"
    state.clamp = "unknown"
    await release_clamp(state.shaker)
    state.clamp = "released"
