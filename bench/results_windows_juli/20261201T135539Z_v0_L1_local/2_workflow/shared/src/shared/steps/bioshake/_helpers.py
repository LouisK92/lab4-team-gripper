from unitelabs.sdk import Client

from shared.devices import check_device


async def mix_plate(device: str) -> None:
    service_id = check_device(device)
    client = Client()
    try:
        shaker = await client.get_service(service_id)
        await shaker.configuration_service.leave_eco_mode()
        await shaker.clamp_controller.secure()
        try:
            await shaker.shaker_controller.start_for_time(speed=500, acceleration=5, duration=60)
        finally:
            await shaker.clamp_controller.release()
    finally:
        await client.close()
