from unitelabs.sdk import phase

from shared.steps.tecan import extend_carrier, read_plate, retract_carrier

from .operator_forms import ReadRequest, record_prompt


@phase(name="02: Load and read plate")
async def phase_read(
    device: str, request: ReadRequest
) -> tuple[dict[str, float], list[dict], list[dict]]:
    operator_steps: list[dict] = []
    carrier: list[dict] = []
    carrier.append(await extend_carrier(device))
    await record_prompt(
        operator_steps,
        "load plate",
        f"Place unlidded plate {request.barcode} from the bench onto the reader carrier with A1 at the back left.",
    )
    carrier.append(await retract_carrier(device))
    columns = 12 if request.read_mode == "full plate" else 6
    wells = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, columns + 1)]
    return await read_plate(device, wells), operator_steps, carrier
