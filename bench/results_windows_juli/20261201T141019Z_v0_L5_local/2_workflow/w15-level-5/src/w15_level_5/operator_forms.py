from datetime import UTC, datetime
from typing import Literal

from prefect.input import RunInput

from shared.utils.operator_input import ask_operator, operator_confirm

ReadMode = Literal["full plate", "columns 1-6"]


class LidCheck(RunInput):
    lid_removed: bool


class ReadRequest(LidCheck):
    barcode: str
    initials: str
    read_mode: ReadMode


class UnloadCheck(RunInput):
    plate_removed: bool
    spill: bool


class CleanCheck(RunInput):
    cleaned: bool


def timestamp() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


async def record_prompt[T: RunInput](
    history: list[dict], name: str, prompt: str, form: type[T] | None = None, **prefill: object
) -> T | None:
    asked_at = timestamp()
    if form is None:
        await operator_confirm(prompt)
        response = None
        answer = {"confirmed": True}
    else:
        response = await ask_operator(prompt, form, description=prompt, **prefill)
        answer = response.model_dump(exclude={"description"})
    history.append(
        {"step": name, "asked_at": asked_at, "answered_at": timestamp(), "answer": answer}
    )
    return response
