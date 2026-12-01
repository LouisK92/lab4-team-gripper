from unitelabs.sdk import Client, get_logger

from shared.devices import check_device


async def connect(device: str):
    service_id = check_device(device)
    client = Client()
    try:
        service = await client.get_service(service_id)
        if service is None:
            raise RuntimeError(f"Device service unavailable: {device}")
    except Exception as error:
        get_logger().error("Connect to %s failed: %s: %s", device, type(error).__name__, error)
        await close_connection(client)
        raise
    return service, client


async def leave_eco_mode(service):
    return await service.configuration_service.leave_eco_mode()


async def release_clamp(service):
    return await service.clamp_controller.release()


async def secure_clamp(service):
    return await service.clamp_controller.secure()


async def shake_plate(service, *, speed: int, acceleration: int, duration: int):
    return await service.shaker_controller.start_for_time(speed=speed, acceleration=acceleration, duration=duration)


async def stop_shaker(service):
    return await service.shaker_controller.stop()


async def home_shaker(service):
    return await service.shaker_controller.home()



async def close_connection(client) -> None:
    try:
        await client.close()
    except Exception:
        get_logger().exception("Could not close device client")
