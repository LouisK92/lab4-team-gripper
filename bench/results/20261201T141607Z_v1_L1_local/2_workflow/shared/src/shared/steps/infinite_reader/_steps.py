from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Connect to infinite reader", cache_policy=NONE)
async def connect_infinite_reader(device: str):
    get_logger().info("Connect to %s", device)
    return await _helpers.connect(device)


@step(name="Extend carrier", cache_policy=NONE)
async def extend_carrier(service):
    get_logger().info("Extend carrier")
    return await _helpers.extend_carrier(service)


@step(name="Retract carrier", cache_policy=NONE)
async def retract_carrier(service):
    get_logger().info("Retract carrier")
    return await _helpers.retract_carrier(service)


@step(name="Read absorbance", cache_policy=NONE)
async def read_absorbance(service, **parameters):
    get_logger().info("Read absorbance")
    return await _helpers.read_absorbance(service, **parameters)



@step(name="Close infinite reader connection", cache_policy=NONE)
async def close_infinite_reader(client) -> None:
    await _helpers.close_connection(client)
