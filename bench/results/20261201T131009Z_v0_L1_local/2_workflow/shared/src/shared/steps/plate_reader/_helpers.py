from unitelabs.sdk import Client

from shared.devices import check_device


async def get_service(device: str):
    service_id = check_device(device)
    client = Client()
    service = await client.get_service(service_id)
    if service is None:
        raise ValueError(f"Service {device!r} was not found.")
    return service, client


async def extend(service) -> None:
    await service.carrier_controller.extend()


async def retract(service) -> None:
    await service.carrier_controller.retract()


async def measure(service, wavelength_nm: int, wells: list[str]) -> dict:
    return await service.measurement_controller.read_absorbance(
        wavelength=wavelength_nm,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=wells,
    )
