"""Tecan service connection and commands."""

from shared.devices import check_device
from unitelabs.sdk import Client


async def get_reader_service(device: str):
    service_id = check_device(device)
    client = Client()
    try:
        return await client.get_service(service_id), client
    except BaseException:
        await client.close()
        raise


async def extend_carrier(service) -> None:
    await service.carrier_controller.extend()


async def retract_carrier(service) -> None:
    await service.carrier_controller.retract()


async def read_plate(service, wells: list[str]) -> dict:
    return await service.measurement_controller.read_absorbance(
        wavelength=492,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=wells,
    )
