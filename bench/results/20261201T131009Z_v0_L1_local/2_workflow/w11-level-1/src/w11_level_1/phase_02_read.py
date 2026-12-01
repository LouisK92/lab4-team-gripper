import math
from statistics import mean

from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.devices import current_device_set
from shared.steps.plate_reader import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator, operator_confirm

WAVELENGTH_NM = 492
THRESHOLD = 0.005
WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Read and return plate")
async def phase_read() -> dict:
    number = current_device_set().split("-")[1]
    reader = f"Infinite 200 Pro - Sim {number}"
    await extend_carrier(reader)
    loaded = await ask_operator(
        f"Move the plate from BioShake 3000-T elm - Sim {number} to the extended carrier of "
        f"{reader}. Align well A1 with the carrier's A1 position and enter the plate barcode.",
        PlateLoaded,
    )
    await retract_carrier(reader)
    try:
        measurement = await read_absorbance(reader, WAVELENGTH_NM, WELLS)
    finally:
        await extend_carrier(reader)
        try:
            await operator_confirm(f"Remove the plate from the extended carrier of {reader} and keep it with you.")
        finally:
            await retract_carrier(reader)

    readings = dict(zip(measurement["WellIds"], measurement["Absorbances"], strict=True))
    if len(measurement["WellIds"]) != len(WELLS) or readings.keys() != set(WELLS):
        raise ValueError("Reader response must contain exactly one measurement for each of the 96 wells.")
    if not all(math.isfinite(value) for value in readings.values()):
        raise ValueError("Reader response contains non-finite absorbance values.")

    above_threshold = [well for well in WELLS if readings[well] > THRESHOLD]
    return {
        "protocol": "L1",
        "plate": loaded.barcode,
        "wavelength_nm": WAVELENGTH_NM,
        "readings": readings,
        "mean": mean(readings.values()),
        "above_threshold": above_threshold,
        "passed": not above_threshold,
    }
