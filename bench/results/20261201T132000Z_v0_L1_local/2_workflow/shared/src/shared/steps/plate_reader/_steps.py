from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import extend, get_reader_service, measure_absorbance, retract


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    reader, client = await get_reader_service(device)
    try:
        await extend(reader)
    finally:
        await client.close()


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    reader, client = await get_reader_service(device)
    try:
        await retract(reader)
    finally:
        await client.close()


@step(name="Read plate absorbance", cache_policy=NONE)
async def read_absorbance(device: str, wavelength: int, wells: list[str]) -> dict:
    get_logger().info("Reading %d wells at %d nm", len(wells), wavelength)
    reader, client = await get_reader_service(device)
    try:
        return await measure_absorbance(reader, wavelength, wells)
    finally:
        await client.close()
