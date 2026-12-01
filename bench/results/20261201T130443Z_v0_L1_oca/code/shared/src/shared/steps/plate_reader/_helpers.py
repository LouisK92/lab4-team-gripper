from unitelabs.sdk import Client

from shared.devices import check_device, current_device_set


async def get_reader_service():
    number = current_device_set().split("-")[1]
    service_id = check_device(f"Infinite 200 Pro - Sim {number}")
    client = Client()
    return await client.get_service(service_id), client


async def extend():
    reader, _client = await get_reader_service()
    await reader.carrier_controller.extend()


async def retract():
    reader, _client = await get_reader_service()
    await reader.carrier_controller.retract()


async def measure_absorbance(wavelength: int, wells: list[str]) -> dict:
    reader, _client = await get_reader_service()
    return await reader.measurement_controller.read_absorbance(
        wavelength=wavelength,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=wells,
    )
