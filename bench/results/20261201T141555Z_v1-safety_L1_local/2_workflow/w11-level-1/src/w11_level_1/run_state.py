from datetime import UTC, datetime

from shared.devices import DEVICE_SETS, current_device_set

SHAKE_PARAMETERS = {"speed": 500, "acceleration": 5, "duration": 60}
WELLS = [f"{row}{column}" for row in "ABCDEFGH" for column in range(1, 13)]
READ_PARAMETERS = {
    "wavelength": 492,
    "reference_wavelength": 0,
    "bandwidth": 10,
    "flashes": 10,
    "settle_time": 0,
    "plate_layout": "96",
    "wells": WELLS,
}
PAUSE_TIMEOUT = 90


def utc_now() -> datetime:
    return datetime.now(UTC)


class RunState:
    def __init__(self) -> None:
        suffix = DEVICE_SETS[current_device_set()]
        self.shaker = f"BioShake 3000-T elm - {suffix}"
        self.reader = f"Infinite 200 Pro - {suffix}"
        self.started = utc_now()
        self.barcode = None
        self.location = "UNKNOWN"
        self.clamp = "unknown"
        self.shaker_motion = "unknown"
        self.carrier = "unknown"
        self.operation = "setup"
        self.shake_stopped = None
        self.operator_answers = {}
        self.history = []

    def locate(self, location: str) -> None:
        self.location = location
        self.history.append({"at": utc_now().isoformat(), "location": location})

    def status(self) -> str:
        return (
            f"Plate {self.barcode or '(barcode pending)'} location {self.location}. "
            f"{self.shaker} motion {self.shaker_motion}, clamp {self.clamp}, heater untouched. "
            f"{self.reader} carrier {self.carrier}."
        )
