import json

from unitelabs.sdk import get_logger

from shared.utils.operator_input import OperatorConfirmation, ask_operator

PROMPT_TIMEOUT = 8
WAVELENGTH = 492


async def confirm(prompt: str) -> None:
    answer = await ask_operator(
        prompt, OperatorConfirmation, timeout=PROMPT_TIMEOUT, description=prompt
    )
    if not answer.confirmed:
        raise RuntimeError("Operator did not confirm: " + prompt)


async def cleanup(action, device: str) -> bool:
    try:
        await action(device)
    except Exception:
        get_logger().exception("Cleanup %s failed on %s", action.name, device)
        return False
    return True


def log_result(plate, weighings, spin=None, readings=None, mean=None):
    result = {
        "protocol": "L2",
        "plate": plate,
        "weighings": weighings,
        "spin": spin,
        "wavelength_nm": WAVELENGTH,
        "readings": {} if readings is None else readings,
        "mean": mean,
    }
    get_logger().info("RESULT " + json.dumps(result, allow_nan=False))
