"""Scale pure waiting times in LOCAL test runs (team-gripper). See test-profiles.toml at the repo root.

    from shared.utils.test_profile import scaled

    await shaker.shaker_controller.start_for_time(speed=500, acceleration=5, duration=scaled(60))

`tools/run_local.sh --profile fast` sets TEST_TIME_SCALE (and TEST_MIN_SECONDS). Without it (every deployed
run, and every local run with profile "real") `scaled(60)` returns 60. When it scales, it logs the change, so
the log shows that the run was not at protocol timing.
"""

import os

from unitelabs.sdk import get_logger


def scaled(seconds: int | float) -> int | float:
    """`seconds` times TEST_TIME_SCALE (at least TEST_MIN_SECONDS); unchanged when no test profile is set."""

    scale = os.environ.get("TEST_TIME_SCALE")
    if scale is None or float(scale) == 1.0:
        return seconds
    minimum = float(os.environ.get("TEST_MIN_SECONDS", "1"))
    value = max(minimum, seconds * float(scale))
    value = round(value) if isinstance(seconds, int) else value
    get_logger().warning(
        f"TEST PROFILE {os.environ.get('TEST_PROFILE', '?')}: {seconds} s -> {value} s (not protocol timing)"
    )
    return value
