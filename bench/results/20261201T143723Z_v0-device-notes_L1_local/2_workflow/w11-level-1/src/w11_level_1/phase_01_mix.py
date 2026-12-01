"""Load the washed plate and mix it on the BioShake."""

from unitelabs.sdk import get_logger, phase
from unitelabs.sdk.core.error.client_error import ExecutionError

from shared.devices import DEVICE_SETS, current_device_set
from shared.steps.bioshake import mix_plate, release_clamp, secure_clamp, stop_shaker
from shared.utils.operator_input import operator_confirm


@phase(name="01: Mix Plate")
async def phase_mix() -> None:
    suffix = DEVICE_SETS[current_device_set()]
    device = f"BioShake 3000-T elm - {suffix}"
    await operator_confirm(
        f"Place the coated, washed 96-well plate on the {device}. "
        "Seat it flat and confirm your hands are clear of the shaker."
    )
    try:
        await secure_clamp(device)
        try:
            try:
                await mix_plate(device, speed=500, acceleration=5, duration=60)
            except ExecutionError as error:
                identifier = error.identifier or (error.data or {}).get("errorIdentifier", "")
                if identifier.rsplit("/", 1)[-1] != "LabwareNotSecured":
                    raise
                get_logger().warning("The shaker rejected the start with the clamp unlocked. Re-securing it once.")
                await secure_clamp(device)
                await mix_plate(device, speed=500, acceleration=5, duration=60)
        except BaseException:
            get_logger().error("Mix failed. The plate is on the BioShake.")
            await stop_shaker(device)
            raise
    finally:
        await release_clamp(device)
