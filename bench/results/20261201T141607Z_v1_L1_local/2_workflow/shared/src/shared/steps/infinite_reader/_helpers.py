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


async def extend_carrier(service):
    return await service.carrier_controller.extend()


async def retract_carrier(service):
    return await service.carrier_controller.retract()


async def read_absorbance(service, **parameters):
    return await service.measurement_controller.read_absorbance(**parameters)



async def close_connection(client) -> None:
    try:
        await client.close()
    except Exception:
        get_logger().exception("Could not close device client")
