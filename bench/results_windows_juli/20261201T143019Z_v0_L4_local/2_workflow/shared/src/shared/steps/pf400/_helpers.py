from unitelabs.sdk import Client

from shared.devices import DEVICE_SETS, check_device, current_device_set


async def get_service():
    suffix = DEVICE_SETS[current_device_set()]
    device = f"PF400 750 mm, extended reach, on rail - {suffix}"
    service_id = check_device(device)
    client = Client()
    service = await client.get_service(service_id)
    return service, client, service_id


async def read_station_points(client, service_id: str) -> dict:
    suffix = DEVICE_SETS[current_device_set()].upper()
    stations = {
        **{station: f"PLATE STAND - {suffix} - {station}" for station in ("IN_1", "IN_2", "OUT_1", "OUT_2")},
        "BIOSHAKE": f"BIOSHAKE 3000-T ELM - {suffix}",
        "VSPIN_LOADER": f"MICROPLATE CENTRIFUGE - {suffix} - ACCESS2 STAGE",
        "READER": f"INFINITE 200 PRO - {suffix} - CARRIER",
    }
    devices = await client.list_devices(auto=True)
    arm = next(device for device in devices if service_id in (device.server_uuids or []))
    points = {point.name: point for point in await client.list_teach_points(arm.id, auto=True)}
    return {
        station: {kind: points[f"{kind}_{name}"].joints for kind in ("SAFE", "TRANSITION", "APPROACH", "NEST")}
        for station, name in stations.items()
    }


async def move_arm(arm, joints: dict) -> None:
    await arm.joint_movement_controller.move_to_with_rail(
        column=float(joints["column"]),
        shoulder=float(joints["shoulder"]),
        elbow=float(joints["elbow"]),
        wrist=float(joints["wrist"]),
        rail=float(joints["rail"]),
        profile=5,
    )

