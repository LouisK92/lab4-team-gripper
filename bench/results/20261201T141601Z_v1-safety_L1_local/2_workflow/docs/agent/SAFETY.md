# SAFETY knowledge base for workflow generation

For the agent that turns a human protocol into a UniteLabs SDK workflow, and for the reviewer that checks it.
Every rule can be checked by reading the Python code. **[sim]** = the simulation enforces or scores it.
**[real device]** = only matters on hardware; follow it anyway, it is part of "trust on real devices".
Device facts come from `DEVICES.md` and `docs/device-research/*.md`; read those for parameters and error lists.

## 1. Universal rules (every workflow)

### 1.1 Safe state per device (where every device must be at the end, on success AND on failure)

| Device | Safe end state |
|---|---|
| Tecan Infinite 200 Pro | carrier **retracted**; no read running; plate inside only if the log says so |
| BioShake 3000-T elm | not shaking (stopped, homed); clamp state known and logged; heater off |
| Hettich SBS 300 | rotor at standstill; **door closed**; plate positions logged |
| Agilent VSpin + Access2 | rotor at standstill and homed; door closed; **loader stage empty** |
| Liconic STX110 | initialized; transfer station empty (plate loaded back into its slot); no handling running |
| PF400 arm + rail | at a `SAFE_…` teach point (folded); **gripper empty**; never stopped inside a nest area |

### 1.2 Error paths (UniteLabs "basic error handling": clean up to a safe state, then let a human decide)

1. Catch the device error once, around the whole run: `except Exception as e:`.
2. **First** line in the handler: `logger.error(...)` with the original error type and message, and what step ran.
3. Keep the original error: cleanup runs in its own guard; a cleanup error is logged, never raised in place of
   the original. End with a bare `raise` (or `raise X(...) from e`), never `from None`, never swallow.
4. Cleanup only does moves that are safe in an **unknown** state (stop shaker, retract carrier if no hand/arm is
   in it, close a door at standstill). It never re-runs a motion whose outcome is unknown, never homes the arm.
5. Log RESULT and raw readings **as soon as they exist**, before unload/cleanup, so a cleanup failure cannot lose them.
6. The failure prompt differs from the success prompt: it says the run FAILED, the error, and what not to do.
7. Every final message (success or failure) lists **where every plate is** (station or `UNKNOWN`) and each
   device's state (e.g. "carrier extended, plate on it", "plate held in gripper at rail −110 mm").
8. No blind retries of motions. Only idempotent calls (`initialize`, state reads, `home` of a rotor) may be retried once.

### 1.3 Operator pauses (`shared.utils.operator_input.ask_operator` / `operator_confirm`)

1. Pass `timeout=` explicitly; the default is 3600 s, but a scored run has a 10 min budget. Each pause ≤ 300 s,
   and the sum of pause timeouts + device time fits the run budget.
2. Pass `description=` (Markdown) on every form: the platform shows only the form, not the log message.
3. A prompt names: which plate, **from** where, **to** where, orientation (A1 back-left), lid on/off, and what
   moves next ("hands clear: the clamp closes / the carrier retracts when you submit").
4. Form fields: only the fields the protocol names (e.g. `barcode`). No extra required text/Literal field — the
   scored operator leaves it empty and the run hangs.
5. Yes/no fields: the scored operator switches **all** of them ON. So name them positively (`plate_placed`,
   `ready`), read them (`if not answer.plate_placed: raise ...`), and never use negative names (`problem`, `abort`,
   `skip`, `not_ok`) that would abort every run.
6. Never move a device right after a pause unless that prompt warned about the motion.
7. On pause timeout: the plate may be half-placed. Do **not** retract/close/clamp automatically; log, put
   "carrier still extended, check for a plate" in the error, and stop.

### 1.4 No hard-coded data

- Barcodes, readings, plate presence and results come only from a device reply or an operator answer.
- Literals allowed: protocol parameters (speed, duration, wavelength, RCF, slot), documented defaults
  from `DEVICES.md`, device display names built from `current_device_set()` (never `"- Sim 1"` literals).
- No fabricated fallback values (`barcode or "UNKNOWN-001"`, `readings = [0.0]*96`) that make a run look OK.

### 1.5 Result validation and provenance (ALCOA+: attributable, legible, contemporaneous, original, accurate; + complete, consistent, enduring, available)

- Validate before deciding pass/fail: count (96 wells, `WellIds` matches the requested wells), every value
  finite (no NaN/inf, real `OVER` → `None` + flag), range 0 ≤ OD ≤ 4, results keyed by `WellIds`, not by index.
