"""Track confirmed plate transfers and device states during the run."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

SHAKE = {"speed": 500, "acceleration": 5, "duration": 60}
WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]
READ = {
    "wavelength": 492,
    "reference_wavelength": 0,
    "bandwidth": 10,
    "flashes": 10,
    "settle_time": 0,
    "plate_layout": "96",
    "wells": WELLS,
}
PAUSE_TIMEOUT = 120


def now():
    return datetime.now(UTC)


@dataclass
class RunState:
    shaker: str
    reader: str
    started: datetime = field(default_factory=now)
    stopped: datetime | None = None
    location: str = "bench"
    carrier: str = "UNKNOWN"
    clamp: str = "UNKNOWN"
    shaker_state: str = "UNKNOWN"
    read_state: str = "idle"
    action: str = "setup"
    operator_at_reader: bool = False
    barcode: str | None = None
    history: list = field(default_factory=list)
    answers: dict = field(default_factory=dict)

    def record(self, location):
        self.location = location
        self.history.append({"location": location, "at": now().isoformat()})

    def status(self):
        return (
            f"Plate {self.barcode or '(barcode pending)'} at {self.location}. "
            f"{self.shaker}: {self.shaker_state}, clamp {self.clamp}, heater unused. "
            f"{self.reader}: carrier {self.carrier}, read {self.read_state}."
        )
