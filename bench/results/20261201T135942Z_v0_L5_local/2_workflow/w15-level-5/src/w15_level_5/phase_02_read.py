"""Load the plate by hand and read the requested wells."""

from shared.steps.reader import move_reader_carrier, read_plate_absorbance
from unitelabs.sdk import phase

from .operator_log import log_prompt


@phase(name="02: Load and read plate")
async def phase_read(
    device: str, barcode: str, read_mode: str, wavelength: int
) -> tuple[dict[str, float], list[dict], list[dict]]:
    entries: list[dict] = []
    carrier = [await move_reader_carrier(device, "extend")]
    await log_prompt(
        entries,
        "load plate",
        f"Place plate {barcode} on the extended carrier of {device}, with well A1 at the back left. Confirm when loaded.",
    )
    carrier.append(await move_reader_carrier(device, "retract"))
    columns = 12 if read_mode == "full plate" else 6
    wells = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, columns + 1)]
    readings = await read_plate_absorbance(device, wavelength, wells)
    return readings, entries, carrier
