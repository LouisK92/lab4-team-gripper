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


async def extend_carrier(service):
    return await service.carrier_controller.extend()


async def retract_carrier(service):
    return await service.carrier_controller.retract()


async def read_absorbance(service, parameters):
    return await service.measurement_controller.read_absorbance(**parameters)
