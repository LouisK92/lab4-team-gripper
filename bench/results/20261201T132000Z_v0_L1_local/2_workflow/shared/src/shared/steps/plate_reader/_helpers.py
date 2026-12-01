from unitelabs.sdk import Client

from shared.devices import check_device


async def get_reader_service(device: str):
    service_id = check_device(device)
    client = Client()
    return await client.get_service(service_id), client


async def extend(reader) -> None:
    await reader.carrier_controller.extend()


async def retract(reader) -> None:
    await reader.carrier_controller.retract()


async def measure_absorbance(reader, wavelength: int, wells: list[str]) -> dict:
    return await reader.measurement_controller.read_absorbance(
        wavelength=wavelength,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=wells,
    )
