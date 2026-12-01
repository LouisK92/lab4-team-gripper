"""SDK commands for this device."""

from .._helpers import command


async def extend_carrier(device: str):
    return await command(device, "carrier_controller", "extend")


async def retract_carrier(device: str):
    return await command(device, "carrier_controller", "retract")


async def read_absorbance(device: str, **parameters):
    return await command(device, "measurement_controller", "read_absorbance", **parameters)
