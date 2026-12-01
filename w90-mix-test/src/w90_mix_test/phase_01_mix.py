"""Phase 01: mix on the BioShake."""

from unitelabs.sdk import phase

from ._steps import connect_step, list_commands_step, release_clamp_step, secure_clamp_step, shake_step


@phase(name="01: Mix")
async def phase_mix(speed_rpm: int, duration_s: int, secure_clamp: bool) -> None:
    shaker = await connect_step("BioShake 3000-T elm")
    await list_commands_step(shaker, ["shaker_controller", "clamp_controller"])

    if secure_clamp:
        await secure_clamp_step(shaker)
    try:
        await shake_step(shaker, speed_rpm=speed_rpm, duration_s=duration_s)
    finally:
        # Safe state even if the shake fails: clamp open, so an operator or the arm can take the plate.
        # The original error still propagates (no except).
        await release_clamp_step(shaker)
