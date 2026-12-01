"""Reader actions for operator-guided workflows."""

from datetime import UTC, datetime
from typing import Literal

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import move_carrier, read_absorbance


@step(name="Move reader carrier", cache_policy=NONE)
async def move_reader_carrier(device: str, action: Literal["extend", "retract"]) -> dict[str, str]:
    get_logger().info("Reader carrier command: %s", action)
    await move_carrier(device, action)
    return {"action": action, "at": datetime.now(UTC).isoformat().replace("+00:00", "Z")}


@step(name="Read plate absorbance", cache_policy=NONE)
async def read_plate_absorbance(device: str, wavelength: int, wells: list[str]) -> dict[str, float]:
    get_logger().info("Reading %d wells at %d nm", len(wells), wavelength)
    result = await read_absorbance(device, wavelength, wells)
    return dict(zip(result["WellIds"], result["Absorbances"], strict=True))
