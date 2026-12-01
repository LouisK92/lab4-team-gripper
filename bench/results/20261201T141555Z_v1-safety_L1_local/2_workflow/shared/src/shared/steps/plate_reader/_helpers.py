from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from unitelabs.sdk import Client, get_logger

from shared.devices import check_device


@asynccontextmanager
async def connect(device: str) -> AsyncIterator:
    service_id = check_device(device)
    client = Client()
    try:
        yield await client.get_service(service_id)
    except BaseException:
        try:
            await client.close()
        except Exception:
            get_logger().exception("Failed to close the SDK client for %s", device)
        raise
    else:
        await client.close()


async def extend_carrier(device: str) -> None:
    async with connect(device) as service:
        await service.carrier_controller.extend()


async def retract_carrier(device: str) -> None:
    async with connect(device) as service:
        await service.carrier_controller.retract()


async def read_absorbance(device: str, parameters: dict[str, int | str | list[str]]) -> dict:
    async with connect(device) as service:
        return await service.measurement_controller.read_absorbance(**parameters)
