"""Unload the plate and handle any spill."""

from prefect.input import RunInput
from shared.steps.reader import move_reader_carrier
from unitelabs.sdk import phase

from .operator_log import log_prompt


class UnloadCheck(RunInput):
    plate_removed: bool
    spill: bool


class CleanupCheck(RunInput):
    cleaned: bool


@phase(name="03: Unload and clean reader")
async def phase_teardown(device: str, barcode: str) -> tuple[bool, list[dict], list[dict]]:
    entries: list[dict] = []
    carrier = [await move_reader_carrier(device, "extend")]
    spill = False
    try:
        for _ in range(3):
            answer = await log_prompt(
                entries,
                "unload plate",
                f"Remove plate {barcode} from the carrier of {device} and put it on the bench. "
                "Confirm the plate is off and report whether any liquid spilled on the carrier.",
                UnloadCheck,
            )
            spill |= answer["spill"]
            if answer["plate_removed"]:
                break
        else:
            raise RuntimeError("Plate removal was not confirmed after three prompts")

        if spill:
            for _ in range(3):
                answer = await log_prompt(
                    entries,
                    "cleaned",
                    f"Wipe the carrier of {device} with 70% ethanol on a lint-free tissue. "
                    "Dry the carrier and confirm it is clean and dry.",
                    CleanupCheck,
                )
                if answer["cleaned"]:
                    break
            else:
                raise RuntimeError("Carrier cleanup was not confirmed after three prompts")
    finally:
        carrier.append(await move_reader_carrier(device, "retract"))
    return spill, entries, carrier
