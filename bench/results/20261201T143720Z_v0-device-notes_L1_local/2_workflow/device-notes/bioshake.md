# BioShake 3000-T elm (shaker)

Display name `BioShake 3000-T elm - Sim <N>`. Features: `shaker_controller`, `clamp_controller`,
`device_state_provider`, `configuration_service` [D].

## Commands [D]

| Command | Parameters |
|---|---|
| `clamp_controller.secure()`, `release()` | none |
| `shaker_controller.start_for_time(speed, acceleration, duration)` | rpm, s, s (1 to 999,999). Returns after the shake |
| `shaker_controller.start(speed, acceleration)` | runs until `stop()` |
| `shaker_controller.stop()`, `home()`, `emergency_stop()` | none |
| `configuration_service.leave_eco_mode()` | none |

Simulation limits: speed 100 to 2,500 rpm, acceleration 1 to 10 s. The shake takes `duration` in real time.

## Order

1. Plate on the shaker (operator or arm; arm clear of the nest).
2. `secure()`.
3. `start_for_time(...)`. Prefer it over `start`/`stop`: the device stops itself.
4. `release()`, also when the shake failed (`try/finally`), so the plate can be taken off.

## Errors

| You see | It means | Do this |
|---|---|---|
| `LabwareNotSecured` [D] | Shake started with the clamp open | `secure()` first |
| `EcoModeActive` [D][U] | ECO mode: the device rejects every command | `configuration_service.leave_eco_mode()`, then repeat the command once |
| `DeviceStateException` [D] | The shaker is not idle (a shake is running) | Wait for the running shake, or `stop()`, then start |
| `ReleaseBlocked` [U] | The clamp cannot release while the shaker moves | `stop()` (waits for home), then `release()` |
| `ElmAlreadyLocked` / `ElmAlreadyUnlocked` [U] | The clamp is already in that state | Nothing: treat as success |
| `ShakerError` code 103 [U] | Not initialised after power-on (real device) | Operator: power-cycle and reset. Stop the run |
| `OverheatError` [U] | Over-temperature protection | Stop the run. Operator lets it cool |
| A speed outside the limits is refused | Simulation accepts 100 to 2,500 rpm | Validate the protocol's speed before the start and say which limit failed |

## Simulation quirks [D]

- The clamp does not sense a plate, and the simulation reports no device errors.
- The acceleration is not simulated, but the parameter is required.
- The device also heats. No level uses the temperature: leave it off.

## Safe state

Not shaking, clamp released so the plate can be removed (or secured, if the workflow says a plate stays). After
`emergency_stop()` the real shaker is not at home: call `home()` before the clamp or the arm moves [U][R].

## Real device only [R]

Real range is 200 to 3,000 rpm. Protocol speeds of 500 to 800 rpm may be below the mixing threshold for
100 to 200 µL: say so in the log, do not change the protocol.
