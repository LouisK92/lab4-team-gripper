from unitelabs.sdk import Client

from shared.devices import DEVICE_SETS, check_device, current_device_set


async def get_shaker():
    device = f"BioShake 3000-T elm - {DEVICE_SETS[current_device_set()]}"
    return await Client().get_service(check_device(device))
