"""Record operator prompts and their answers in the result format."""

from datetime import UTC, datetime

from prefect.input import RunInput
from shared.utils.operator_input import ask_operator, operator_confirm


def timestamp() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


async def log_prompt(
    entries: list[dict], step: str, message: str, form: type[RunInput] | None = None, **prefill: object
) -> dict:
    asked_at = timestamp()
    if form is None:
        await operator_confirm(message)
        answer = {"confirmed": True}
    else:
        response = await ask_operator(message, form, description=message, **prefill)
        answer = response.model_dump(exclude={"description"})
    entries.append({"step": step, "asked_at": asked_at, "answered_at": timestamp(), "answer": answer})
    return answer
