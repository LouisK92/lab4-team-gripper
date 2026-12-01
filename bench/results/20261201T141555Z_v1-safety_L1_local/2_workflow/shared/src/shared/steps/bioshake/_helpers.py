import asyncio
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


async def leave_eco_mode(device: str) -> None:
    async with connect(device) as service:
        await service.configuration_service.leave_eco_mode()


async def release_clamp(device: str) -> None:
    async with connect(device) as service:
        await service.clamp_controller.release()


async def secure_clamp(device: str) -> None:
    async with connect(device) as service:
        await service.clamp_controller.secure()


async def shake_plate(device: str, parameters: dict[str, int]) -> None:
    async with connect(device) as service:
        await service.shaker_controller.start_for_time(**parameters)


async def stop_shaker(device: str) -> None:
    async with connect(device) as service:
        await service.shaker_controller.stop()


async def home_shaker(device: str) -> None:
    async with connect(device) as service:
        await service.shaker_controller.home()


async def check_shaker_ready(device: str) -> None:
    async with connect(device) as service:
        async with asyncio.timeout(75):
            async with await service.shaker_controller.subscribe_is_idle() as stream:
                async for value in stream:
                    if value is True:
                        break
                    if isinstance(value, Exception):
                        raise value
                else:
                    raise RuntimeError("Shaker did not report whether it is idle")
            if not await service.shaker_controller.get_is_home_position_locked():
                raise RuntimeError("Shaker is outside its locked home position")
