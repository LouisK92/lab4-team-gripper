# Hettich SBS 300 Robotic (centrifuge)

Display name `SBS 300 Robotic - Sim <N>`. Simulated model `SBS_300_R`: 2 positions, radius 104 mm, maximum
6,300 rpm and 4,615 × g [D]. The UniteLabs docs have no page for this device: all facts are [D] or [R].

## Commands [D]

| Command | Parameters |
|---|---|
| `door_controller.open()`, `close()` | none; about 10 s each |
| `rotor_movement_controller.move_to(position, fast)` | `position` 1 or 2, `fast` bool; about 4 s |
| `centrifuge_controller.update(...)` | see below |
| `centrifuge_controller.start()` | none; returns at standstill |
| `centrifuge_controller.stop()`, `get_config()` | none |
| `temperature_controller.update(target)` | °C in half-degree steps, up to 40 |
| `temperature_controller.subscribe_current()` | stream of the actual temperature |
| `error_controller.acknowledge_max_cycles()` | none |

`update` needs all of: `rcf_mode`, `target_rcf`, `target_speed`, `radius`, `runtime`, `ramp`, `brake`,
`brake_cutoff_speed`, `time_at_speed`.

Fast and safe defaults for a spin at a given × g:

| Parameter | Value |
|---|---|
| `rcf_mode` | `True` |
| `target_rcf` | the protocol's × g |
| `target_speed` | the rpm for that force at 104 mm: 300 × g → 1600, 500 × g → 2070, 1,000 × g → 2930 |
| `radius` | the value from `get_config()` (104) |
| `runtime` | the protocol's seconds; never 0 (0 is continuous) |
| `ramp`, `brake` | 9, 9 (the fastest; each still takes 60 s in the simulation) |
| `brake_cutoff_speed` | 50 |
| `time_at_speed` | `True` if the protocol means time at force |

RCF = `1.118e-6 × radius_mm × rpm²`.

## Order

1. `move_to(position=1, fast=True)`, then `door_controller.open()`. Load the plate into the position at the door.
2. `move_to(position=2, fast=True)` and load the counterweight. `move_to` works with the door open.
3. `door_controller.close()`.
4. `update(...)`, then `start()`. It returns at standstill.
5. `move_to(position=1, fast=True)`, `open()`, unload, the same for position 2, `close()`.

`move_to` before the door also ends positioning mode, which a run needs.

## Errors

| You see | It means | Do this |
|---|---|---|
| `DoorOpenError` [D] | `start` with the door open | `door_controller.close()`, then `start()` |
| `RunInProgressError` [D] | A run is active | Wait for standstill. Do not start again |
| `NoRotorError` [D] | No rotor recognised | Stop the run. Operator |
| `MaxCyclesPassedError` [D] | The cycle counter reached 10,000. It starts at 9,990, so the 11th run fails | `error_controller.acknowledge_max_cycles()`, log it as a warning, then `start()` once more |
| The door does not open | The rotor is not at standstill | Wait for `start()` to return; do not open during a run |
| The spin takes minutes longer than the runtime | Ramp and brake take 60 s each at level 9; below the cutoff the rotor slows by only 2 rpm/s | Use ramp 9, brake 9, cutoff 50. Never brake 0 (about 100 minutes) |
| Time at force is 0 s | `time_at_speed=False` counts the ramp as runtime | Set `time_at_speed=True`, or add the ramp time to the runtime |

## Timing in the simulation [D]

120 s runtime at 1,000 × g, ramp 9, brake 9, cutoff 50: 205 s from start to standstill with
`time_at_speed=False` (60 s at force), 265 s with `True` (120 s at force). Door travel is extra.
Temperature moves about 1 °C/s at first and slower near the target: 4 °C to 36.5 °C takes more than 1 minute.
To wait for a temperature, read the stream with `async with stream as sub:` and stop at the target.

## Simulation quirks [D]

- Imbalance is not simulated. Still put a counterweight in the opposite position: the protocol checks ask for it.
- The cycle counter persists until the connector restarts. A scored run starts at 9,990 again.

## Safe state

Standstill, door closed, every plate's position logged (`HETTICH_POSITION_1` or `_2`).

## Real device only [R]

The cycle counter is a service-life limit: on a real device a person decides, not the workflow. Say so in the
log when you acknowledge it. Imbalance tolerance is 50 g; keep the protocol's stricter rule.
