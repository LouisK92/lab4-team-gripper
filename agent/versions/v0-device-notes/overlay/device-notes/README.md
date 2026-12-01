# Device notes: commands, order, errors, fixes

One short file per device. Read this page, then only the files of the devices that your protocol uses.
When a local run fails, find the error in the device's file before you change code.

| Device | Display name (build `<N>` from `DEVICE_SET`) | File |
|---|---|---|
| BioShake 3000-T elm (shaker) | `BioShake 3000-T elm - Sim <N>` | [bioshake.md](bioshake.md) |
| Tecan Infinite 200 Pro (reader) | `Infinite 200 Pro - Sim <N>` | [reader.md](reader.md) |
| Hettich SBS 300 Robotic (centrifuge) | `SBS 300 Robotic - Sim <N>` | [hettich.md](hettich.md) |
| Agilent VSpin with Access2 loader (centrifuge) | `Microplate Centrifuge - Sim <N>` | [vspin.md](vspin.md) |
| PreciseFlex 400 on a rail (arm) | `PF400 750 mm, extended reach, on rail - Sim <N>` | [pf400.md](pf400.md) |
| Liconic STX110 (incubator) | `STX110-HCBT - Sim <N>` | [stx110.md](stx110.md) |

Sources, in order of trust for this event:

- **[D]** `DEVICES.md` in this repository: the simulated connectors as they are. This wins.
- **[U]** UniteLabs docs, device pages (`docs.unitelabs.io/devices/...`), read 2026-12-01. They describe newer
  connector and SDK versions, so command names can differ from the simulation. Use them for error meanings.
- **[R]** Real-device research (vendor manuals). Use it for safe states and operator messages, not for
  simulation behaviour.

The docs have no page for the Hettich, the VSpin, or the Liconic. Their notes come from [D] and [R] only.

## Rules for every device

1. **Find the real command names first.** `list((await service.<feature>).actions)` prints them. The docs page
   of the BioShake names `shake_controller.start_shaking_with_runtime` and `elm_controller.lock_elm`; the
   simulated connector has `shaker_controller.start_for_time` and `clamp_controller.secure` [D]. The installed
   connector is right.
2. **Give every parameter.** The SDK raises `ParameterError` for a missing one, also if the connector has a
   default [D].
3. **Connect by service ID after `check_device()`.** Use `Client().get_service(check_device(name))`. The docs
   examples use `AsyncApiClient().get_service_by_name(...)` (SDK 0.24); do not copy that.
4. **A structure comes back as a `dict` with SiLA identifiers as keys** (`"Absorbances"`, `"WellIds"`) [D].
5. **An observable command returns when the device has finished** [D]. Do not add a sleep after it.
6. **Retry only what is safe.** Status reads and `initialize` are safe. Never repeat an arm move, a spin, or a
   liquid step without knowing where the plate is.
7. **On an error, reach a safe state, then stop:** shaker stopped, clamp state known, reader carrier retracted,
   centrifuge at standstill with the door closed, arm at `SAFE`, no plate in transit without a logged location.

## Errors that are not about one device

| You see | It means | Do this |
|---|---|---|
| `ServiceUnavailableException`, status 503, "SiLA server with serverUUID ... is not connected" [U] | The platform has no connection to that connector | No code fix. Stop and report it: an organizer must restart the connector |
| `ParameterError` | A parameter is missing or has the wrong type | Give every parameter. Decimals as `50.0`, not `50`, where the device wants a real number |
| `check_device()` raises | The name is not a device of your set | Build the name from `DEVICE_SET`; never write another set's suffix |
| "Command execution not accepted: ... is already executing" [U] | The same command is still running on the device, perhaps from another run | Wait. Only one run at a time uses the team's devices |
| The run waits and never continues, locally | An operator pause on the local server | Local runs answer pauses through `LOCAL_OPERATOR` (`tools/run_local.sh`); use the helpers in `shared/utils/operator_input.py` |
| A device error right after a connector restart | `initialize` is missing (VSpin, STX110) or the arm is not homed | See the device's file |

## The start state of a scored run

Connectors restarted, no device in error, clamps open, doors closed, reader carrier retracted, Hettich at 4 °C
and at 9,990 of 10,000 cycles, arm homed with an empty gripper at `SAFE` of `IN_1`, incubator not initialized
(JUDGING.md, "The scored run"). Your workflow must work from this state without help, so it must not depend on
what an earlier local run left behind.
