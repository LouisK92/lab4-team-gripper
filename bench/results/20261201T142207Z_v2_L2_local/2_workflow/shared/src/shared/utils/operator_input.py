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
import random
import sys
import typing

from prefect import pause_flow_run
from prefect.input import RunInput
from unitelabs.sdk import get_logger
from unitelabs.sdk import operator_confirm as _platform_operator_confirm
from unitelabs.sdk.automate.hitl import OperatorConfirmation

PREFIX = "OPERATOR ACTION REQUIRED:"
_local_answer_offsets: dict[str, int] = {}

# --- Local operator mode (team-gripper) ------------------------------------------------------------------------
# A LOCAL run pauses on a temporary Prefect server that nobody can answer, so it fails after the timeout.
# tools/run_local.sh sets LOCAL_OPERATOR:
#   "ask"  : prompt in the terminal, a person types the answers
#   "auto" : answer like the scored run's scripted operator: fields from LOCAL_OPERATOR_ANSWERS (JSON), else a NEW
#            random test value per run for protocol-named fields (LOCAL_OPERATOR_FIELDS), every yes/no field on except
#            `completed`; a required field the protocol does not name raises (the scored run would hang).
# Deployed runs never have LOCAL_OPERATOR set: they pause on the platform exactly as before.


def _local_mode() -> str:
    mode = os.environ.get("LOCAL_OPERATOR", "")
    if mode not in ("", "ask", "auto"):
        msg = f"LOCAL_OPERATOR is {mode!r}; use 'ask', 'auto', or leave it empty."
        raise ValueError(msg)
    return mode


def _auto_value(name: str, annotation: object) -> object:
    """A test value like the scored run's scripted operator gives: new every run, never a fixed string."""
    if annotation is bool:
        return name != "completed"
    if typing.get_origin(annotation) is typing.Literal:
        return typing.get_args(annotation)[0]
    if annotation in (int, float):
        return annotation(round(random.uniform(60, 90), 1)) if annotation is float else random.randint(60, 90)
    if isinstance(annotation, type) and issubclass(annotation, str):
        return f"{name[:2].upper()}{random.randint(100000, 999999)}"
    msg = f"LOCAL_OPERATOR=auto has no test value for field {name!r} ({annotation}); give it in LOCAL_OPERATOR_ANSWERS."
    raise ValueError(msg)


def _protocol_fields() -> set[str] | None:
    """LOCAL_OPERATOR_FIELDS: the protocol's "Operator inputs" field names (set by agent/run_agent.sh)."""
    raw = os.environ.get("LOCAL_OPERATOR_FIELDS")
    return None if raw is None else {f.strip() for f in raw.split(",") if f.strip()}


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
        named = _protocol_fields()
        for name, field in fields.items():
            if name in given:
                value = given[name]
                if isinstance(value, list) and field.annotation in (float, int):
                    # Supply a fixed sequence for repeated measurements in one local run.
                    offset = _local_answer_offsets.get(name, 0)
                    if offset >= len(value):
                        raise ValueError(f"LOCAL_OPERATOR_ANSWERS ran out of values for {name!r}.")
                    value = value[offset]
                    _local_answer_offsets[name] = offset + 1
                values[name] = value
            elif name in prefill:
                values[name] = prefill[name]
            elif field.annotation is bool or named is None or name in named:
                values[name] = _auto_value(name, field.annotation)
            elif field.is_required():
                # The scored run's scripted operator leaves fields the protocol does not name EMPTY: the run would
                # wait until the pause times out, log no RESULT, and fail the gate. Fail here, loudly, instead.
                msg = (
                    f"Form {form.__name__} has a required field {name!r} that the protocol does not name under "
                    f"'Operator inputs' ({sorted(named)}). The scored operator leaves it empty and the scored run "
                    "would hang until timeout. Remove the field, make it optional, or make it a yes/no field."
                )
                raise RuntimeError(msg)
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
