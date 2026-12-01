from shared.devices import check_device
from unitelabs.sdk import Client, get_logger


async def connect(device):
    service_id = check_device(device)
    client = Client()
    try:
        service = await client.get_service(service_id)
        if service is None:
            raise RuntimeError(f"Device unavailable: {device}")
    except BaseException:
        try:
            await client.close()
        except Exception:
            get_logger().exception("Device client close failed")
        raise
    return service, client


async def close_client(client):
    await client.close()


async def leave_shaker_eco_mode(service):
    return await service.configuration_service.leave_eco_mode()


async def release_clamp(service):
    return await service.clamp_controller.release()


async def secure_clamp(service):
    return await service.clamp_controller.secure()


async def shake_plate(service, parameters):
    return await service.shaker_controller.start_for_time(**parameters)


async def stop_shaker(service):
    return await service.shaker_controller.stop()


async def home_shaker(service):
    return await service.shaker_controller.home()


async def read_shaker_idle(service) -> bool:
    stream = await service.shaker_controller.subscribe_is_idle()
    async with stream as subscription:
        async for event in subscription:
            if isinstance(event, bool):
                return event
    raise RuntimeError("The BioShake idle stream closed without a state reading")
