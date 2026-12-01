"""Return the plate to the operator and retract the empty carrier."""

from shared.steps.infinite_200 import extend_carrier, retract_carrier
from shared.utils.operator_input import OperatorConfirmation, ask_operator
from unitelabs.sdk import phase

from .phase_01_mix import PAUSE_TIMEOUT
from .run_state import RunState


@phase(name="03: Return plate")
async def phase_return(state: RunState) -> None:
    state.begin("Extend reader carrier for unloading")
    state.carrier = "UNKNOWN"
    await extend_carrier(state.reader)
    state.carrier = "extended"

    state.begin("Confirm operator has removed the plate")
    prompt = (
        f"Remove plate {state.barcode} from the extended carrier of {state.reader} and keep it with you. "
        "Keep the lid off and A1 at the back left while lifting. Clear your hands before confirming. "
        "The empty carrier will retract when you submit."
    )
    state.place("UNKNOWN", "reader unloading pending")
    answer = await ask_operator(
        prompt, OperatorConfirmation, timeout=PAUSE_TIMEOUT, description=prompt,
    )
    if not answer.confirmed:
        raise ValueError("Plate removal and hands clear were not confirmed")
    state.place("operator", "operator confirmed plate removal")

    state.begin("Retract empty reader carrier")
    state.carrier = "UNKNOWN"
    await retract_carrier(state.reader)
    state.carrier = "retracted"
