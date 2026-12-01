"""SDK commands for this device."""

from .._helpers import command


async def rotor_config(device: str):
    return await command(device, "centrifuge_controller", "get_config")


async def index_rotor(device: str, **parameters):
    return await command(device, "rotor_movement_controller", "move_to", **parameters)


async def open_door(device: str):
    return await command(device, "door_controller", "open")


async def close_door(device: str):
    return await command(device, "door_controller", "close")


async def configure_spin(device: str, **parameters):
    return await command(device, "centrifuge_controller", "update", **parameters)


async def start_spin(device: str):
    return await command(device, "centrifuge_controller", "start")


async def stop_spin(device: str):
    return await command(device, "centrifuge_controller", "stop")


async def acknowledge_max_cycles(device: str):
    return await command(device, "error_controller", "acknowledge_max_cycles")
