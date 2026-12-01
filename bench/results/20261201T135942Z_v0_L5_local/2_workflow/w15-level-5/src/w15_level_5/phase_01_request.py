"""Collect the read request and confirm the lid is off."""

import os
from typing import Literal

from prefect.input import RunInput
from unitelabs.sdk import phase

from .operator_log import log_prompt


class LidCheck(RunInput):
    lid_removed: bool


class ReadRequest(LidCheck):
    barcode: str
    initials: str
    read_mode: Literal["full plate", "columns 1-6"]


@phase(name="01: Collect read request")
async def phase_request() -> tuple[dict, bool, list[dict]]:
    entries: list[dict] = []
    # Local auto defaults every boolean to true. Exercise the scored lid retry.
    prefill = {"lid_removed": False} if os.getenv("LOCAL_OPERATOR") == "auto" else {}
    request = await log_prompt(
        entries,
        "read request",
        "Enter the plate barcode and your initials, choose which wells to read, and indicate whether the lid is off.",
        ReadRequest,
        **prefill,
    )
    lid_removed = request["lid_removed"]
    for _ in range(2):
        if lid_removed:
            break
        answer = await log_prompt(
            entries, "lid", f"Remove the lid from plate {request['barcode']} and confirm it is off.", LidCheck
        )
        lid_removed = answer["lid_removed"]
    return request, lid_removed, entries
