"""Raw Tecan reader commands."""

from unitelabs.sdk import Client, get_logger

from shared.devices import check_device


async def move_carrier(device: str, *, extend: bool) -> None:
    service_id = check_device(device)
    client = Client()
    try:
        service = await client.get_service(service_id)
        if extend:
            await service.carrier_controller.extend()
        else:
            await service.carrier_controller.retract()
    finally:
        await client.close()


async def measure_absorbance(device: str, wavelength: int, wells: list[str]) -> dict:
    service_id = check_device(device)
    client = Client()
    try:
        service = await client.get_service(service_id)
        controller = service.measurement_controller
        try:
            return await controller.read_absorbance(
                wavelength=wavelength,
                reference_wavelength=0,
                bandwidth=10,
                flashes=10,
                settle_time=0,
                plate_layout="96",
                wells=wells,
            )
        except BaseException:
            try:
                if "stop_reading" in (await controller).actions:
                    await controller.stop_reading()
            except Exception:
                get_logger().exception("Could not stop the reader after a failed measurement")
            raise
    finally:
        await client.close()
