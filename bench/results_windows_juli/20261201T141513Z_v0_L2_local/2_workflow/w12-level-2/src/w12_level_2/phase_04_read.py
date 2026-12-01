from unitelabs.sdk import phase

from shared.steps.tecan import extend_carrier, read_plate, retract_carrier
from shared.utils.operator_input import operator_confirm


@phase(name="04: Read")
async def phase_read() -> dict[str, float]:
    await extend_carrier()
    try:
        await operator_confirm("Place the sample plate on the reader carrier with A1 at the marked corner.")
    finally:
        await retract_carrier()

    try:
        return await read_plate()
    finally:
        await extend_carrier()
        try:
            await operator_confirm("Remove the sample plate from the reader and return it to the operator.")
        finally:
            await retract_carrier()
