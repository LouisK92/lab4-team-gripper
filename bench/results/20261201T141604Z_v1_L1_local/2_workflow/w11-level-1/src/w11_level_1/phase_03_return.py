"""Return the measured plate to the operator."""

from unitelabs.sdk import get_logger, phase

from shared.steps.reader import extend_carrier, retract_carrier

from .operator import confirm_transfer


@phase(name="03: Return plate")
async def phase_return(reader: str, barcode: str) -> None:
    logger = get_logger()
    location = reader
    carrier = "UNKNOWN"
    action = "extend carrier for unloading"
    try:
        await extend_carrier(reader)
        carrier = "extended"
        action = "confirm plate removal"
        location = "UNKNOWN"
        await confirm_transfer(
            f"Lift the lid-off plate {barcode} from the extended carrier of {reader} and keep it. "
            "Keep A1 back-left until lifted. Confirm the carrier is empty and hands are clear. "
            "The carrier will retract."
        )
        location = "operator"
        carrier = "UNKNOWN"
        action = "retract empty carrier"
        await retract_carrier(reader)
    except BaseException as error:
        logger.error("Run FAILED during %s: %s: %s", action, type(error).__name__, error)
        logger.error(
            "Run FAILED. Plate %r location: %s. Reader carrier: %s. Shaker idle with clamp open. "
            "Keep hands clear and verify plate and carrier before recovery.",
            barcode, location, carrier,
        )
        raise
    logger.info(
        "Plate %s returned to operator. Reader empty, carrier retracted. Shaker idle with clamp open.", barcode
    )
