from unitelabs.sdk import Client

from shared.devices import check_device


async def get_service(device: str):
    service_id = check_device(device)
    client = Client()
    service = await client.get_service(service_id)
    if service is None:
        raise ValueError(f"Service {device!r} was not found.")
    return service, client


async def shake_plate(service, speed: int, duration: int) -> None:
    await service.configuration_service.leave_eco_mode()
    await service.clamp_controller.secure()
    try:
        await service.shaker_controller.start_for_time(speed=speed, acceleration=5, duration=duration)
    finally:
        await service.clamp_controller.release()
