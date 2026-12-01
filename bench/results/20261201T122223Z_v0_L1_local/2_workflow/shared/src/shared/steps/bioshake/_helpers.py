from shared.devices import check_device
from unitelabs.sdk import Client


async def shake_plate(device: str, speed: int, duration: int) -> None:
    service_id = check_device(device)
    async with Client() as client:
        shaker = await client.get_service(service_id)
        await shaker.configuration_service.leave_eco_mode()
        await shaker.clamp_controller.secure()
        try:
            await shaker.shaker_controller.start_for_time(speed=speed, acceleration=1, duration=duration)
        finally:
            await shaker.clamp_controller.release()
