"""Track confirmed plate transfers and instrument states."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from unitelabs.sdk import get_logger


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


@dataclass
class RunState:
    run_id: str
    shaker: str
    reader: str
    started_at: str = field(default_factory=utc_now)
    action: str = "setup"
    barcode: str | None = None
    location: str = "UNKNOWN"
    clamp: str = "unverified"
    shaker_motion: str = "unverified"
    carrier: str = "unverified"
    shake_duration: int | None = None
    history: list[dict[str, str]] = field(default_factory=list)

    def begin(self, action: str) -> None:
        self.action = action
        get_logger().info("%s %s", utc_now(), action)

    def place(self, location: str, evidence: str) -> None:
        self.location = location
        entry = {"at": utc_now(), "location": location, "evidence": evidence}
        self.history.append(entry)
        get_logger().info("Plate %s location: %s", self.barcode or "(barcode pending)", entry)

    def summary(self) -> str:
        return (
            f"Plate {self.barcode or '(barcode pending)'}: {self.location}. "
            f"{self.shaker}: {self.shaker_motion}, clamp {self.clamp}, heater untouched. "
            f"{self.reader}: carrier {self.carrier}. Ended at {utc_now()}"
        )