- Plausibility: an empty carrier reads like a blank; a blank-check `passed: true` needs evidence a plate was
  there (operator confirmation + barcode). Flag sim artefacts (identical values per column) and thresholds below
  instrument noise (0.005 OD < ±10 mOD real accuracy) in the result, do not hide them.
- RESULT is valid JSON (NaN is not JSON). It contains: run id, start/end UTC timestamps, device display names,
  all read/shake/spin parameters, barcode, operator answers, raw values, derived values, flags, plate history.
- Timestamps at each step (e.g. stop→read interval). Raw data is logged unmodified; derived data separately.

## 2. Per device

### Tecan Infinite 200 Pro (reader)
- Pre: plate lid off (≤ 23 mm with lid) **[real device]**; A1 top-left on the carrier; plate definition matches.
- Order: `extend()` → place (operator or arm, arm back at APPROACH or further) → `retract()` → `read_absorbance`
  (all params given; sim: 492/0/10/10/0/"96"; real: 25 flashes) → validate+log → `extend()` → remove → `retract()`.
- Errors: `NoAbsorbanceFilterInstalledError` = bug (wrong wavelength), stop. Read error: plate may be inside, data
  partial: log, no retry, ask operator. Real: 32 "MTP in Out-Position", 11 lid open, 42 locked (reboot only).
- Never retract while a hand or the gripper may be on the carrier (after a pause timeout, or arm not clear).
- End: retracted. Real device: read promptly after acid stop; log the stop→read time.

### QInstruments BioShake 3000-T elm (shaker)
- Pre: not in ECO mode (`leave_eco_mode`, then confirm state); idle; **`release()` before a plate is placed**
  (real clamps can be locked after power-on) **[real device]**.
- Order: `release()` → place → `secure()` → `start_for_time(speed, acceleration, duration)` → `release()` → pick.
- Speeds: sim 100–2500 rpm; real 200–3000 and lower by load mass; protocol 500–800 rpm is spill-safe. Accel 1–10 s.
- Errors: `LabwareNotSecured` = missing `secure()` (bug). `DeviceStateException` / `EcoModeActive` = state not
  ready. Real: device errors need reset (~30 s), human.
- The clamp moves only at home **[real device]**: after a failed or cancelled shake, `stop()` then `home()` before
  `release()`; never `finally: release()` straight after a failure. `emergency_stop()` leaves it unhomed.
- End: stopped, homed, clamp state logged; heater untouched (off).

### Hettich SBS 300 Robotic (centrifuge)
- Pre: `radius` from `get_config()`; counterweight in the other position (≤ 2 g protocol, real 50 g tolerance).
- Order: `move_to(n)` → `door.open()` → place plate → `move_to(other)` → place counterweight → `door.close()` →
  `update(...)` → `start()` (returns at standstill) → `move_to(n)` → open → unload both → **close**.
- Params: `runtime` > 0 (0 = continuous), ramp/brake 9/9 for aqueous spin-downs, `brake_cutoff_speed=50`,
  `target_speed` ≥ cutoff and consistent with `target_rcf` (300 × g → 1600 rpm); ≤ 1,000 × g for ELISA plates.
- Errors: `DoorOpenError` (bug: close first), `RunInProgressError` (wait/stop), `NoRotorError` (human).
  `MaxCyclesPassedError`: sim may call `acknowledge_max_cycles()` and must log it; **real device: never
  acknowledge, rotor service life is a human decision**. Real IMBALANCE / POS-ERROR / ROTORCODE: stop, human.
- Door opens only at standstill. End: door closed, plates out or logged.

### Agilent VSpin + Access2 loader (centrifuge)
- Pre: `initialize(skip_autoloader=False)` once; counterweight already in the other bucket (≤ 2 g; real 10 g).
- Order: arm places on loader stage → `load(bucket)` → `start(speed ≤ 1875, duration, acceleration>0,
  deceleration>0)` → `unload(bucket)` → arm picks from stage → stage empty.
- Never `acceleration=0`/`deceleration=0` (divide by zero). Real default 1,500 rpm, 0.8/0.8. Plate ≤ 48.3 mm.
- Errors: `NotInitializedError` → initialize, retry once; `NotInHomeError` → `home()`, retry once;
  `NoPlateOnStageError` / `NoPlateInCentrifugeError` → stop, no blind arm retry (plate may be dropped);
  `BucketPositionNotCalibratedError` → human. Sim plate sensor always says "plate": track plates yourself.
