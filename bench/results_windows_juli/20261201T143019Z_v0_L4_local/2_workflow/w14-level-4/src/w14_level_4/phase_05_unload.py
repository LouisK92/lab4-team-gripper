from unitelabs.sdk import phase

from shared.utils.operator_input import operator_confirm


@phase(name="05: Unload")
async def phase_unload() -> None:
    await operator_confirm("Remove P1 from OUT_1 and the counterweight CW from OUT_2, then confirm.")
