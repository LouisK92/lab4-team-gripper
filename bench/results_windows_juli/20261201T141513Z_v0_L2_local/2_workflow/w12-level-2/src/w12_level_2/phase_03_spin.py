from unitelabs.sdk import get_logger, phase

from shared.steps.hettich import (
    acknowledge_max_cycles,
    close_door,
    configure_spin,
    open_position,
    spin_plate,
)
from shared.utils.operator_input import operator_confirm


@phase(name="03: Spin")
async def phase_spin() -> dict:
    settings = await configure_spin()
    for position, plate in [(1, "sample plate"), (2, "counterweight plate")]:
        await open_position(position)
        try:
            await operator_confirm(f"Load the {plate} from the balance into rotor position {position}.")
        finally:
            await close_door()

    acknowledged = not await spin_plate()
    if acknowledged:
        get_logger().warning("Rotor maintenance counter reached its limit. Acknowledging and retrying once.")
        await acknowledge_max_cycles()
        if not await spin_plate():
            raise RuntimeError("Rotor maintenance counter still blocks the spin after acknowledgement.")

    for position, prompt in [
        (1, "Remove the sample plate from rotor position 1 and take it to the reader."),
        (2, "Remove the counterweight plate from rotor position 2 and return it to the operator."),
    ]:
        await open_position(position)
        try:
            await operator_confirm(prompt)
        finally:
            await close_door()

    return {**settings, "max_cycles_acknowledged": acknowledged}
