from unitelabs.sdk import Client

from shared.devices import check_device


async def get_service(device: str):
    service_id = check_device(device)
    client = Client()
    service = await client.get_service(service_id)
    if service is None:
        raise ValueError(f"No service found for {device!r}")
    return service, client


async def move_carrier(service, *, extend: bool) -> None:
    if extend:
        await service.carrier_controller.extend()
    else:
        await service.carrier_controller.retract()


async def measure_absorbance(service, wells: list[str]) -> dict[str, float]:
    result = await service.measurement_controller.read_absorbance(
        wavelength=492,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=wells,
    )
    readings = dict(zip(result["WellIds"], result["Absorbances"], strict=True))
    if set(readings) != set(wells) or len(result["WellIds"]) != len(wells):
        raise ValueError("Reader did not return exactly one reading for each requested well")
    return readings
