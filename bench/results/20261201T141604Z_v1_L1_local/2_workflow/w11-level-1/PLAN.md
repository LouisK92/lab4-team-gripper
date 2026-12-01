# Level 1 wash check

## 01 Mix
- Added: Resolve the BioShake 3000-T elm and Infinite 200 Pro names from the current device set. Validate each service ID before connecting.
- Added: On the BioShake, call leave_eco_mode() and release the clamp before loading. The timed-shake command enforces idle and clamp readiness in the simulation. Keep heat off.
- Added: Ask the operator to transfer the coated, washed plate from the bench to the shaker, A1 back-left, lid on if supplied, and confirm hands are clear because the clamp will close and mixing will start. Built-in confirmation only, 120 s.
- Added: Secure the clamp. Run start_for_time with speed=500 rpm, acceleration=5 s, duration=scaled(60) s. Release the clamp on success.
- Added: On a clamp or shake failure, log the original error and try stop → home → release once, preserving the original exception. Commands other than start_for_time take no parameters.

## 02 Read
- Added: Extend the reader carrier. Ask the operator to transfer the plate from the shaker to the extended carrier, lid off, A1 back-left, hands clear because the carrier will retract. Submit the plate barcode as text (the only custom field), within 120 s. Submission confirms placement. Preserve the entered barcode and reject empty or whitespace-only values.
- Added: Retract. Read with wavelength=492, reference_wavelength=0, bandwidth=10, flashes=10, settle_time=0, plate_layout="96", wells=A1–A12 through H1–H12 in row-major order.
- Added: Log raw response before validation. Validate 96 unique requested WellIds and 96 numeric, finite absorbances in [0, 4]. Associate values with the returned IDs. Log acquisition provenance and the strictly JSON RESULT before unload. A response with invalid data fails the run.
- RESULT protocol is L1; plate is the submitted barcode; wavelength_nm is the read setting. readings maps returned well IDs to OD. mean is the arithmetic mean of all 96 values without rounding. above_threshold lists the requested wells with OD strictly greater than 0.005 in row-major order. passed is true exactly when that list is empty.

## 03 Return
- Added: Extend the carrier. Ask the operator to lift the lid-off plate by barcode from the extended carrier and keep it, A1 back-left until lifted. Confirm hands clear because the carrier will retract. Built-in confirmation only, 120 s.
- Added: Retract. Log final plate location with operator, shaker idle with clamp open, reader empty with carrier retracted.

## Decisions and failure handling
- Manual transfers use the protocol's single operator-supplied plate. The barcode submission provides placement evidence because the simulator has no plate sensor. There are three pauses (360 s total), leaving 240 s for mixing, reading and overhead.
- The documented simulated reader settings and shake acceleration fill gaps in the protocol. No lid is added for shaking; keep any supplied lid on during mixing to reduce spill risk. Remove it for reader clearance.
- Keep the protocol RESULT keys exact. Log separate provenance with run ID, UTC command timing, device names, parameters, operator actions and plate history. Flag repeated values within every column and the threshold below real-device accuracy in that record.
- Track the last confirmed location and set it to UNKNOWN during a transfer until confirmed. If a pause fails, leave moving parts untouched while hands may be present. If the reader fails, report its last established state and plate location. A read failure occurs with the carrier already retracted. If a carrier motion fails, report its state as unknown and stop without repeating the motion.
- Log the error and plate and device state for operator recovery. On failure, tell the operator to keep hands clear and verify state before recovering the plate.

## Safety review (SAFETY.md §4)

- 1–3, 5–12: Yes for this simulated protocol. The three 120 s pauses provide 360 s of operator time, the commands use the documented simulator parameters, and each prompt warns about the next motion.
- 4: The only custom field is `barcode`. Load and unload use the SDK's built-in `confirmed` field and reject a negative response.
- 13–19, 21–22, 28, 30–32, 35: Yes in the applicable phase paths. Device failures are logged and propagated, a shaker recovery failure is logged separately, every client has an async context manager, and an interrupted transfer leaves the plate location unknown. A timeout leaves the reader carrier extended or the shaker clamp open for inspection.
- 20: Partial. Strict RESULT JSON carries the exact protocol keys. Run ID, acquisition timestamps, device names, settings and flags are in the adjacent provenance record.
- 33: Partial. The workflow exits ECO mode. It relies on the simulated timed-shake command's readiness enforcement for idle-state validation.
- 34: Simulator settings apply (10 flashes, lid off). This protocol has no acid-stop interval.
- 23–27, 29, 36–42: Inapplicable to this operator-transferred shaker and reader workflow.
