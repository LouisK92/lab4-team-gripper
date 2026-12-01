from datetime import UTC, datetime


def plate_move(plate: str, source: str, destination: str) -> dict[str, str]:
    return {
        "plate": plate,
        "from": source,
        "to": destination,
        "at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    }
