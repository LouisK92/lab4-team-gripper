"""Load the reader and collect paired absorbance measurements."""

import asyncio

from prefect.input import RunInput
from shared.steps.tecan import extend_carrier, read_plate, retract_carrier
from shared.utils.operator_input import ask_operator, operator_confirm
from unitelabs.sdk import get_logger, phase


class PlateLoaded(RunInput):
    barcode: str


@phase(name="02: Read assay plate twice")
async def phase_read(shaker: str, reader: str) -> tuple[str, dict[str, dict[str, float]]]:
    await extend_carrier(reader)
    loaded = await ask_operator(
        f"Move the mixed assay plate from {shaker} to the extended carrier of {reader}. "
        "Seat it with A1 aligned to the carrier's A1 mark and enter the plate barcode.",
        PlateLoaded,
    )
    await retract_carrier(reader)
    read_a = await read_plate(reader, "A")
    get_logger().info("Leaving the plate in the reader for 120 seconds")
    await asyncio.sleep(120)
    read_b = await read_plate(reader, "B")
    await extend_carrier(reader)
    await operator_confirm(f"Remove assay plate {loaded.barcode} from {reader}, then confirm.")
    await retract_carrier(reader)
    return loaded.barcode, {"A": read_a, "B": read_b}
