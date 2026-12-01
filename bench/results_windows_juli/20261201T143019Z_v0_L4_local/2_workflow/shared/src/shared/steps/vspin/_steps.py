from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from shared.utils.plate_history import plate_move

from ._helpers import get_service


@step(name="Initialize VSpin and Access2", cache_policy=NONE)
async def initialize_vspin() -> None:
    centrifuge, _ = await get_service()
    await centrifuge.device_service.initialize(skip_autoloader=False)


@step(name="Load VSpin bucket", cache_policy=NONE)
async def load_bucket(plate: str, bucket: int) -> dict[str, str]:
    centrifuge, _ = await get_service()
    await centrifuge.autoloader_controller.load(bucket_number=bucket)
    return plate_move(plate, "VSPIN_LOADER", f"VSPIN_BUCKET_{bucket}")


@step(name="Centrifuge balanced plates", cache_policy=NONE)
async def spin_plates(speed: int, duration: int) -> None:
    centrifuge, _ = await get_service()
    get_logger().info("Centrifuging at %s rpm for %s seconds", speed, duration)
    await centrifuge.centrifuge_controller.home()
    await centrifuge.centrifuge_controller.start(speed=speed, duration=duration, acceleration=1.0, deceleration=1.0)


@step(name="Unload VSpin bucket", cache_policy=NONE)
async def unload_bucket(plate: str, bucket: int) -> dict[str, str]:
    centrifuge, _ = await get_service()
    await centrifuge.autoloader_controller.unload(bucket_number=bucket)
    return plate_move(plate, f"VSPIN_BUCKET_{bucket}", "VSPIN_LOADER")
