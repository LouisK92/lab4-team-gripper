from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.steps.tecan import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator, operator_confirm

WAVELENGTH_NM = 492
WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Read and return plate")
async def phase_read(shaker: str, reader: str) -> tuple[str, dict[str, float]]:
    await extend_carrier(reader)
    try:
        loaded = await ask_operator(
            f"Move the washed plate from {shaker} to the extended carrier on {reader}. "
            "Align A1 with the carrier's A1 position and enter the plate barcode.",
            PlateLoaded,
        )
    finally:
        await retract_carrier(reader)

    try:
        readings = await read_absorbance(reader, WAVELENGTH_NM, WELLS)
    finally:
        await extend_carrier(reader)
        try:
            await operator_confirm(f"Remove the washed plate from the extended carrier on {reader} and keep it.")
        finally:
            await retract_carrier(reader)
    return loaded.barcode, readings
