"""BioShake service connection and commands."""

from shared.devices import check_device
from unitelabs.sdk import Client


async def get_bioshake_service(device: str):
    service_id = check_device(device)
    client = Client()
    try:
        return await client.get_service(service_id), client
    except BaseException:
        await client.close()
        raise


async def shake_plate(service, speed: int, duration: int) -> None:
    await service.configuration_service.leave_eco_mode()
    await service.clamp_controller.secure()
    try:
        await service.shaker_controller.start_for_time(speed=speed, acceleration=5, duration=duration)
    finally:
        await service.clamp_controller.release()
