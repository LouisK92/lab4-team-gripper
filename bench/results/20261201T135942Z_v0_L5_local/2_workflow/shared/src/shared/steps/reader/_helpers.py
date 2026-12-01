"""SDK calls for the Tecan Infinite 200 Pro."""

from typing import Literal

from shared.devices import check_device
from unitelabs.sdk import Client


async def move_carrier(device: str, action: Literal["extend", "retract"]) -> None:
    service_id = check_device(device)
    async with Client() as client:
        reader = await client.get_service(service_id)
        if action == "extend":
            await reader.carrier_controller.extend()
        else:
            await reader.carrier_controller.retract()


async def read_absorbance(device: str, wavelength: int, wells: list[str]) -> dict:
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
