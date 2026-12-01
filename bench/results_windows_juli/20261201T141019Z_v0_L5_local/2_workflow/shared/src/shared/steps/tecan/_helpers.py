from unitelabs.sdk import Client

from shared.devices import check_device


async def get_reader_service(device: str):
    service_id = check_device(device)
    client = Client()
    try:
        service = await client.get_service(service_id)
        if service is None:
            raise ValueError(f"Reader {device!r} is unavailable.")
    except BaseException:
        await client.close()
        raise
    return service, client


async def move_carrier(device: str, action: str) -> None:
    service, client = await get_reader_service(device)
    try:
        if action == "extend":
            await service.carrier_controller.extend()
        else:
            await service.carrier_controller.retract()
    finally:
        await client.close()


async def read_absorbance(device: str, wavelength: int, wells: list[str]) -> dict:
    service, client = await get_reader_service(device)
    try:
        return await service.measurement_controller.read_absorbance(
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
