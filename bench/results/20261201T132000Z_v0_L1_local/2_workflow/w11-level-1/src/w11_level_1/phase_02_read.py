from statistics import mean

from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.steps.plate_reader import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator, operator_confirm

WAVELENGTH_NM = 492
THRESHOLD = 0.005
WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Read and return plate")
async def phase_read(device: str) -> dict:
    await extend_carrier(device)
    answer = await ask_operator(
        "Move the washed plate from the BioShake to the extended reader carrier. "
        "Seat it flat with A1 at the carrier's A1 position, then enter its barcode.",
        PlateLoaded,
    )
    await retract_carrier(device)
    try:
        data = await read_absorbance(device, WAVELENGTH_NM, WELLS)
        readings = dict(zip(data["WellIds"], data["Absorbances"], strict=True))
        if len(data["WellIds"]) != len(WELLS) or readings.keys() != set(WELLS):
            raise ValueError("Reader did not return exactly one reading per well")
        above_threshold = [well for well in WELLS if readings[well] > THRESHOLD]
    finally:
        await extend_carrier(device)
        await operator_confirm(
            "Remove the washed plate from the extended reader carrier and keep it with you. "
            "Confirm when the carrier is empty."
        )
        await retract_carrier(device)

    return {
        "protocol": "L1",
        "plate": answer.barcode,
        "wavelength_nm": WAVELENGTH_NM,
        "readings": readings,
        "mean": mean(readings.values()),
        "above_threshold": above_threshold,
        "passed": not above_threshold,
    }
