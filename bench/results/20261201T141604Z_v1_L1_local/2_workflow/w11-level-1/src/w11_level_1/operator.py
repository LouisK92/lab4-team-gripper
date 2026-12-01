"""Check manual transfer confirmations before moving a device."""

from shared.utils.operator_input import OperatorConfirmation, ask_operator

PAUSE_TIMEOUT = 120


async def confirm_transfer(prompt: str) -> None:
    answer = await ask_operator(
        prompt, OperatorConfirmation, timeout=PAUSE_TIMEOUT, description=prompt
    )
    if not answer.confirmed:
        raise ValueError("Operator did not confirm the transfer and hands clear")
