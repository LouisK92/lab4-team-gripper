"""Recover the shaker after an interrupted timed mix."""

from shared.steps.bioshake import home_shaker, release_clamp, stop_shaker
from unitelabs.sdk import phase

from .state import WashCheck


@phase(name="04: Recover shaker")
async def phase_recover(run: WashCheck) -> None:
    if run.shaker_state == "shake outcome UNKNOWN":
        await stop_shaker(run.shaker)
        run.shaker_state = "stopped"
        await home_shaker(run.shaker)
        run.shaker_state = "stopped and homed"
        run.clamp = "UNKNOWN"
        await release_clamp(run.shaker)
        run.clamp = "released"
