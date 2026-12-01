from unitelabs.sdk import Client

from shared.devices import check_device

WAVELENGTH_NM = 492
WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


async def move_carrier(device: str, *, extended: bool) -> None:
    service_id = check_device(device)
    client = Client()
    try:
        reader = await client.get_service(service_id)
        if extended:
            await reader.carrier_controller.extend()
        else:
            await reader.carrier_controller.retract()
    finally:
        await client.close()


async def measure_plate(device: str) -> dict[str, float]:
    service_id = check_device(device)
    client = Client()
    try:
        reader = await client.get_service(service_id)
        result = await reader.measurement_controller.read_absorbance(
            wavelength=WAVELENGTH_NM,
            reference_wavelength=0,
            bandwidth=10,
            flashes=10,
            settle_time=0,
            plate_layout="96",
            wells=WELLS,
        )
        readings = dict(zip(result["WellIds"], result["Absorbances"], strict=True))
        if len(result["WellIds"]) != len(WELLS) or readings.keys() != set(WELLS):
            raise ValueError("Reader did not return one absorbance for each of the 96 wells")
        return readings
    finally:
        await client.close()
