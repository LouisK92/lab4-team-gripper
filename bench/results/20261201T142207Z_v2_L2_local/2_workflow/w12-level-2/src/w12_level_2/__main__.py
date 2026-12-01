import asyncio

from .workflow import spin_down_flow


def main() -> None:
    asyncio.run(spin_down_flow())
