"""Connect to the instrument assigned to the team."""

from unitelabs.sdk import Client

from shared.devices import check_device


async def _get_service(device: str):
    service_id = check_device(device)
    client = Client()
    try:
        service = await client.get_service(service_id)
        if service is None:
            raise ValueError(f"Service {device!r} is unavailable")
    except BaseException:
        await client.close()
        raise
    return service, client


async def move_carrier(device: str, *, extend: bool) -> None:
    reader, client = await _get_service(device)
    try:
        if extend:
            await reader.carrier_controller.extend()
        else:
            await reader.carrier_controller.retract()
    finally:
        await client.close()


async def measure_absorbance(device: str, wavelength: int, wells: list[str]) -> dict:
    reader, client = await _get_service(device)
    try:
        return await reader.measurement_controller.read_absorbance(
            wavelength=wavelength,
            reference_wavelength=0,
            bandwidth=10,
            flashes=10,
            settle_time=0,
            plate_layout="96",
            wells=wells,
        )
    finally:
        await client.close()
