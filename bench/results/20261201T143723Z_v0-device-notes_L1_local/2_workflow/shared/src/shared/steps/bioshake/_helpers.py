"""Raw BioShake commands."""

from unitelabs.sdk import Client

from shared.devices import check_device


async def run_command(device: str, feature: str, command: str, **parameters):
    service_id = check_device(device)
    client = Client()
    try:
        service = await client.get_service(service_id)
        return await getattr(getattr(service, feature), command)(**parameters)
    finally:
        await client.close()
