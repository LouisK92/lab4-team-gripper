from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from ._helpers import get_centrifuge


@step(name="Position centrifuge rotor", cache_policy=NONE)
async def position_rotor(position: int) -> None:
    centrifuge = await get_centrifuge()
    await centrifuge.rotor_movement_controller.move_to(position=position, fast=True)


@step(name="Open centrifuge door", cache_policy=NONE)
async def open_door() -> None:
    centrifuge = await get_centrifuge()
    await centrifuge.door_controller.open()


@step(name="Close centrifuge door", cache_policy=NONE)
async def close_door() -> None:
    centrifuge = await get_centrifuge()
    await centrifuge.door_controller.close()


@step(name="Configure centrifuge spin", cache_policy=NONE)
async def configure_spin(
    rcf: int, runtime_s: int, ramp: int, brake: int, time_at_speed: bool, brake_cutoff_speed: int
) -> None:
    centrifuge = await get_centrifuge()
    config = await centrifuge.centrifuge_controller.get_config()
    get_logger().info("Setting centrifuge to %s × g for %s seconds", rcf, runtime_s)
    await centrifuge.centrifuge_controller.update(
        rcf_mode=True,
        target_rcf=rcf,
        target_speed=2930,
        radius=config["Radius"],
        runtime=runtime_s,
        ramp=ramp,
        brake=brake,
        time_at_speed=time_at_speed,
        brake_cutoff_speed=brake_cutoff_speed,
    )


@step(name="Spin until standstill", cache_policy=NONE)
async def spin_to_standstill() -> None:
    centrifuge = await get_centrifuge()
    await centrifuge.centrifuge_controller.start()
    get_logger().info("Rotor is at standstill")


@step(name="Stop centrifuge", cache_policy=NONE)
async def stop_spin() -> None:
    centrifuge = await get_centrifuge()
    await centrifuge.centrifuge_controller.stop()


@step(name="Acknowledge centrifuge maintenance counter", cache_policy=NONE)
async def acknowledge_max_cycles() -> None:
    centrifuge = await get_centrifuge()
    await centrifuge.error_controller.acknowledge_max_cycles()
