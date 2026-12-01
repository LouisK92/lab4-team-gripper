"""Tracked commands for the reader."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Extend carrier", cache_policy=NONE)
async def extend_carrier(device: str):
    logger = get_logger()
    logger.info("extend_carrier started on %s", device)
    result = await _helpers.extend_carrier(device)
    logger.info("extend_carrier completed on %s", device)
    return result


@step(name="Retract carrier", cache_policy=NONE)
async def retract_carrier(device: str):
    logger = get_logger()
    logger.info("retract_carrier started on %s", device)
    result = await _helpers.retract_carrier(device)
    logger.info("retract_carrier completed on %s", device)
    return result


@step(name="Read absorbance", cache_policy=NONE)
async def read_absorbance(device: str, **settings):
    logger = get_logger()
    logger.info("read_absorbance started on %s", device)
    result = await _helpers.read_absorbance(device, **settings)
    logger.info("read_absorbance completed on %s", device)
    return result
