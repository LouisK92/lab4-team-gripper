from unitelabs.sdk.core.error import ClientError, ExecutionError

from .._helpers import get_device_service


async def get_service():
    return await get_device_service("SBS 300 Robotic")


async def position_and_open(position: int) -> None:
    service, _client = await get_service()
    await service.rotor_movement_controller.move_to(position=position, fast=True)
    await service.door_controller.open()


async def close() -> None:
    service, _client = await get_service()
    await service.door_controller.close()


async def configure() -> dict:
    service, _client = await get_service()
    controller = service.centrifuge_controller
    config = await controller.get_config()
    settings = {"ramp": 9, "brake": 9, "time_at_speed": True, "brake_cutoff_speed": 50}
    await controller.update(
        rcf_mode=True, target_rcf=1000, target_speed=2930,
        radius=config["Radius"], runtime=120, **settings,
    )
    return {"rcf": 1000, "runtime_s": 120, **settings}


async def spin() -> bool:
    service, _client = await get_service()
    controller = service.centrifuge_controller
    try:
        await controller.start()
    except ClientError as error:
        if isinstance(error, ExecutionError) and error.identifier == "MaxCyclesPassedError":
            return False
        await controller.stop()
        raise
    return True


async def acknowledge() -> None:
    service, _client = await get_service()
    await service.error_controller.acknowledge_max_cycles()
