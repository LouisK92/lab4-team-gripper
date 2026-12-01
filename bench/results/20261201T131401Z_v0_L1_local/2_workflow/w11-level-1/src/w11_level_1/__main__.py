import asyncio

from .workflow import wash_check_flow


def main() -> None:
    """Run the Level 1 wash check."""
    asyncio.run(wash_check_flow())


if __name__ == "__main__":
    main()
