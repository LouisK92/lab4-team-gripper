from unitelabs.sdk import Client

from shared.devices import DEVICE_SETS, check_device, current_device_set


async def get_centrifuge():
    device = f"SBS 300 Robotic - {DEVICE_SETS[current_device_set()]}"
    return await Client().get_service(check_device(device))
