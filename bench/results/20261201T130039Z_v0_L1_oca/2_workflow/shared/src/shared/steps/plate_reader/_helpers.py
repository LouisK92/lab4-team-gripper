from unitelabs.sdk import Client

from shared.devices import check_device


async def get_reader(device: str):
    service_id = check_device(device)
    client = Client()
    return await client.get_service(service_id), client
