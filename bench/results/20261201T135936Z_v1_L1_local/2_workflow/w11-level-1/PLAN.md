# Level 1 wash check

Resolve the shaker and reader display names from the current device set. Validate each name with check_device before connecting. The protocol directs the operator to collect the plate from the bench. Tracked location starts as UNKNOWN and gains its first confirmed value after shaker loading.

## 01 Mix

1. Added — leave shaker ECO mode and read the shaker state stream (interval=None, 15 s timeout). Require the simulator state `stop` before clamp motion. Keep the heater untouched.
2. Added — release the clamp before loading.
3. Added — ask the operator to move the coated, washed plate from the bench to the named shaker, A1 back-left, lid off, and clear their hands before the clamp closes. The action form has one positive confirmation field, `confirmed` (boolean), with a 120 s timeout.
4. Added — secure the clamp.
5. Run start_for_time with speed=500 rpm, acceleration=5 s and duration=scaled(60) s.
6. Added — release the clamp after successful shaking. On a failed shake, stop, home, then release in that order. Log cleanup failure or cancellation separately and preserve the original error.

## 02 Transfer and read

1. Added — extend the named reader carrier.
2. Ask the operator to move the plate from the shaker to the extended reader carrier, A1 back-left and lid off, clear their hands before the carrier retracts, and enter its barcode. The only field is `barcode` (text), with a 120 s timeout. Reject blank barcodes.
3. Added — retract the carrier after a valid answer. If the transfer pause fails, leave it extended and report the plate location as UNKNOWN.
4. Read absorbance with wavelength=492 nm, reference_wavelength=0, bandwidth=10 nm, flashes=10, settle_time=0 ms, plate_layout="96", and wells A1–A12 through H1–H12 in row order.
5. Log the raw reply, validate exact well coverage and count (no duplicates), and reject nonnumeric, nonfinite or out-of-range OD (0–4). Log provenance and one RESULT line before unloading.

## 03 Return plate

1. Added — extend the carrier.
2. Ask the operator to remove the identified plate from the reader carrier and take custody, keeping A1 back-left and the lid off while lifting, then clear their hands before retraction. Form has one positive confirmation field, `confirmed` (boolean), with a 120 s timeout.
3. Added — retract the empty carrier after confirmation. On uncertain transfer or timeout, leave it extended and report UNKNOWN. Log device states and final plate location on success or failure.

## Result and open choices

- `protocol` is "L1". `plate` is the barcode entered at transfer. `wavelength_nm` is the commanded 492 nm, verified against the reader reply.
- `readings` maps WellIds to the corresponding Absorbances. `mean` is their arithmetic mean. `above_threshold` lists wells strictly above 0.005 OD in row order. `passed` is true exactly when that list is empty.
- Use the documented shaker ramp and reader simulator settings. This plate is handled lid-off throughout to avoid reader clearance problems. No manual motion is assumed complete until its prompt is answered positively.
- Three 120 s timeouts leave 240 s of the 10 min budget for devices and orchestration. Run locally with the real timing profile and automatic operator answers.
- Keep the seven protocol RESULT keys exact. Record run ID, UTC timestamps, device names, command parameters, operator answers, plate history, column-identical readings and the real-reader accuracy flag in adjacent logs. The 0.005 OD cutoff is below the real reader's ±0.010 OD accuracy. No acid stop occurs in this protocol.
- On device errors, report the current tracked state and request human inspection. Avoid retries and avoid moving the carrier when its state or operator clearance is uncertain.

## Safety review

- **1–10:** The three pauses each use 120 s and show the full instructions on the form. Action confirmations use the shared positive `confirmed` field and require true. The data form has only `barcode`. All motions after operator actions are described in the prompts. Both instrument names are set-derived and each SDK call gets its documented arguments.
- **11–19:** Success ends with an empty, retracted carrier and open shaker clamp. A failed shake logs the cause, attempts stop → home → release, logs any recovery error separately, and re-raises. The workflow failure message identifies the failed action, last known plate and device states, and where the operator must check. Both validated RESULT and raw readings are logged before unloading. Validation requires 96 distinct requested IDs and finite numeric absorbances from 0 to 4.
- **20–22:** RESULT uses strict JSON and the protocol's seven keys. Run metadata and flags are in the adjacent provenance line. A timed-out transfer leaves the carrier extended and plate location UNKNOWN. Every helper connection uses an async client context.
- **28, 30–35:** Each confirmed operator action advances plate tracking. A failed or incomplete transfer leaves its location UNKNOWN. The workflow never repeats an uncertain motion. Clamp release precedes loading, ECO exit is verified from the state stream, and failed shake recovery homes before releasing. The simulator read uses 10 flashes as specified, a lid-off plate, and logs the accuracy flag separately. The real-hardware 25-flash and acid-stop checks do not apply.
- **23–27, 29, 36–42:** No centrifuge, incubator or arm is used.

## Local verification

The real-timing run in `runs/local/w11-level-1__2026-12-01_150739__lab4.log` exited 0 after about 131 s of workflow execution. Adding the 360 s operator budget gives about 491 s. The log shows all three prompts and instrument operations in order, one RESULT, and the plate returned to the operator with the shaker idle and open and the reader retracted.

The raw reply maps to all 96 RESULT readings. Column 7 is 0.004439164529744682 OD and column 8 is 0.005183456883130119 OD. The values increase through column 12 and repeat across 8 rows, so columns 8–12 account for 5 × 8 = 40 wells above 0.005 OD. The mean recomputes to 0.0040750706375378394 OD at the recorded precision. The wash check reports `passed: false`.

The first two attempts ended before loading. The shaker rejected homing with its clamp open, and the next attempt corrected the readiness check after the simulator reported `stop`. Repository checks reported only the expected missing `SUBMISSION.md`.
