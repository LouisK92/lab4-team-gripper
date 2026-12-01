from unitelabs.sdk import phase

from shared.steps.plate_reader import extend_carrier, retract_carrier
from shared.utils.operator_input import OperatorConfirmation, ask_operator

from .run_state import PAUSE_TIMEOUT, RunState


@phase(name="03: Return plate to operator")
async def phase_return(state: RunState) -> None:
    state.operation = "extend carrier for unloading"
    state.carrier = "unknown"
    await extend_carrier(state.reader)
    state.carrier = "extended"
    state.operation = "operator removes washed plate"
    state.locate("UNKNOWN")
    prompt = (
        f"Take washed plate {state.barcode} from the extended {state.reader} carrier to the operator bench. "
        "Keep A1 back-left and the lid off. Clear your hands before confirming. The carrier will retract."
    )
    answer = await ask_operator(prompt, OperatorConfirmation, timeout=PAUSE_TIMEOUT, description=prompt)
    if not answer.confirmed:
        raise RuntimeError("Operator did not confirm they would remove the plate")
    state.operator_answers["reader_unload_confirmed"] = True
    state.locate("with the operator at the bench")
    state.operation = "retract empty carrier"
    state.carrier = "unknown"
    await retract_carrier(state.reader)
    state.carrier = "retracted"
