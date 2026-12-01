"""Tracked Tecan operations."""

from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers

WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


@step(name="Extend reader carrier", cache_policy=NONE)
async def extend_carrier(device: str) -> None:
    get_logger().info("Extending reader carrier")
    service, client = await _helpers.get_reader_service(device)
    try:
        await _helpers.extend_carrier(service)
    finally:
        await client.close()


@step(name="Retract reader carrier", cache_policy=NONE)
async def retract_carrier(device: str) -> None:
    get_logger().info("Retracting reader carrier")
    service, client = await _helpers.get_reader_service(device)
    try:
        await _helpers.retract_carrier(service)
    finally:
        await client.close()


@step(name="Read 96 wells at 492 nm", cache_policy=NONE)
async def read_plate(device: str, label: str) -> dict[str, float]:
    logger = get_logger()
    logger.info("Starting read %s at 492 nm", label)
    service, client = await _helpers.get_reader_service(device)
    try:
        result = await _helpers.read_plate(service, WELLS)
    finally:
        await client.close()
    readings = dict(zip(result["WellIds"], result["Absorbances"], strict=True))
    if len(result["WellIds"]) != len(WELLS) or readings.keys() != set(WELLS):
        raise ValueError(f"Read {label} did not return all 96 wells exactly once")
    logger.info("Read %s complete", label)
    return readings
