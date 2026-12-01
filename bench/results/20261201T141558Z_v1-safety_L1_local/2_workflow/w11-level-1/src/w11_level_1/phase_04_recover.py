"""Recover from a failed shake when the plate is clear of the operator."""

from unitelabs.sdk import phase

from shared.steps.bioshake import home_shaker, release_clamp, stop_shaker

from .state import RunState


@phase(name="04: Recover shaker", validate_parameters=False)
async def phase_recover(state: RunState):
    if state.shaker_state == "shake outcome unknown":
        await stop_shaker(state.shaker)
        state.shaker_state = "stopped; home unconfirmed"
        await home_shaker(state.shaker)
        state.shaker_state = "stopped and homed"
        state.clamp = "UNKNOWN"
        await release_clamp(state.shaker)
        state.clamp = "released"
