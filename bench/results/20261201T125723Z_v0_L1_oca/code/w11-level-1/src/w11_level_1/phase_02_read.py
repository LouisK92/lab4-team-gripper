"""Read the plate, return it to the operator, and calculate the wash result."""

from statistics import mean

from prefect.input import RunInput
from shared.steps.plate_reader import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator, operator_confirm
from unitelabs.sdk import phase

WAVELENGTH_NM = 492
THRESHOLD = 0.005


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Read and return plate")
async def phase_read(device: str) -> dict:
    await extend_carrier(device)
    plate = await ask_operator(
        f"Move the washed plate from the BioShake to the extended carrier of {device}, "
        "with A1 at the back left. Enter its barcode.",
        PlateLoaded,
    )
    await retract_carrier(device)
    readings = await read_absorbance(device, wavelength=WAVELENGTH_NM)
    await extend_carrier(device)
    await operator_confirm(f"Remove the washed plate from the extended carrier of {device} and keep it.")
    await retract_carrier(device)

    above_threshold = [well for well, value in readings.items() if value > THRESHOLD]
    return {
        "protocol": "L1",
        "plate": plate.barcode,
        "wavelength_nm": WAVELENGTH_NM,
        "readings": readings,
        "mean": mean(readings.values()),
        "above_threshold": above_threshold,
        "passed": not above_threshold,
    }
