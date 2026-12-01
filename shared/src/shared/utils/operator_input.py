"""Operator steps for workflows that pause for a person. Call them only in a phase, never in a step.

- `operator_confirm(message)`: the operator does an action and confirms it (one yes/no field, `confirmed`).
- `ask_operator(message, Form)`: the operator does an action and enters data in a form that you define.

Both log the message with the prefix `OPERATOR ACTION REQUIRED:` and pause the run. Resume a paused run with
`uv run scripts/run.py resume <run-id> [--data '{"field": value}']`, or in the platform UI.

Example (in a phase):

    from prefect.input import RunInput
    from shared.utils.operator_input import ask_operator

    class PlateLoaded(RunInput):
        barcode: str  # the field name that the protocol gives under "Operator inputs"

    answer = await ask_operator(
        "Put the plate on the BioShake, A1 at the back left. Enter its barcode.",
        PlateLoaded,
        description="Put the plate on the **BioShake**, well A1 at the back left. Then enter its barcode.",
    )
    plate = answer.barcode
"""

import json
import os
import sys
import typing

from prefect import pause_flow_run
from prefect.input import RunInput
from unitelabs.sdk import get_logger
from unitelabs.sdk import operator_confirm as _platform_operator_confirm
from unitelabs.sdk.automate.hitl import OperatorConfirmation

PREFIX = "OPERATOR ACTION REQUIRED:"

# --- Local operator mode (team-gripper) ------------------------------------------------------------------------
# A LOCAL run pauses on a temporary Prefect server that nobody can answer, so it fails after the timeout.
# tools/run_local.sh sets LOCAL_OPERATOR:
#   "ask"  : prompt in the terminal, a person types the answers
#   "auto" : answer like the scored run's scripted operator: fields from LOCAL_OPERATOR_ANSWERS (JSON) or test
#            values, every yes/no field on except `completed`
# Deployed runs never have LOCAL_OPERATOR set: they pause on the platform exactly as before.


def _local_mode() -> str:
    mode = os.environ.get("LOCAL_OPERATOR", "")
    if mode not in ("", "ask", "auto"):
        msg = f"LOCAL_OPERATOR is {mode!r}; use 'ask', 'auto', or leave it empty."
        raise ValueError(msg)
    return mode


def _auto_value(name: str, annotation: object) -> object:
    if annotation is bool:
        return name != "completed"
    if typing.get_origin(annotation) is typing.Literal:
        return typing.get_args(annotation)[0]
    if isinstance(annotation, type) and issubclass(annotation, str):
        return f"LOCAL-{name.upper()}-001"
    msg = f"LOCAL_OPERATOR=auto has no test value for field {name!r} ({annotation}); give it in LOCAL_OPERATOR_ANSWERS."
    raise ValueError(msg)


def _local_answer[T: RunInput](mode: str, message: str, form: type[T], prefill: dict) -> T:
    fields = {n: f for n, f in form.model_fields.items() if n != "description"}
    given = json.loads(os.environ.get("LOCAL_OPERATOR_ANSWERS") or "{}")
    values: dict[str, object] = {}
    if mode == "ask":
        print(f"\n=== {PREFIX} {message}", file=sys.stderr, flush=True)
        for name, field in fields.items():
            default = prefill.get(name, given.get(name))
            hint = f" [{default}]" if default is not None else ""
            raw = input(f"    {name} ({field.annotation}){hint}: ").strip()
            values[name] = raw if raw else default
    else:
        for name, field in fields.items():
            values[name] = given[name] if name in given else prefill.get(name, _auto_value(name, field.annotation))
    return form.model_validate({k: v for k, v in values.items() if v is not None})


async def operator_confirm(message: str, *args: object, **kwargs: object) -> None:
    """The SDK's operator_confirm; in a local run (LOCAL_OPERATOR set) answered in the terminal or automatically."""

    mode = _local_mode()
    if not mode:
        return await _platform_operator_confirm(message, *args, **kwargs)
    logger = get_logger()
    logger.info(f"{PREFIX} {message}")
    if mode == "ask":
        print(f"\n=== {PREFIX} {message}", file=sys.stderr, flush=True)
        input("    Press Enter to confirm: ")
    logger.info(f"LOCAL OPERATOR ({mode}) confirmed")
    return None


async def ask_operator[T: RunInput](
    message: str, form: type[T], timeout: int = 3600, description: str | None = None, **prefill: object
) -> T:
    """Log `message` for the operator, pause the run, and return the form that the operator filled in.

    `timeout` is in seconds. The run fails if nobody answers in that time.
    `description` (Markdown) is shown with the form in the platform. `prefill` gives default values for fields.
    Both use `RunInput.with_initial_data()`, which drops the `Field(...)` titles of the fields it pre-fills.
    """

    logger = get_logger()
    logger.info(f"{PREFIX} {message}")
    mode = _local_mode()
    if mode:
        answer = _local_answer(mode, message, form, prefill)
        logger.info(f"LOCAL OPERATOR ({mode}) answered: {answer.model_dump(exclude={'description'})}")
        return answer
    if description is not None or prefill:
        form = form.with_initial_data(description=description, **prefill)
    answer = await pause_flow_run(wait_for_input=form, timeout=timeout)
    logger.info(f"Operator answered: {message[:80]}")
    return answer


__all__ = ["PREFIX", "OperatorConfirmation", "ask_operator", "operator_confirm"]
