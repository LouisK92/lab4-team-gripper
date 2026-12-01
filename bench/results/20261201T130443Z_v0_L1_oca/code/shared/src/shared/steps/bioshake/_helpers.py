from unitelabs.sdk import Client

from shared.devices import check_device, current_device_set


async def get_bioshake_service():
    number = current_device_set().split("-")[1]
    service_id = check_device(f"BioShake 3000-T elm - Sim {number}")
    client = Client()
    return await client.get_service(service_id), client


async def shake_plate(speed: int, duration: int) -> None:
    shaker, _client = await get_bioshake_service()
    await shaker.configuration_service.leave_eco_mode()
    await shaker.clamp_controller.secure()
    try:
        await shaker.shaker_controller.start_for_time(speed=speed, acceleration=5, duration=duration)
    finally:
        await shaker.clamp_controller.release()
