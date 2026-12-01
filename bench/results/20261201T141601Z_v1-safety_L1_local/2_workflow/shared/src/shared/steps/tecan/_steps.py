from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Connect to tecan", cache_policy=NONE, timeout=45)
async def connect_tecan(device):
    return await _helpers.connect(device)


@step(name="Extend carrier", cache_policy=NONE, timeout=20)
async def extend_carrier(service):
    logger = get_logger()
    logger.info("Extend carrier started")
    result = await _helpers.extend_carrier(service)
    logger.info("Extend carrier completed")
    return result


@step(name="Retract carrier", cache_policy=NONE, timeout=20)
async def retract_carrier(service):
    logger = get_logger()
    logger.info("Retract carrier started")
    result = await _helpers.retract_carrier(service)
    logger.info("Retract carrier completed")
    return result


@step(name="Read absorbance", cache_policy=NONE, timeout=120)
async def read_absorbance(service, parameters):
    logger = get_logger()
    logger.info("Read absorbance started")
    result = await _helpers.read_absorbance(service, parameters)
    logger.info("Read absorbance completed")
    return result


@step(name="Close tecan client", cache_policy=NONE, timeout=20)
async def close_tecan(client):
    await _helpers.close_client(client)
