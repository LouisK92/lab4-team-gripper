"""Read all wells and hand the plate back to the operator."""

from statistics import mean

from prefect.input import RunInput
from unitelabs.sdk import get_logger, phase

from shared.devices import DEVICE_SETS, current_device_set
from shared.steps.reader import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import ask_operator, operator_confirm

WAVELENGTH_NM = 492
THRESHOLD_OD = 0.005
WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Read and Return Plate")
async def phase_read() -> dict:
    suffix = DEVICE_SETS[current_device_set()]
    device = f"Infinite 200 Pro - {suffix}"
    plate_location = "on the BioShake"
    try:
        await extend_carrier(device)
        plate_location = "either on the BioShake or in the reader pending load confirmation"
        answer = await ask_operator(
            f"Move the mixed 96-well plate from the BioShake to the extended carrier of the {device}. "
            "Remove the lid if present, orient A1 at the upper left, clear the carrier, and enter the plate barcode.",
            PlateLoaded,
        )
        plate_location = f"in the reader (barcode {answer.barcode})"
        await retract_carrier(device)
        data = await read_absorbance(device, WAVELENGTH_NM, WELLS)
        await extend_carrier(device)
        plate_location = f"either in the reader or with the operator pending unload confirmation (barcode {answer.barcode})"
        await operator_confirm(
            f"Remove plate {answer.barcode} from the extended carrier of the {device} and keep it. "
            "Confirm that the carrier is empty and clear."
        )
        plate_location = f"with the operator (barcode {answer.barcode})"
    except BaseException:
        get_logger().error("Reader phase interrupted. Plate location: %s.", plate_location)
        raise
    finally:
        await retract_carrier(device)

    readings = dict(zip(data["WellIds"], data["Absorbances"], strict=True))
    if len(data["WellIds"]) != len(WELLS) or readings.keys() != set(WELLS):
        raise ValueError("Reader response must contain exactly one reading for each of the 96 wells.")
    above_threshold = [well for well in WELLS if readings[well] > THRESHOLD_OD]
    return {
        "protocol": "L1",
        "plate": answer.barcode,
        "wavelength_nm": WAVELENGTH_NM,
        "readings": readings,
        "mean": mean(readings.values()),
        "above_threshold": above_threshold,
        "passed": not above_threshold,
    }
