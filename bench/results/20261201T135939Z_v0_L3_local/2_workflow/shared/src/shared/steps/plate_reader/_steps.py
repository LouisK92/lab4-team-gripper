from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_service, measure_absorbance, move_carrier


@step(name="Position reader carrier", cache_policy=NONE)
async def position_carrier(device: str, *, extend: bool) -> None:
    get_logger().info("%s reader carrier", "Extending" if extend else "Retracting")
    service, client = await get_service(device)
    try:
        await move_carrier(service, extend=extend)
    finally:
        await client.close()


@step(name="Read plate at 492 nm", cache_policy=NONE)
async def read_plate(device: str, wells: list[str]) -> dict[str, float]:
    get_logger().info("Measuring absorbance at 492 nm in %d wells", len(wells))
    service, client = await get_service(device)
    try:
        return await measure_absorbance(service, wells)
    finally:
        await client.close()
