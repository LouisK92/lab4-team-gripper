from unitelabs.sdk import get_logger, phase
from unitelabs.sdk.core.error import ExecutionError

from shared.steps.hettich import (
    acknowledge_max_cycles,
    close_door,
    configure_spin,
    open_door,
    position_rotor,
    spin_to_standstill,
    stop_spin,
)
from shared.utils.operator_input import operator_confirm

SPIN = {
    "rcf": 1000,
    "runtime_s": 120,
    "ramp": 9,
    "brake": 9,
    "time_at_speed": True,
    "brake_cutoff_speed": 50,
}


@phase(name="03: Spin down and unload rotor")
async def phase_spin(barcode: str) -> dict:
    await configure_spin(**SPIN)
    for position, plate in ((1, f"sample plate {barcode}"), (2, "the counterweight")):
        await position_rotor(position)
        await open_door()
        try:
            await operator_confirm(
                f"Seat {plate} flat in centrifuge rotor position {position} and clear the door before confirming."
            )
        finally:
            await close_door()

    acknowledged = False
    try:
        try:
            await spin_to_standstill()
        except ExecutionError as error:
            if error.identifier.rsplit("/", 1)[-1] != "MaxCyclesPassedError":
                raise
            get_logger().warning("Centrifuge refused to start because the maintenance cycle limit was reached")
            await acknowledge_max_cycles()
            acknowledged = True
            await spin_to_standstill()
    except Exception:
        await stop_spin()
        raise

    for position, plate, destination in (
        (1, f"sample plate {barcode}", "the bench next to the reader"),
        (2, "the counterweight", "the operator bench"),
    ):
        await position_rotor(position)
        await open_door()
        try:
            await operator_confirm(f"Remove {plate} from rotor position {position} and put it on {destination}.")
        finally:
            await close_door()
    return {**SPIN, "max_cycles_acknowledged": acknowledged}
