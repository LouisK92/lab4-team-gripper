# Lab 4 automation playbook

The short version of AGENTS.md, DEVICES.md, CHALLENGE.md and JUDGING.md, plus what we learned. Where this file
and DEVICES.md disagree, DEVICES.md wins. Read this first; open the long files only for a detail you need.

## 1. The shape of every workflow

```
w1N-level-N/
  pyproject.toml          copy w01-hello-world; name, display_name = "Level N", entrypoint workflow.py:<name>_flow
  src/w1N_level_N/
    __init__.py  __main__.py  workflow.py  phase_01_<name>.py  phase_02_<name>.py ...
shared/src/shared/steps/<device>/__init__.py  _steps.py  _helpers.py     reusable, one folder per device type
```

- `@workflow` calls phases only. `@phase` calls steps and holds every operator pause. `@step` = one device action,
  `cache_policy=NONE`, calls a helper. Helpers (plain `async def`) call `check_device()` then the SDK.
- Device names: `f"<type name> - Sim {current_device_set().split('-')[1]}"`. Never a literal set number.
- Every parameter of an SDK command must be given (the SDK raises `ParameterError` for a missing one).
- No `retries=` on decorators (TypeError in SDK 0.23). No `try/except` that hides an error: use `try/finally`
  for cleanup and let the error propagate.
- Waits that are pure protocol time (shake, spin runtime, incubation, gaps between reads): write
  `scaled(seconds)` from `shared.utils.test_profile`. It returns the real value in every deployed run.

## 2. Operator steps

- `operator_confirm("...")` for an action; `ask_operator("...", Form)` for data. Both from
  `shared.utils.operator_input`, only inside a phase.
- A form has exactly the fields the protocol names under "Operator inputs", with those names. No other
  required text or number field: the scored run's scripted operator leaves it empty and the run times out.
  The scripted operator turns every yes/no field on except `completed`.
- Prompt text: which plate, from which device, to which device, orientation (A1 back left) when it matters.
  Example: "Move plate <barcode> from the BioShake 3000-T elm to the extended carrier of the Infinite 200 Pro,
  A1 at the back left, then confirm."
- When the operator's answer decides the next step (weights, lid, spill), branch on it in the phase, and log
  the decision.
- Local runs answer prompts automatically (`LOCAL_OPERATOR=auto`), like the scripted operator.

## 3. The RESULT line

- One log line: `logger.info("RESULT " + json.dumps(result))`, at the end, keys exactly as in the protocol.
- Every value computed from the data the devices returned in this run. No rounding. Readings: `{"A1": od, ...}`.
- `plate` = the barcode the operator entered (levels 1 to 6).
- Times: ISO 8601 UTC (`2026-12-01T13:02:11Z`).

## 4. Start state of a scored run (JUDGING.md)

Connectors restarted, no errors. Clamps open, doors closed, reader carrier retracted. Hettich at 9,990 of
10,000 cycles and 4 °C. Arm homed, gripper empty, at `SAFE` of `IN_1`. Incubator NOT initialized, plate tokens
in `C1_L1`, `C1_L2`, `C3_L5`. Plates where the protocol says. Time limits: levels 1 to 5: 10 min, 6: 40 min,
7: 60 min, 8: 20 min.

## 5. Devices: the steps a protocol leaves out

### Infinite 200 Pro (reader) `Infinite 200 Pro - Sim N`
- Load: `carrier_controller.extend()` → operator/arm places plate → `retract()` → read.
- Read: `measurement_controller.read_absorbance(wavelength=492, reference_wavelength=0, bandwidth=10, flashes=10,
  settle_time=0, plate_layout="96", wells=[all 96 names, or the subset])` → dict `WellIds`, `Absorbances`.
  Other wavelengths raise `NoAbsorbanceFilterInstalledError`.
- Unload: `extend()` → plate removed → `retract()`. End state: carrier retracted, reader empty.

### BioShake 3000-T elm (shaker) `BioShake 3000-T elm - Sim N`
- `clamp_controller.secure()` → `shaker_controller.start_for_time(speed=rpm, acceleration=5, duration=s)`
  (returns when done) → `clamp_controller.release()` in a `finally`.
