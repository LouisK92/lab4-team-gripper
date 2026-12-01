from unitelabs.sdk import Client

from shared.devices import DEVICE_SETS, check_device, current_device_set


async def get_service():
    suffix = DEVICE_SETS[current_device_set()]
    device = f"Microplate Centrifuge - {suffix}"
    service_id = check_device(device)
    client = Client()
    service = await client.get_service(service_id)
    return service, client
