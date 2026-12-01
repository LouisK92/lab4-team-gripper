from .._helpers import get_device_service


async def get_service():
    return await get_device_service("BioShake 3000-T elm")


async def shake() -> None:
    service, _client = await get_service()
    await service.configuration_service.leave_eco_mode()
    await service.clamp_controller.secure()
    try:
        await service.shaker_controller.start_for_time(speed=800, acceleration=5, duration=120)
    finally:
        await service.clamp_controller.release()
