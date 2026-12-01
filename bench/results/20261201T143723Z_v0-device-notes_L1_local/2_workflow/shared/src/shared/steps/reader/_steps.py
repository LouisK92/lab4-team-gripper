"""Tecan carrier and absorbance steps."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import measure_absorbance, move_carrier


@step(name="Extend Reader Carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    await move_carrier(device, extend=True)
    get_logger().info("Reader carrier extended")


@step(name="Retract Reader Carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    await move_carrier(device, extend=False)
    get_logger().info("Reader carrier retracted")


@step(name="Read Plate Absorbance", cache_policy=NONE)
async def read_absorbance(device: str, wavelength: int, wells: list[str]) -> dict:
    get_logger().info("Reading %d wells at %d nm", len(wells), wavelength)
    return await measure_absorbance(device, wavelength, wells)
