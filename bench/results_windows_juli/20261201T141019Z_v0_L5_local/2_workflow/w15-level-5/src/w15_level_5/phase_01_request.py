from unitelabs.sdk import phase

from .operator_forms import LidCheck, ReadRequest, record_prompt


@phase(name="01: Collect read request")
async def phase_request() -> tuple[ReadRequest, bool, list[dict]]:
    history: list[dict] = []
    request = await record_prompt(
        history,
        "read request",
        "Enter the barcode and your initials, select the wells to read, and report whether the plate lid is off.",
        ReadRequest,
        lid_removed=False,
    )
    lid_removed = request.lid_removed
    for _ in range(2):
        if lid_removed:
            break
        answer = await record_prompt(
            history,
            "lid",
            f"Remove the lid from plate {request.barcode} on the bench and confirm it is off.",
            LidCheck,
        )
        lid_removed = answer.lid_removed
    return request, lid_removed, history
