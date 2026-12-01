"""Connect to the instrument assigned to the team."""

from unitelabs.sdk import Client

from shared.devices import check_device


async def _get_service(device: str):
    service_id = check_device(device)
    client = Client()
    try:
        service = await client.get_service(service_id)
        if service is None:
            raise ValueError(f"Service {device!r} is unavailable")
    except BaseException:
        await client.close()
        raise
    return service, client


async def shake_plate(device: str, speed: int, duration: int) -> None:
    shaker, client = await _get_service(device)
    try:
        await shaker.clamp_controller.secure()
        try:
            await shaker.shaker_controller.start_for_time(speed=speed, acceleration=5, duration=duration)
        finally:
            await shaker.clamp_controller.release()
    finally:
        await client.close()
