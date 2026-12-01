# Agilent VSpin with Access2 loader (centrifuge)

Display name `Microplate Centrifuge - Sim <N>`. Connector `agilent-microplate-centrifuge` [D]. The UniteLabs
docs have no page for this device: all facts are [D] or [R].

## Commands [D]

| Command | Parameters |
|---|---|
| `device_service.initialize(skip_autoloader)` | give `False` |
| `autoloader_controller.load(bucket_number)`, `unload(bucket_number)` | 1 or 2 |
| `centrifuge_controller.start(speed, duration, acceleration, deceleration)` | rpm 1 to 1,875; s; 0 to 1; 0 to 1 |
| `centrifuge_controller.home()`, `stop()`, `open(bucket_number)` | as named |

Defaults: `acceleration=0.8`, `deceleration=0.8`. Speed for a force at radius 100 mm:
250 × g → 1495 rpm, 300 × g → 1638 rpm. The simulation's maximum of 1,875 rpm is about 393 × g.

## Order

1. `device_service.initialize(skip_autoloader=False)` once at the start of the run. A second call does no harm.
2. Plate on the loader stage (`VSPIN_LOADER`), arm clear.
3. `autoloader_controller.load(bucket_number=1)`: the loader turns the rotor, opens the door, puts the plate in
   the bucket, and closes the door. There is no separate door or stage command.
4. Counterweight in the other bucket, the same way with `bucket_number=2`.
5. `centrifuge_controller.start(...)`: locks the door, spins, homes the rotor again.
6. `autoloader_controller.unload(bucket_number=1)`, take the plate from the stage, then bucket 2.

One plate on the stage at a time: empty the stage before the next `unload`.

## Errors

| You see | It means | Do this |
|---|---|---|
| `NotInitializedError` [D] | The connector restarted and `initialize` did not run | `initialize(skip_autoloader=False)`, then repeat the command once |
| `NotInHomeError` [D] | The rotor is not homed | `centrifuge_controller.home()`, then repeat once |
| A division by zero, or the spin fails at once | `acceleration` or `deceleration` is 0. It passes the validation, but the spin divides by it | Give values above 0, for example 0.8 |
| The speed is refused | Above 1,875 rpm | Convert the protocol's × g to rpm and check it against 1,875 before the start. If it is too high, say so; do not lower it silently |
| `NoPlateOnStageError`, `NoPlateInCentrifugeError` [D] | A plate is missing where the loader expects one (real device) | Stop. Do not repeat the arm move blindly |
| `BucketPositionNotCalibratedError` [D] | The bucket position is not taught | Stop the run. Operator |

## Timing in the simulation [D]

`initialize` 3.7 s, `load` 14 s, `unload` 10 s. A spin takes the ramp time plus `duration`; the deceleration is
instant. Ramp time is `(speed / 60 × 8,000) / (12,903.2 × acceleration)` s: 19.4 s at 1,875 rpm and
acceleration 1. A 30 s spin at 1,000 rpm took 47 s.

## Simulation quirks [D]

- The plate sensor always reports a plate, so `load` and `unload` never fail for a missing plate. Your workflow
  must track where each plate is.
- Imbalance is not simulated. Still load a counterweight: the protocol checks ask for it.

## Plate locations for a `history`

The arm puts the plate on `VSPIN_LOADER`; the loader moves it to `VSPIN_BUCKET_1` or `VSPIN_BUCKET_2`.
That is 2 entries per direction [D].

## Safe state

Rotor at standstill and homed, door closed, stage empty, every plate's bucket logged.

## Real device only [R]

Not above 1,500 rpm unless the unit is bolted down. Buckets balanced within 10 g.
