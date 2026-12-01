from shared.devices import check_device
from unitelabs.sdk import Client


async def move_carrier(device: str, *, extend: bool) -> None:
    service_id = check_device(device)
    async with Client() as client:
        reader = await client.get_service(service_id)
        if extend:
            await reader.carrier_controller.extend()
        else:
            await reader.carrier_controller.retract()


async def measure_plate(device: str, wavelength: int, wells: list[str]) -> dict:
    service_id = check_device(device)
    async with Client() as client:
        reader = await client.get_service(service_id)
        return await reader.measurement_controller.read_absorbance(
            wavelength=wavelength,
            reference_wavelength=0,
            bandwidth=10,
            flashes=10,
            settle_time=0,
            plate_layout="96",
            wells=wells,
        )
