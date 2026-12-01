from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import move_carrier, read_absorbance


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    get_logger().info(f"Extending carrier on {device}")
    await move_carrier(device, extended=True)


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    get_logger().info(f"Retracting carrier on {device}")
    await move_carrier(device, extended=False)


@step(name="Read plate absorbance", cache_policy=NONE)
async def read_plate(device: str, wells: list[str], wavelength: int) -> dict:
    get_logger().info(f"Reading {len(wells)} wells on {device} at {wavelength} nm")
    return await read_absorbance(device, wells, wavelength)
