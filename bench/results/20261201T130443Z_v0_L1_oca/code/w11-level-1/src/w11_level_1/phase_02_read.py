from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.steps.plate_reader import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Load and Read Plate")
async def phase_read(wavelength: int) -> tuple[str, dict[str, float]]:
    await extend_carrier()
    answer = await ask_operator(
        "Move the washed plate from the BioShake to the extended reader carrier. "
        "Align well A1 with the carrier's A1 position and enter the plate barcode.",
        PlateLoaded,
    )
    await retract_carrier()
    return answer.barcode, await read_absorbance(wavelength)
