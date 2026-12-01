"""Release transport resources after the final device command."""

from shared.steps.bioshake import close_bioshake
from shared.steps.tecan import close_tecan
from unitelabs.sdk import get_logger, phase

from .state import WashCheck


@phase(name="05: Close device connections")
async def phase_close(run: WashCheck) -> None:
    for close, client in (
        (close_bioshake, run.shaker_client),
        (close_tecan, run.reader_client),
    ):
        if client is not None:
            try:
                await close(client)
            except Exception:
                get_logger().exception("Device connection cleanup failed")
