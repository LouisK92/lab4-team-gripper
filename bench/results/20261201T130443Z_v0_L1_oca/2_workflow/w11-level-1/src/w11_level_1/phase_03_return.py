from unitelabs.sdk import phase

from shared.steps.plate_reader import extend_carrier, retract_carrier
from shared.utils.operator_input import operator_confirm


@phase(name="03: Return Plate")
async def phase_return_plate() -> None:
    await extend_carrier()
    await operator_confirm("Remove the washed plate from the extended reader carrier and keep it with you.")
    await retract_carrier()
