# Level 1 wash check

Use only the BioShake 3000-T elm and Infinite 200 Pro of the current device set. Device commands below take no arguments unless shown.

## 01 Mix
1. **added** Leave ECO with `configuration_service.leave_eco_mode()` and check the reported state, then `clamp_controller.release()` before loading. Leave the heater off.
2. **added** Confirmation (90 s, standard confirmation only): “Place the coated, washed barcoded plate from the bench on the BioShake, A1 back-left, lid off. Clear your hands. Confirm to close the clamp and start shaking.”
3. **added** `clamp_controller.secure()`.
4. `shaker_controller.start_for_time(speed=500, acceleration=5, duration=scaled(60))`. Default local profile gives 60 s. Five seconds is the documented acceleration and gives a gentle start.
5. **added** `clamp_controller.release()` once the shake returns. On shake failure, attempt stop then home, then release only if both succeed. Do not retry uncertain clamp motion. Record the plate on the shaker and the mix end timestamp.

## 02 Measure and return
1. **added** `carrier_controller.extend()`.
2. Load prompt (90 s, required text field `barcode`): “Move the coated, washed plate from the BioShake to the extended Infinite 200 Pro carrier, A1 back-left, lid off. Clear your hands and submit the plate barcode to retract the carrier and start the read.” Reject a blank barcode, leaving the carrier extended.
3. **added** `carrier_controller.retract()`.
4. `measurement_controller.read_absorbance(wavelength=492, reference_wavelength=0, bandwidth=10, flashes=10, settle_time=0, plate_layout="96", wells=[A1 through H12 in row-major order])`. Use the documented simulator settings and log time from mix end to the read.
5. Log the raw reply, validate it, and emit RESULT before unloading. Log provenance separately to preserve the exact protocol schema.
6. **added** `carrier_controller.extend()`.
7. Return confirmation (90 s, standard confirmation only): “Remove plate <barcode> from the extended Infinite 200 Pro carrier and take it back to the bench, lid off, A1 back-left. Clear your hands and confirm to retract the empty carrier.”
8. **added** `carrier_controller.retract()`. Log plate with operator, reader empty and retracted, shaker idle with clamp open and heater untouched.

## Result and failure decisions
- `protocol` is L1, `plate` is the operator barcode, `wavelength_nm` is the returned 492 nm measurement wavelength.
- `readings` maps returned WellIds to raw OD values after validating exactly 96 unique requested wells and 96 finite numeric values in [0, 4]. Any invalid reply fails without a pass/fail decision.
- `mean` is the arithmetic mean of all 96 readings without rounding. `above_threshold` lists wells strictly greater than 0.005 OD in row-major order. `passed` is true only when that list is empty.
- Record run ID, UTC times, device names, parameters, operator evidence, locations and flags alongside RESULT. Flag repeated columns and the threshold below real reader accuracy, without adjusting the protocol threshold.
- The three 90 s pauses allow 270 s total, leaving 330 s for the shake, read and device overhead. Use only the platform's standard confirmation for motions and the barcode-only data form for reader loading.
- Log the original failing operation and exception before guarded cleanup. During an unconfirmed operator transfer, the plate location is UNKNOWN and the carrier stays extended or the clamp open. On reader command failures, keep the last confirmed state or mark motion outcome unknown and request human inspection. A measurement failure leaves the loaded plate inside the retracted reader. Never retry a motion whose outcome is unknown.
