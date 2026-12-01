from unitelabs.sdk import Client

from shared.devices import check_device


async def get_service(device: str):
    service_id = check_device(device)
    client = Client()
    return await client.get_service(service_id), client


async def extend_carrier(device: str) -> None:
    reader, _ = await get_service(device)
    await reader.carrier_controller.extend()


async def retract_carrier(device: str) -> None:
    reader, _ = await get_service(device)
    await reader.carrier_controller.retract()


async def read_absorbance(device: str, wavelength: int, wells: list[str]) -> dict[str, float]:
    reader, _ = await get_service(device)
    result = await reader.measurement_controller.read_absorbance(
        wavelength=wavelength,
        reference_wavelength=0,
        bandwidth=10,
        flashes=10,
        settle_time=0,
        plate_layout="96",
        wells=wells,
    )
    readings = dict(zip(result["WellIds"], result["Absorbances"], strict=True))
    if set(readings) != set(wells) or len(result["WellIds"]) != len(wells):
        raise ValueError("The reader did not return exactly one reading per requested well.")
    return {well: readings[well] for well in wells}
