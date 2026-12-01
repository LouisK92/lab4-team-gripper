"""Run device commands using a checked service and a scoped client."""

from unitelabs.sdk import Client

from shared.devices import check_device


async def call_device(device, feature, command, **parameters):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await getattr(getattr(service, feature), command)(**parameters)
