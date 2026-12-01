from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.steps.plate_reader import position_carrier, read_plate
from shared.utils.operator_input import ask_operator


class PlateBarcode(RunInput):
    barcode: str


@phase(name="02: Load and Read Plate")
async def phase_read(device: str) -> tuple[str, dict[str, float]]:
    await position_carrier(device, extended=True)
    plate = await ask_operator(
        "Move the washed plate from the BioShake onto the extended reader carrier "
        "with A1 at the back left. Enter the barcode printed on the plate.",
        PlateBarcode,
    )
    await position_carrier(device, extended=False)
    return plate.barcode, await read_plate(device)
