"""Steps: one device action each. Phases call these."""

import time

from prefect.cache_policies import NONE
from unitelabs.sdk import Client, get_logger, step

from shared.devices import check_device, current_device_set
from shared.utils.test_profile import scaled


def device_name(kind: str) -> str:
    """Display name of a device of our set, e.g. 'BioShake 3000-T elm' -> 'BioShake 3000-T elm - Sim 5'."""

    n = current_device_set().split("-")[1]
    return f"{kind} - Sim {n}"


@step(name="Connect", cache_policy=NONE)
async def connect_step(kind: str):
    """Look up the device in our set (check_device refuses other sets) and connect to it."""

    logger = get_logger()
    name = device_name(kind)
    service_id = check_device(name)
    logger.info(f"Connecting to {name!r} (service {service_id})")
    return await Client().get_service(service_id)


@step(name="List Commands", cache_policy=NONE)
async def list_commands_step(service, features: list[str]) -> None:
    """Log the commands each feature offers. Useful when exploring a device."""

    logger = get_logger()
    for feature in features:
        actions = list((await getattr(service, feature)).actions)
        logger.info(f"  {feature}: {actions}")


@step(name="Secure Clamp", cache_policy=NONE)
async def secure_clamp_step(shaker) -> None:
    await shaker.clamp_controller.secure()
    get_logger().info("Clamp secured")


@step(name="Release Clamp", cache_policy=NONE)
async def release_clamp_step(shaker) -> None:
    await shaker.clamp_controller.release()
    get_logger().info("Clamp released")


@step(name="Shake For Time", cache_policy=NONE)
async def shake_step(shaker, speed_rpm: int, duration_s: int) -> None:
    logger = get_logger()
    logger.info(f"Shaking at {speed_rpm} rpm for {duration_s} s ...")
    t0 = time.monotonic()
    # Observable command: returns when the device has finished.
    await shaker.shaker_controller.start_for_time(speed=speed_rpm, acceleration=5, duration=scaled(duration_s))
    logger.info(f"Shake finished after {time.monotonic() - t0:.1f} s (wall clock)")


@step(name="Retract Carrier", cache_policy=NONE)
async def retract_carrier_step(reader) -> None:
    await reader.carrier_controller.retract()
    get_logger().info("Reader carrier retracted")


@step(name="Read Absorbance", cache_policy=NONE)
async def read_absorbance_step(reader, wells: list[str]) -> dict:
    # The simulated filter only accepts these values (DEVICES.md).
    return await reader.measurement_controller.read_absorbance(
        wavelength=492,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=wells,
    )
