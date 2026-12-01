from unitelabs.sdk import Client

from shared.devices import check_device


async def get_bioshake_service(device: str):
    service_id = check_device(device)
    client = Client()
    try:
        service = await client.get_service(service_id)
        if service is None:
            raise ValueError(f"No service found for {device!r}")
    except BaseException:
        await client.close()
        raise
    return service, client


async def mix_plate(device: str, speed: int, acceleration: int, duration: int) -> None:
    shaker, client = await get_bioshake_service(device)
    try:
        try:
            await shaker.clamp_controller.secure()
            await shaker.shaker_controller.start_for_time(
                speed=speed, acceleration=acceleration, duration=duration
            )
        finally:
            # The simulator stops a timed shake on failure or cancellation.
            await shaker.clamp_controller.release()
    finally:
        await client.close()
