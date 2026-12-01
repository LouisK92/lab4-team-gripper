from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import extend, get_service, measure, retract


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    get_logger().info("Extending the carrier of %s", device)
    service, _client = await get_service(device)
    await extend(service)


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    get_logger().info("Retracting the carrier of %s", device)
    service, _client = await get_service(device)
    await retract(service)


@step(name="Read plate absorbance", cache_policy=NONE)
async def read_absorbance(device: str, wavelength_nm: int, wells: list[str]) -> dict:
    get_logger().info("Reading %d wells at %d nm on %s", len(wells), wavelength_nm, device)
    service, _client = await get_service(device)
    return await measure(service, wavelength_nm, wells)
