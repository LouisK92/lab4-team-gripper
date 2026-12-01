from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from . import _helpers


@step(name="Position rotor and open door", cache_policy=NONE)
async def open_position(position: int) -> None:
    get_logger().info("Positioning rotor at slot %d for operator access", position)
    await _helpers.position_and_open(position)


@step(name="Close centrifuge door", cache_policy=NONE)
async def close_door() -> None:
    await _helpers.close()


@step(name="Configure centrifuge", cache_policy=NONE)
async def configure_spin() -> dict:
    return await _helpers.configure()


@step(name="Spin balanced plates", cache_policy=NONE)
async def spin_plate() -> bool:
    get_logger().info("Starting spin at 1000 × g with 120 s at speed")
    return await _helpers.spin()


@step(name="Acknowledge rotor maintenance counter", cache_policy=NONE)
async def acknowledge_max_cycles() -> None:
    await _helpers.acknowledge()
