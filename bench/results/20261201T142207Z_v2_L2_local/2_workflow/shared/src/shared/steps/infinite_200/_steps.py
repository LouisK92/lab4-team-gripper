"""Tracked device steps."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Extend carrier", cache_policy=NONE)
async def extend_carrier(device: str):
    get_logger().info("Extend carrier on %s", device)
    return await _helpers.extend_carrier(device)


@step(name="Retract carrier", cache_policy=NONE)
async def retract_carrier(device: str):
    get_logger().info("Retract carrier on %s", device)
    return await _helpers.retract_carrier(device)


@step(name="Read absorbance", cache_policy=NONE)
async def read_absorbance(device: str, **parameters):
    get_logger().info("Read absorbance on %s", device)
    return await _helpers.read_absorbance(device, **parameters)
