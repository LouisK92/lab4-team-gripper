from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.steps.plate_reader import extend_carrier, read_plate, retract_carrier
from shared.utils.operator_input import ask_operator, operator_confirm


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Transfer and read plate")
async def phase_read(shaker: str, reader: str, wavelength: int) -> tuple[str, dict[str, float]]:
    await extend_carrier(reader)
    try:
        plate = await ask_operator(
            f"Move the plate from {shaker} onto the extended carrier of {reader}. "
            "Align well A1 with the carrier's A1 marking and enter the plate barcode.",
            PlateLoaded,
        )
    finally:
        await retract_carrier(reader)

    try:
        readings = await read_plate(reader, wavelength)
    finally:
        await extend_carrier(reader)
        try:
            await operator_confirm(f"Remove the plate from {reader} and keep it, then confirm.")
        finally:
            await retract_carrier(reader)
    return plate.barcode, readings
