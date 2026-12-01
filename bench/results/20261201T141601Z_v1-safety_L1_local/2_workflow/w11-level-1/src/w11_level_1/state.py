"""Device state and plate provenance for a single wash check."""

from datetime import UTC, datetime

from shared.devices import current_device_set


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


class WashCheck:
    def __init__(self) -> None:
        suffix = current_device_set().split("-")[1]
        self.shaker_name = f"BioShake 3000-T elm - Sim {suffix}"
        self.reader_name = f"Infinite 200 Pro - Sim {suffix}"
        self.shaker = None
        self.reader = None
        self.shaker_client = None
        self.reader_client = None
        self.started = utc_now()
        self.mix_finished = None
        self.clamp = "UNKNOWN"
        self.shaker_state = "UNKNOWN"
        self.carrier = "UNKNOWN"
        self.read_state = "idle"
        self.action = "initialization"
        self.location = "operator"
        self.barcode = None
        self.history = [{"time": self.started, "location": self.location}]
        self.operator_answers = {}

    def track_plate(self, location: str) -> None:
        self.location = location
        self.history.append({"time": utc_now(), "location": location})

    def status(self) -> str:
        return (
            f"Plate {self.barcode or '(barcode pending)'} location={self.location}. "
            f"{self.shaker_name}: {self.shaker_state}, clamp {self.clamp}, heater unused. "
            f"{self.reader_name}: carrier {self.carrier}, read {self.read_state}."
        )
