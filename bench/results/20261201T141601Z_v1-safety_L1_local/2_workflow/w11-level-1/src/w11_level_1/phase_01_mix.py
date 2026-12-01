"""Load and mix the wash-check plate."""

from prefect.input import RunInput
from shared.steps.bioshake import (
    check_shaker_idle,
    connect_bioshake,
    home_shaker,
    leave_shaker_eco_mode,
    release_clamp,
    secure_clamp,
    shake_plate,
)
from shared.utils.operator_input import ask_operator
from unitelabs.sdk import phase

from .state import WashCheck, utc_now

SHAKE_PARAMETERS = {"speed": 500, "acceleration": 5, "duration": 60}


class PlatePlaced(RunInput):
    plate_placed: bool


@phase(name="01: Load and mix")
async def phase_mix(run: WashCheck) -> None:
    run.action = "connect to shaker"
    run.shaker, run.shaker_client = await connect_bioshake(run.shaker_name)
    run.action = "leave shaker ECO mode"
    await leave_shaker_eco_mode(run.shaker)
    run.action = "confirm shaker is idle"
    await check_shaker_idle(run.shaker)
    run.action = "home idle shaker"
    await home_shaker(run.shaker)
    run.shaker_state = "stopped and homed"
    run.action = "release clamp before loading"
    await release_clamp(run.shaker)
    run.clamp = "released"
    run.action = "confirm shaker loading"
    run.track_plate("UNKNOWN")
    prompt = (
        f"Place the coated, washed 96-well plate from the bench on {run.shaker_name}, "
        "with A1 back-left and lid off. Clear your hands before confirming. "
        "The clamp will close and the shaker will start."
    )
    answer = await ask_operator(prompt, PlatePlaced, timeout=90, description=prompt)
    if not answer.plate_placed:
        raise ValueError("Shaker loading was not confirmed")
    run.operator_answers["plate_placed"] = answer.plate_placed
    run.track_plate(run.shaker_name)
    run.action = "secure shaker clamp"
    run.clamp = "UNKNOWN"
    await secure_clamp(run.shaker)
    run.clamp = "secured"
    run.action = "shake plate"
    run.shaker_state = "shake outcome UNKNOWN"
    await shake_plate(run.shaker, SHAKE_PARAMETERS)
    run.mix_finished = utc_now()
    run.shaker_state = "stopped"
    run.action = "home shaker after timed mix"
    await home_shaker(run.shaker)
    run.shaker_state = "stopped and homed"
    run.action = "release clamp after shake"
    run.clamp = "UNKNOWN"
    await release_clamp(run.shaker)
    run.clamp = "released"
