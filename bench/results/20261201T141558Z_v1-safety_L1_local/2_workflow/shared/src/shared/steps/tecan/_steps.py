"""Device steps."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import call_device


@step(name="Extend carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    """Extend carrier on the assigned device."""
    get_logger().info("Extend carrier on %s", device)
    await call_device(device, "carrier_controller", "extend")


@step(name="Retract carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    """Retract carrier on the assigned device."""
    get_logger().info("Retract carrier on %s", device)
    await call_device(device, "carrier_controller", "retract")


@step(name="Read plate", cache_policy=NONE)
async def read_plate(
    device: str,
    *,
    wavelength: int,
    reference_wavelength: int,
    bandwidth: int,
    flashes: int,
    settle_time: int,
    plate_layout: str,
    wells: list[str],
) -> dict:
    """Read the specified wells on the assigned reader."""
    get_logger().info("Read %d wells on %s at %d nm", len(wells), device, wavelength)
    return await call_device(
        device,
        "measurement_controller",
        "read_absorbance",
        wavelength=wavelength,
        reference_wavelength=reference_wavelength,
        bandwidth=bandwidth,
        flashes=flashes,
        settle_time=settle_time,
        plate_layout=plate_layout,
        wells=wells,
    )
