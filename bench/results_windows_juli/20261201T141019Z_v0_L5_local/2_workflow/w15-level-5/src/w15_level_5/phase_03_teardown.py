from unitelabs.sdk import phase

from shared.steps.tecan import extend_carrier, retract_carrier

from .operator_forms import CleanCheck, UnloadCheck, record_prompt


@phase(name="03: Unload and clean reader")
async def phase_teardown(
    device: str, barcode: str
) -> tuple[bool, list[dict], list[dict]]:
    operator_steps: list[dict] = []
    carrier: list[dict] = []
    carrier.append(await extend_carrier(device))
    spill = False
    for _ in range(3):
        answer = await record_prompt(
            operator_steps,
            "unload plate",
            f"Take plate {barcode} off the reader carrier and return it to the bench. "
            "Confirm the plate is off and report any liquid spilled on the carrier.",
            UnloadCheck,
        )
        spill = spill or answer.spill
        if answer.plate_removed:
            break
    else:
        raise RuntimeError("Plate removal was not confirmed after three attempts.")

    if spill:
        for _ in range(3):
            answer = await record_prompt(
                operator_steps,
                "cleaned",
                "Clean the reader carrier with 70% ethanol on a lint-free tissue. "
                "Dry the carrier and confirm when done.",
                CleanCheck,
            )
            if answer.cleaned:
                break
        else:
            raise RuntimeError("Carrier cleaning was not confirmed after three attempts.")

    carrier.append(await retract_carrier(device))
    return spill, operator_steps, carrier
