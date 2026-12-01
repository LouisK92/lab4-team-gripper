import asyncio

from unitelabs.sdk import Client, get_logger
from unitelabs.sdk.core.error import TransportError

from shared.devices import DEVICE_SETS, check_device, current_device_set


async def get_device_service(model: str):
    suffix = DEVICE_SETS[current_device_set()]
    device = f"{model} - {suffix}"
    service_id = check_device(device)
    for attempt in range(1, 4):
        client = Client()
        try:
            return await client.get_service(service_id), client
        except TransportError:
            await client.close()
            if attempt == 3:
                raise
            get_logger().warning("Service lookup for %s failed. Retrying connection.", device)
            await asyncio.sleep(attempt)
