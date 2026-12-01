"""SDK commands for this device."""

from .._helpers import command


async def leave_eco_mode(device: str):
    return await command(device, "configuration_service", "leave_eco_mode")


async def shaker_state(device: str):
    return await command(device, "device_state_provider", "subscribe_shaker_state", first_value=True)


async def release_clamp(device: str):
    return await command(device, "clamp_controller", "release")


async def secure_clamp(device: str):
    return await command(device, "clamp_controller", "secure")


async def shake(device: str, **parameters):
    return await command(device, "shaker_controller", "start_for_time", **parameters)


async def stop_shake(device: str):
    return await command(device, "shaker_controller", "stop")


async def home_shaker(device: str):
    return await command(device, "shaker_controller", "home")
