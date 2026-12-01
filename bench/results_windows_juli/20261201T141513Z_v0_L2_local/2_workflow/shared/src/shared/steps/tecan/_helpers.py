from .._helpers import get_device_service


async def get_service():
    return await get_device_service("Infinite 200 Pro")


async def extend() -> None:
    service, _client = await get_service()
    await service.carrier_controller.extend()


async def retract() -> None:
    service, _client = await get_service()
    await service.carrier_controller.retract()


async def read() -> dict[str, float]:
    service, _client = await get_service()
    wells = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]
    result = await service.measurement_controller.read_absorbance(
        wavelength=492, reference_wavelength=0, bandwidth=10, flashes=10,
        settle_time=0, plate_layout="96", wells=wells,
    )
    readings = dict(zip(result["WellIds"], result["Absorbances"], strict=True))
    if len(result["WellIds"]) != 96 or readings.keys() != set(wells):
        raise ValueError("Reader did not return exactly one measurement for each well.")
    return readings
