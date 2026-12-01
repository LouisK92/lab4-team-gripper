"""
Console entrypoint for local runs.

  uv run --env-file "$PWD/.env" --directory w90-mix-test workflow [--speed 500] [--duration 20] [--no-read] [--skip-clamp]
"""

import argparse
import asyncio

from .workflow import mix_test


def main() -> None:
    parser = argparse.ArgumentParser(description="Run w90-mix-test locally against the devices of DEVICE_SET.")
    parser.add_argument("--speed", type=int, default=500, help="rpm (default: %(default)s)")
    parser.add_argument("--duration", type=int, default=20, help="seconds (default: %(default)s)")
    parser.add_argument("--no-read", action="store_true", help="skip the reader phase")
    parser.add_argument("--skip-clamp", action="store_true", help="do NOT secure the clamp, to see the device error")
    args = parser.parse_args()
    asyncio.run(
        mix_test(
            speed_rpm=args.speed,
            duration_s=args.duration,
            secure_clamp=not args.skip_clamp,
            read=not args.no_read,
        )
    )


if __name__ == "__main__":
    main()
