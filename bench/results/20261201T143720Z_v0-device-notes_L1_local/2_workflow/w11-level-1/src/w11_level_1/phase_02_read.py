from statistics import mean

from prefect.input import RunInput
from unitelabs.sdk import get_logger, phase

from shared.steps.reader import extend_carrier, read_plate, retract_carrier
from shared.utils.operator_input import ask_operator, operator_confirm

WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]
WAVELENGTH_NM = 492
THRESHOLD = 0.005


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Read and return plate")
async def phase_read(shaker: str, reader: str) -> dict:
    plate_location = shaker
    carrier_retracted = False
    try:
        await extend_carrier(reader)
        plate_location = f"at {shaker} or {reader}, pending operator confirmation"
        answer = await ask_operator(
            f"Move the washed plate from {shaker} to the extended carrier of {reader}. "
            "Remove any lid, orient A1 at the upper left, clear the carrier, and enter the plate barcode.",
            PlateLoaded,
        )
        plate_location = reader
        await retract_carrier(reader)
        carrier_retracted = True
        data = await read_plate(reader, WELLS, WAVELENGTH_NM)

        carrier_retracted = False
        await extend_carrier(reader)
        plate_location = f"at {reader} or with the operator, pending confirmation"
        await operator_confirm(
            f"Remove plate {answer.barcode} from the extended carrier of {reader}. "
            "Keep the plate, clear the carrier, and confirm removal."
        )
        plate_location = "with the operator"
    except BaseException:
        get_logger().error(f"Read phase interrupted. Last known plate location: {plate_location}")
        raise
    finally:
        if not carrier_retracted:
            await retract_carrier(reader)

    readings = dict(zip(data["WellIds"], data["Absorbances"], strict=True))
    if len(data["WellIds"]) != len(WELLS) or readings.keys() != set(WELLS):
        raise ValueError("The reader did not return one reading per well for the full plate")
    above_threshold = [well for well in WELLS if readings[well] > THRESHOLD]
    return {
        "protocol": "L1",
        "plate": answer.barcode,
        "wavelength_nm": WAVELENGTH_NM,
        "readings": readings,
        "mean": mean(readings.values()),
        "above_threshold": above_threshold,
        "passed": not above_threshold,
    }
