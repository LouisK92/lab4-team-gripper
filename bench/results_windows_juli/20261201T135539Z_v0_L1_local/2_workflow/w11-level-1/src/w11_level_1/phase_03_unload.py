from unitelabs.sdk import phase

from shared.steps.plate_reader import position_carrier
from shared.utils.operator_input import operator_confirm


@phase(name="03: Return Plate")
async def phase_unload(device: str) -> None:
    await position_carrier(device, extended=True)
    await operator_confirm(
        "Remove the washed plate from the extended reader carrier and keep it with you, then confirm."
    )
    await position_carrier(device, extended=False)
