from datetime import UTC, datetime

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import move_carrier, read_absorbance

WAVELENGTH_NM = 492


async def _move_and_record(device: str, action: str) -> dict[str, str]:
    get_logger().info("Reader carrier command: %s", action)
    await move_carrier(device, action)
    return {"action": action, "at": datetime.now(UTC).isoformat().replace("+00:00", "Z")}


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> dict[str, str]:
    return await _move_and_record(device, "extend")


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> dict[str, str]:
    return await _move_and_record(device, "retract")


@step(name="Read plate absorbance", cache_policy=NONE)
async def read_plate(device: str, wells: list[str]) -> dict[str, float]:
    get_logger().info("Reading %d wells at %d nm", len(wells), WAVELENGTH_NM)
    result = await read_absorbance(device, WAVELENGTH_NM, wells)
    readings = dict(zip(result["WellIds"], result["Absorbances"], strict=True))
    if len(result["WellIds"]) != len(wells) or readings.keys() != set(wells):
        raise ValueError("Reader returned a different set of wells than requested.")
    return {well: readings[well] for well in wells}
