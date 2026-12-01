"""Tracked device steps."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Rotor config", cache_policy=NONE)
async def rotor_config(device: str):
    get_logger().info("Rotor config on %s", device)
    return await _helpers.rotor_config(device)


@step(name="Index rotor", cache_policy=NONE)
async def index_rotor(device: str, **parameters):
    get_logger().info("Index rotor on %s", device)
    return await _helpers.index_rotor(device, **parameters)


@step(name="Open door", cache_policy=NONE)
async def open_door(device: str):
    get_logger().info("Open door on %s", device)
    return await _helpers.open_door(device)


@step(name="Close door", cache_policy=NONE)
async def close_door(device: str):
    get_logger().info("Close door on %s", device)
    return await _helpers.close_door(device)


@step(name="Configure spin", cache_policy=NONE)
async def configure_spin(device: str, **parameters):
    get_logger().info("Configure spin on %s", device)
    return await _helpers.configure_spin(device, **parameters)


@step(name="Start spin", cache_policy=NONE)
async def start_spin(device: str):
    get_logger().info("Start spin on %s", device)
    return await _helpers.start_spin(device)


@step(name="Stop spin", cache_policy=NONE)
async def stop_spin(device: str):
    get_logger().info("Stop spin on %s", device)
    return await _helpers.stop_spin(device)


@step(name="Acknowledge max cycles", cache_policy=NONE)
async def acknowledge_max_cycles(device: str):
    get_logger().info("Acknowledge max cycles on %s", device)
    return await _helpers.acknowledge_max_cycles(device)