- Never `unload` onto an occupied stage **[real device]**.

### Liconic STX110 (incubator)
- Pre: `initialize()` once (idempotent). Use the plate's own slot; never a slot the inventory marks occupied.
- Order unload: `sync_for()` (sim only) → `unload(cassette, level)` → arm picks from transfer station.
  Order load: arm places on transfer station → `sync_for()` (sim only) → `load(cassette, level)`.
- Errors: `StateError` (station occupied / empty) = tracking mismatch, stop; `BarcodeError -25` = no plate in
  slot, stop. Real: read error flag + DM200, reset only if the shovel is empty.
- **[real device]** never call `sync_for()`; check 37.0 ± 0.5 °C before plates go in; ≤ 17 mm plate with lid;
  command timeout 60–90 s; never leave a plate on the transfer station (outside climate); no manual door access.
- End: transfer station empty, plate back in its slot (or its location in the operator message).

### Brooks PreciseFlex 400 on rail (arm)
- Pre: `home()` once at start, **only if the gripper is empty** (home opens the gripper and drops a plate).
- Motion: only `joint_movement_controller.move_to_with_rail` with `joints` of platform teach points, path
  `SAFE → TRANSITION → APPROACH → NEST`, grab/release, then `APPROACH → TRANSITION → SAFE`. No invented
  coordinates; no edits to the shared teach points (own points as `<TEAM_NAME>/<name>`).
- Rail travel only at SAFE (folded). Grip 124.0 mm, open 133.0 mm, force ≤ 15 N, decimals (`10.0`).
- Profiles: slot ≥ 1; with a plate slot 2 (max 3); empty slot 3–4; never slot 5 on a first real run.
- Errors: `MotionFaultError` (reach/soft-stop) = bad pose, stop. Real collision codes −3100/−3101/−3105/−3122:
  stop, do not home, do not free the gripper, plate position `UNKNOWN`, tell the operator. Never
  `movetosafe` with a plate.
- End: at a SAFE point, gripper empty.

## 3. Workcell / multi-device

- **Plate tracking:** one dict `plate → location` updated after each confirmed step; history entries use the
  `DEVICES.md` names (`STX_C1_L1`, `HETTICH_POSITION_1`, `VSPIN_BUCKET_2`, …). An action with an unknown outcome
  sets `UNKNOWN`, never the target. Before a pick: source holds the plate (by record). Before a place: target empty.
- **Arm safety:** the arm is one resource (lock per SAFE→SAFE sequence). Never home with a plate; extend the
  reader carrier / open the centrifuge door / move rotor **before** the arm approaches; retract/close only after
  the arm is clear. On error with a plate in the gripper and the arm healthy: finish the place to a known free nest,
  then SAFE.
- **Centrifuge balance:** every spin has a counterweight of the same plate type and fill (≤ 2 g) in the opposite
  position; the code shows where it comes from and where it goes after.
- **Parallel phases:** only device-internal waits (incubation, spin, shake) overlap with arm work; never two
  commands to the same device at once; `asyncio.gather` results are checked and one failure cancels/cleans the rest.
- **Lights-out [real device]:** every command has a timeout; complete command/reply log; failure leaves a stable
  state and a message saying which plate, which device, what to do. "Hand-safe" arm ≠ safe for people overnight.

## 4. Reviewer checklist (answer yes/no from the code)

