"""SDK commands for the instrument."""

import asyncio

from unitelabs.sdk import Client

from shared.devices import check_device


async def leave_eco_mode(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.configuration_service.leave_eco_mode()


async def secure_clamp(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.clamp_controller.secure()


async def release_clamp(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.clamp_controller.release()


async def shake_plate(device: str, *, speed: int, acceleration: int, duration: int):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.shaker_controller.start_for_time(
                speed=speed,
                acceleration=acceleration,
                duration=duration,
            )


async def stop_shaker(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.shaker_controller.stop()


async def home_shaker(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.shaker_controller.home()


async def read_shaker_state(device: str) -> str:
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        async with asyncio.timeout(15):
            stream = await service.device_state_provider.subscribe_shaker_state(interval=None)
            async with stream as subscription:
                async for state in subscription:
                    if isinstance(state, Exception):
                        raise state
                    if isinstance(state, str):
                        return state
    raise RuntimeError("Shaker state stream ended before reporting a value")
