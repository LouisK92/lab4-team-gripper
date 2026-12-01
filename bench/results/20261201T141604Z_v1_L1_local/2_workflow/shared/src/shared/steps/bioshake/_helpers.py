"""SDK commands for the bioshake."""

from unitelabs.sdk import Client

from shared.devices import check_device


async def release_clamp(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.clamp_controller.release()


async def secure_clamp(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.clamp_controller.secure()


async def shake_for_time(device: str, *, speed: int, acceleration: int, duration: int):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.shaker_controller.start_for_time(speed=speed, acceleration=acceleration, duration=duration)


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


async def leave_eco_mode(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        await service.configuration_service.leave_eco_mode()