1. [scored-run] Does every `ask_operator`/`operator_confirm` call pass `timeout=` ≤ 300 s?
2. [scored-run] Does the sum of pause timeouts plus expected device time fit within the 10 min run budget?
3. [scored-run] Does every form call pass a non-empty `description=` naming plate, from, to, A1, lid, next motion?
4. [scored-run] Are all form fields named in the protocol (no extra required text or Literal fields)?
5. [scored-run] Are all yes/no fields positively named (none like `problem`, `abort`, `skip`, `not_ok`)?
6. [scored-run] Is every yes/no answer read, and does a `False` stop the run with an error?
7. [scored-run] Does every motion right after a pause appear as a warning in that pause's prompt?
8. [scored-run] Are barcode, readings and pass/fail taken only from device replies or operator answers?
9. [scored-run] Are device names built from `current_device_set()` (no `"- Sim <digit>"` literal)?
10. [scored-run] Is every SDK command called with all parameters given explicitly?
11. [scored-run] Is the reader carrier retracted at the end of the success path?
12. [scored-run] Is `secure()` called before every shake and `release()` after it?
13. [scored-run] Is the error handler's first statement a `logger.error` with the original exception?
14. [scored-run] Is the original exception re-raised (bare `raise` or `from e`), never swallowed or `from None`?
15. [scored-run] Can a cleanup exception never replace the original one (cleanup errors logged separately)?
16. [scored-run] Does the failure prompt/message differ from the success prompt and say the run failed?
17. [scored-run] Does every final message state the location of every plate (or `UNKNOWN`)?
18. [scored-run] Are RESULT and raw readings logged before unload/cleanup steps?
19. [scored-run] Does validation check count = requested wells, all finite, 0 ≤ OD ≤ 4, keyed by `WellIds`?
20. [scored-run] Is RESULT valid JSON (no NaN) with timestamps, device names, parameters, barcode, flags?
21. [scored-run] Does a pause timeout avoid automatic retract/close/clamp and report the device state?
22. [scored-run] Is each `Client()` reused or closed (no new client per call left open)?
23. [scored-run] Is `sync_for()` called right before each STX `unload`/`load`?
24. [scored-run] Does every Hettich spin have the door closed before `start()` and `runtime` > 0?
25. [scored-run] Do VSpin `start` calls use speed ≤ 1875 and acceleration, deceleration > 0?
26. [scored-run] Does every arm move use teach-point joints along SAFE→TRANSITION→APPROACH→NEST and back?
27. [scored-run] Is the arm homed once at start with an empty gripper and never homed later in the run?
28. [scored-run] Does a plate-location record update only after a confirmed step and become `UNKNOWN` on error?
29. [scored-run] Does every spin have a counterweight placed in the opposite position/bucket?
30. [scored-run] Are only idempotent calls retried, and no motion retried after an error?
31. [real-device] Is the shaker clamp `release()`d before the plate is placed?
32. [real-device] After a failed shake, are `stop()` and `home()` called before `release()`?
33. [real-device] Is ECO mode left and the shaker state confirmed before `secure()`/start?
34. [real-device] Is the read done with 25 flashes and a lid-off plate, and the stop→read time logged?
35. [real-device] Are thresholds below instrument noise (e.g. 0.005 OD) flagged in the result?
36. [real-device] Does the code never call `acknowledge_max_cycles()` outside the simulation?
37. [real-device] Is `sync_for()` guarded so it never runs against a real STX110?
38. [real-device] Is the incubator temperature read and checked (37.0 ± 0.5 °C) before plates go in?
39. [real-device] Do arm moves with a plate use profile slot ≤ 3 and rail travel only at SAFE?
40. [real-device] Does the reader carrier retract and the centrifuge door close only after the arm is clear?
41. [real-device] Does an arm collision error stop the run without homing or freeing the gripper?
42. [real-device] Is a VSpin `unload` only issued when the loader stage is empty by record?

## Sources

- Device facts: `DEVICES.md`; `docs/device-research/reader-and-shaker.md`, `centrifuges.md`,
  `arm-and-incubator.md` (Tecan IFU, QInstruments manual, Hettich/Agilent manuals, Brooks PF400 manual 615287).
- Generated-workflow problems: `bench/reviews/2026-12-01_v0_L1_devils_advocate.md`.
- UniteLabs basic error handling (safe cleanup, no blind plate-move retry, human decides):
  https://docs.unitelabs.io/automate/guides/basic-error-handling/
- Robot error state suspends motion; operator-clearable vs reset errors (York Assuring Autonomy 2.6):
  https://www.york.ac.uk/assuring-autonomy/body-of-knowledge/implementation/2-6/manufacturing/
- Human-in-the-loop for automation recovery: Cameron-Robson et al. 2026,
  https://strathprints.strath.ac.uk/97519/1/Cameron-Robson-etal-2026-Human-robot-collaboration-in-laboratory-automation.pdf
- Rule-based script checks for self-driving labs (RABIT, DSN 2024):
  https://dsn2024uq.github.io/Proceedings/pdfs/DSN2024-6rvE3SSpzFYmysif75Dkid/410500a353/410500a353.pdf
- ALCOA+ data integrity: https://www.agilent.com/en/products/software-informatics/openlab-software-suite/alcoa-plus
  (FDA 2018 Data Integrity Q&A guidance is the primary text).
- Robot safety standards ISO 10218-1/-2:2025 (collaborative operation, ISO/TS 15066 merged):
  https://www.osha.gov/robotics/standards
