"""SDK commands for the reader."""

from unitelabs.sdk import Client

from shared.devices import check_device


async def extend_carrier(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.carrier_controller.extend()


async def retract_carrier(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.carrier_controller.retract()


async def read_absorbance(device: str, **settings):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.measurement_controller.read_absorbance(**settings)
