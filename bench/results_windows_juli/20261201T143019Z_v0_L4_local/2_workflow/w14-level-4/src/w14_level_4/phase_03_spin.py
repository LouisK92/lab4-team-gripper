from unitelabs.sdk import phase

from shared.steps.pf400 import transfer_plate
from shared.steps.vspin import initialize_vspin, load_bucket, spin_plates, unload_bucket


@phase(name="03: Centrifuge")
async def phase_spin(points: dict) -> list[dict]:
    await initialize_vspin()
    history = []
    for plate, source, bucket in (("P1", "BIOSHAKE", 1), ("CW", "IN_2", 2)):
        history.append(await transfer_plate(points, plate, source, "VSPIN_LOADER"))
        history.append(await load_bucket(plate, bucket))
    await spin_plates(speed=1500, duration=60)
    history.append(await unload_bucket("CW", 2))
    history.append(await transfer_plate(points, "CW", "VSPIN_LOADER", "OUT_2"))
    history.append(await unload_bucket("P1", 1))
    return history
