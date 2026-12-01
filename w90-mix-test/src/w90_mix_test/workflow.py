"""
Workflow 90: Mix Test (learning example, not a level)

Protocol (as a human would write it):
  1. Mix the plate on the shaker for 20 s at 500 rpm.
  2. Read wells A1 and A12 at 492 nm.

What the protocol leaves out (from DEVICES.md), and this code adds:
  - secure the BioShake clamp before shaking, release it after (also on error)
  - retract the reader carrier before the read
  - use the exact read parameters the simulated filter accepts (492 nm, 10 nm bandwidth, ...)
"""

from unitelabs.sdk import get_logger, workflow

from .phase_01_mix import phase_mix
from .phase_02_read import phase_read


@workflow(name="Mix Test")
async def mix_test(
    speed_rpm: int = 500,
    duration_s: int = 20,
    secure_clamp: bool = True,
    read: bool = True,
) -> None:
    """
    Mix, then optionally read 2 wells.

    Args:
      speed_rpm: shaker speed (sim accepts 100 to 2500).
      duration_s: shake time in seconds (real time).
      secure_clamp: set False on purpose to see the device refuse (LabwareNotSecured).
      read: also read wells A1 and A12 on the reader.
    """

    logger = get_logger()
    logger.info(f"Mix Test: {speed_rpm} rpm for {duration_s} s, secure_clamp={secure_clamp}, read={read}")

    await phase_mix(speed_rpm=speed_rpm, duration_s=duration_s, secure_clamp=secure_clamp)
    if read:
        await phase_read(wells=["A1", "A12"])
