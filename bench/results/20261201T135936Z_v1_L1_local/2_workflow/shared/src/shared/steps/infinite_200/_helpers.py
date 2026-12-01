"""SDK commands for the instrument."""

from unitelabs.sdk import Client

from shared.devices import check_device


async def extend_carrier(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.carrier_controller.extend()


async def retract_carrier(device: str):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.carrier_controller.retract()


async def read_absorbance(
    device: str,
    *,
    wavelength: int,
    reference_wavelength: int,
    bandwidth: int,
    flashes: int,
    settle_time: int,
    plate_layout: str,
    wells: list[str],
):
    service_id = check_device(device)
    async with Client() as client:
        service = await client.get_service(service_id)
        return await service.measurement_controller.read_absorbance(
            wavelength=wavelength,
            reference_wavelength=reference_wavelength,
            bandwidth=bandwidth,
            flashes=flashes,
            settle_time=settle_time,
            plate_layout=plate_layout,
            wells=wells,
        )
