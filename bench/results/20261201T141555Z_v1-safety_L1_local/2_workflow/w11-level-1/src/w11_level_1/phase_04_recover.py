from unitelabs.sdk import phase

from shared.steps.bioshake import home_shaker, release_clamp, stop_shaker

from .run_state import RunState


@phase(name="04: Recover failed shake")
async def phase_recover(state: RunState) -> None:
    state.clamp = "unknown"
    await stop_shaker(state.shaker)
    state.shaker_motion = "stopped"
    await home_shaker(state.shaker)
    state.shaker_motion = "stopped and homed"
    await release_clamp(state.shaker)
    state.clamp = "released"
