from unitelabs.sdk import Client

from shared.devices import check_device


async def get_service(device: str):
    service_id = check_device(device)
    client = Client()
    return await client.get_service(service_id), client


async def shake_plate(device: str, speed: int, duration: int) -> None:
    shaker, _ = await get_service(device)
    await shaker.configuration_service.leave_eco_mode()
    await shaker.clamp_controller.secure()
    try:
        await shaker.shaker_controller.start_for_time(speed=speed, acceleration=5, duration=duration)
    finally:
        await shaker.clamp_controller.release()
