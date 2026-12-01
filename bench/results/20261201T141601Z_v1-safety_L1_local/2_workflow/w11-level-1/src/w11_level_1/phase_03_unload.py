"""Return the plate to the operator and retract the empty carrier."""

from prefect.input import RunInput
from shared.steps.tecan import extend_carrier, retract_carrier
from shared.utils.operator_input import ask_operator
from unitelabs.sdk import get_logger, phase

from .state import WashCheck


class PlateRemoved(RunInput):
    plate_removed: bool


@phase(name="03: Return plate")
async def phase_unload(run: WashCheck) -> None:
    run.action = "extend carrier for unloading"
    run.carrier = "UNKNOWN"
    await extend_carrier(run.reader)
    run.carrier = "extended"
    run.action = "confirm plate return"
    run.track_plate("UNKNOWN")
    prompt = (
        f"Remove plate {run.barcode} from {run.reader_name}'s extended carrier and take it "
        "into your custody, keeping A1 back-left and the lid off. Clear your hands before "
        "confirming. The empty carrier will retract."
    )
    answer = await ask_operator(prompt, PlateRemoved, timeout=90, description=prompt)
    if not answer.plate_removed:
        raise ValueError("Plate removal was not confirmed")
    run.operator_answers["plate_removed"] = answer.plate_removed
    run.track_plate("operator")
    run.action = "retract empty carrier"
    run.carrier = "UNKNOWN"
    await retract_carrier(run.reader)
    run.carrier = "retracted"
    get_logger().info("Final plate history: %s", run.history)
