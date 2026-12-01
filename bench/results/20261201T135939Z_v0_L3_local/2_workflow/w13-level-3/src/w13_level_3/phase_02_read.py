import asyncio

from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.steps.plate_reader import position_carrier, read_plate
from shared.utils.operator_input import ask_operator, operator_confirm

WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Read plate twice")
async def phase_read(reader: str) -> tuple[str, dict[str, dict[str, float]]]:
    await position_carrier(reader, extend=True)
    plate = await ask_operator(
        f"Move the Level 3 plate from the BioShake to the extended carrier of {reader}. "
        "Orient A1 at the back left and enter the plate barcode.",
        PlateLoaded,
    )
    await position_carrier(reader, extend=False)
    read_a = await read_plate(reader, WELLS)
    await asyncio.sleep(120)
    read_b = await read_plate(reader, WELLS)
    await position_carrier(reader, extend=True)
    await operator_confirm(f"Remove plate {plate.barcode} from the extended carrier of {reader}.")
    await position_carrier(reader, extend=False)
    return plate.barcode, {"A": read_a, "B": read_b}
