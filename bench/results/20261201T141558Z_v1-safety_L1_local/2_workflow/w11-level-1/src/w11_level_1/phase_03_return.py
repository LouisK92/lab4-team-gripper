"""Return the plate to the operator and park the reader carrier."""

from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.steps.tecan import extend_carrier, retract_carrier
from shared.utils.operator_input import ask_operator

from .state import PAUSE_TIMEOUT, RunState


class PlateRemoved(RunInput):
    plate_removed: bool


@phase(name="03: Return plate", validate_parameters=False)
async def phase_return(state: RunState):
    state.action = "extend reader carrier for unloading"
    state.carrier = "UNKNOWN"
    await extend_carrier(state.reader)
    state.carrier = "extended"
    state.action = "confirm plate removal"
    state.operator_at_reader = True
    state.record("UNKNOWN")
    prompt = (
        f"Remove plate {state.barcode} from the extended carrier of {state.reader} and keep it with you, "
        "lid off and A1 back-left. Confirm your hands are clear. The empty carrier retracts on submission."
    )
    answer = await ask_operator(prompt, PlateRemoved, timeout=PAUSE_TIMEOUT, description=prompt)
    if not answer.plate_removed:
        raise ValueError("Operator did not confirm plate removal")
    state.answers["plate_removed"] = answer.plate_removed
    state.operator_at_reader = False
    state.record("operator")
    state.action = "retract empty carrier"
    state.carrier = "UNKNOWN"
    await retract_carrier(state.reader)
    state.carrier = "retracted"