- Errors: `LabwareNotSecured` (no clamp), `DeviceStateException` (not idle), `EcoModeActive`
  (`configuration_service.leave_eco_mode()`). Speed 100 to 2,500 rpm in sim (real device: 200 to 3,000).
- Leave temperature off. End state: idle, clamp open.

### Hettich SBS 300 Robotic (centrifuge, 2 positions) `SBS 300 Robotic - Sim N`
- Load each position: `rotor_movement_controller.move_to(position=1|2, fast=True)` → `door_controller.open()`
  → plate in → (next position) → `door_controller.close()`.
- A counterweight in the opposite position, always (balance ≤ 2 g by protocol; sim does not check).
- `centrifuge_controller.update(rcf_mode=True, target_rcf=g, target_speed=rpm_for_g, radius=<from get_config()>,
  runtime=s (never 0 = continuous), ramp=9, brake=9, brake_cutoff_speed=50, time_at_speed=True|per protocol)`
  then `centrifuge_controller.start()` (returns at standstill). At 104 mm: 300 g → 1600 rpm, 1000 g → 2930 rpm.
- `MaxCyclesPassedError` will happen (starts at 9,990, fails after 10 runs): handle it in the phase:
  `error_controller.acknowledge_max_cycles()` and start again, and log it. (Real device: a service limit,
  tell the operator.)
- Door opens only at standstill. Temperature: `temperature_controller.update(target=37.0)`, follow
  `subscribe_current()` until reached. Ramp/brake level 9 take 60 s each in sim.
- End state: rotor still, door closed, plates out.

### Agilent VSpin + Access2 loader `Microplate Centrifuge - Sim N`
- `device_service.initialize(skip_autoloader=False)` once (else `NotInitializedError`).
- Plate on the loader stage (arm) → `autoloader_controller.load(bucket_number=1|2)`; counterweight in the other.
- `centrifuge_controller.start(speed=rpm ≤ 1875, duration=s, acceleration=0.8, deceleration=0.8)`. Never 0
  for acceleration/deceleration (division by zero). Real device: keep ≤ 1,500 rpm unless bolted down.
- `autoloader_controller.unload(bucket_number=n)` → plate on the stage. End state: buckets empty, door closed.

### Liconic STX110 (incubator) `STX110-HCBT - Sim N`
- `initialization_controller.initialize()` first in every run (start state: not initialized).
- `plate_storage_controller.unload(cassette, level)` (slot → transfer station), `load(cassette, level)`
  (transfer station → slot). Call `shared.utils.stx_sim.sync_for(...)` right before each unload/load.
- The arm only picks and places at the transfer station. Track which slot holds which plate yourself.

### PreciseFlex 400 on rail (arm) `PF400 750 mm, extended reach, on rail - Sim N`
- `movement_controller.home()` at the start of a run, only with an empty gripper.
- Teach points from the platform: `Client().list_teach_points(device_id)`; device_id from `list_devices`
  (match the service ID in `server_uuids`). Move with
  `joint_movement_controller.move_to_with_rail(**teach_point.joints, profile=...)`.
- Every pick or place: `SAFE → TRANSITION → APPROACH → NEST`, `gripper_controller.grab(width=124.0, speed=50.0,
  force=10.0)` or `release(width=133.0, speed=50.0)`, then `APPROACH → TRANSITION → SAFE`. Decimals, not ints.
- Never change or delete teach points. Add your own only as `<TEAM_NAME>/<name>`.
- Keep a plate-location map (plate → station) and update it only after a move completed. End: arm at a SAFE
  point, gripper empty.

## 6. Safe state on error

Each phase leaves its devices safe if it fails: shaker stopped and clamp open, reader carrier retracted (no plate
trapped half out), centrifuge stopped with door closed, arm at SAFE. Use `try/finally` in the phase or step and
re-raise. Log what state each plate is in.

## 7. Before you say "done"

1. `uv sync --directory <wf>`; `tools/run_local.sh <wf>` completes (exit code 0) and logs one RESULT line.
2. Read the log: every device step the protocol needs, in the right order; operator prompts clear.
3. Recompute one RESULT value by hand from the logged readings.
4. RESULT keys = protocol keys; form fields = protocol "Operator inputs".
5. End state per section 5.
6. `uv run scripts/check.py`: everything ok except "SUBMISSION.md exists".
