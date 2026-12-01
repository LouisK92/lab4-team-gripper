from prefect.cache_policies import NONE
from unitelabs.sdk import get_logger, step

from shared.utils.plate_history import plate_move

from ._helpers import get_service, move_arm, read_station_points


@step(name="Prepare robot arm", cache_policy=NONE)
async def prepare_arm() -> dict:
    arm, client, service_id = await get_service()
    points = await read_station_points(client, service_id)
    await arm.movement_controller.home()
    return points


@step(name="Transfer plate with robot arm", cache_policy=NONE)
async def transfer_plate(points: dict, plate: str, source: str, destination: str) -> dict[str, str]:
    get_logger().info("Moving %s from %s to %s", plate, source, destination)
    arm, _, _ = await get_service()
    await arm.gripper_controller.release(width=133.0, speed=50.0)
    route = ("SAFE", "TRANSITION", "APPROACH", "NEST")
    for kind in route:
        await move_arm(arm, points[source][kind])
    await arm.gripper_controller.grab(width=124.0, speed=50.0, force=10.0)
    retreat = tuple(reversed(route[:-1]))
    for kind in retreat:
        await move_arm(arm, points[source][kind])
    for kind in route:
        await move_arm(arm, points[destination][kind])
    await arm.gripper_controller.release(width=133.0, speed=50.0)
    move = plate_move(plate, source, destination)
    for kind in retreat:
        await move_arm(arm, points[destination][kind])
    return move
