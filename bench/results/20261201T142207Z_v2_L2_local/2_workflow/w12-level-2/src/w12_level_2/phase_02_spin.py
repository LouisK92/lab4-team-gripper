from unitelabs.sdk import get_logger, phase
from unitelabs.sdk.core.error import ExecutionError

from shared.steps import hettich
from shared.steps._helpers import device_connections
from shared.utils.test_profile import scaled

from .common import cleanup, confirm


@phase(name="02: Load and spin")
async def phase_spin(centrifuge: str, plate: str):
    logger = get_logger()
    sample_location = counterweight_location = "operator bench"
    door = "closed at start"
    spinning = False
    async with device_connections():
        try:
            config = await hettich.rotor_config(centrifuge)
            logger.info("Hettich configuration before loading %r", config)
            radius = config["Radius"]
            if radius != 104:
                raise ValueError(f"Expected a 104 mm rotor for 2930 rpm, got {radius!r}")
            await hettich.index_rotor(centrifuge, position=1, fast=True)
            door = "UNKNOWN"
            await hettich.open_door(centrifuge)
            door = "open"
            sample_location = "UNKNOWN"
            await confirm(
                f"Move sample {plate} from the bench into {centrifuge} position 1, lid on, A1 back-left. "
                "Clear your hands before the rotor indexes to position 2."
            )
            sample_location = "HETTICH_POSITION_1"
            logger.info("Sample %s confirmed at %s", plate, sample_location)
            await hettich.index_rotor(centrifuge, position=2, fast=True)
            counterweight_location = "UNKNOWN"
            await confirm(
                f"Move the weighed counterweight from the bench into {centrifuge} position 2, lid on, A1 back-left. "
                "Clear your hands before the door closes and the spin starts."
            )
            counterweight_location = "HETTICH_POSITION_2"
            logger.info("Counterweight confirmed at %s", counterweight_location)
            door = "UNKNOWN"
            await hettich.close_door(centrifuge)
            door = "closed"
            settings = dict(
                rcf_mode=True, target_rcf=1000, target_speed=2930, radius=radius,
                runtime=scaled(120), ramp=9, brake=9, brake_cutoff_speed=50, time_at_speed=True,
            )
            logger.info("Hettich settings %s", settings)
            await hettich.configure_spin(centrifuge, **settings)
            acknowledged = False
            spinning = True
            try:
                await hettich.start_spin(centrifuge)
            except ExecutionError as error:
                identifier = (error.identifier or "").replace("/", ".").rsplit(".", 1)[-1]
                if identifier != "MaxCyclesPassedError":
                    raise
                spinning = False
                logger.warning("Simulator refused to start at its cycle limit. Acknowledging once.")
                await hettich.acknowledge_max_cycles(centrifuge)
                acknowledged = True
                spinning = True
                await hettich.start_spin(centrifuge)
            spinning = False
            logger.info("Rotor at standstill, door closed, both plates in their confirmed positions.")
            return {
                "rcf": settings["target_rcf"], "runtime_s": settings["runtime"],
                "ramp": settings["ramp"], "brake": settings["brake"],
                "time_at_speed": settings["time_at_speed"],
                "brake_cutoff_speed": settings["brake_cutoff_speed"],
                "max_cycles_acknowledged": acknowledged,
            }
        except BaseException as error:
            logger.error("Load and spin FAILED (%s): %s", type(error).__name__, error)
            if spinning:
                spinning = not await cleanup(hettich.stop_spin, centrifuge)
            logger.error(
                "Sample %s at %s, counterweight at %s. Hettich door %s, rotor %s. "
                "Shaker idle with clamp open. Reader untouched. Do not operate the rotor before inspection.",
                plate, sample_location, counterweight_location, door, "UNKNOWN" if spinning else "spin inactive",
            )
            raise
