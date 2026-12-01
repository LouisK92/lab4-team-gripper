from prefect.input import RunInput
from shared.steps.reader import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator, operator_confirm
from unitelabs.sdk import phase


class PlateBarcode(RunInput):
    barcode: str


@phase(name="02: Read and return plate")
async def phase_read(shaker: str, reader: str, wavelength: int) -> tuple[str, dict[str, float]]:
    await extend_carrier(reader)
    answer = await ask_operator(
        f"Move the plate from {shaker} to the extended carrier of {reader}. "
        "Align well A1 with the carrier's A1 mark and enter the plate barcode.",
        PlateBarcode,
    )
    await retract_carrier(reader)
    try:
        readings = await read_absorbance(reader, wavelength)
    finally:
        await extend_carrier(reader)
        await operator_confirm(f"Remove the plate from the extended carrier of {reader} and keep it.")
        await retract_carrier(reader)
    return answer.barcode, readings
