# Level 2 plan

Use the BioShake 3000-T elm, SBS 300 Robotic and Infinite 200 Pro display names with the suffix from `current_device_set()`. Every connection passes through `check_device`. No robot or temperature commands are needed.

## 01 Mix and weigh

1. **Added**. Leave ECO mode, verify idle, and release the shaker clamp. These commands take no arguments. The heater stays off.
2. Ask “Place the developed sample plate from the bench on the BioShake, A1 back-left, lid on for transport. Enter its barcode and clear your hands before the clamp closes.” Field `barcode` (text, nonblank).
3. **Added**. Secure the clamp, run `start_for_time(speed=800, acceleration=5, duration=scaled(120))`, then release the clamp. Clamp commands take no arguments. If mixing fails, stop, home, then release, without replacing the original error.
4. Ask “Remove sample plate <barcode> from the BioShake to the balance, then return it to the bench, A1 back-left, lid on. Weigh it and a matching water-filled counterweight plate in their spin configuration. No device moves on submission.” Fields `sample_plate_g` and `counterweight_g` (finite positive numbers). On repeats, instruct the operator to adjust the counterweight and reweigh both bench plates. Accept absolute difference ≤ 2 g. After three rejected weighings, log the reason and the stop RESULT with both plates on the bench and no centrifuge or reader commands.

## 02 Load and spin

1. **Added**. Read rotor configuration with `get_config()` and verify radius 104 mm for the specified speed. Index position 1 with `fast=True` and open the door.
2. Confirm “Move sample plate <barcode> from the bench into Hettich position 1, A1 back-left, lid on. Clear your hands before the rotor indexes to position 2.”
3. **Added**. Index position 2 with `fast=True`. Confirm “Move the weighed counterweight from the bench into Hettich position 2, A1 back-left, lid on. Clear your hands before the door closes and the spin starts.” Close the door.
4. Update with `rcf_mode=True, target_rcf=1000, target_speed=2930, radius=<config radius>, runtime=scaled(120), ramp=9, brake=9, brake_cutoff_speed=50, time_at_speed=True`. Start with no arguments and wait for standstill. If and only if start returns `MaxCyclesPassedError`, acknowledge on the assigned simulator, log it, and start once more. No blind motion retries. After other spin errors, request stop with the door already closed. Leave an access point open if an operator handoff or positioning failed and clearance is unknown.

## 03 Read and record

1. **Added**. Index Hettich position 1 with `fast=True`, open the door, and extend the reader carrier. Confirm “Move sample plate <barcode> from Hettich position 1 to the extended reader carrier. Remove its lid and orient A1 back-left. Clear the carrier and rotor before the carrier retracts.” Retract.
2. Read using `wavelength=492, reference_wavelength=0, bandwidth=10, flashes=10, settle_time=0, plate_layout="96"`, wells A1 through H12 (row-major, all columns 1–12). Log the raw reply before validation and accept only the requested 96 distinct wells with finite OD in [0, 4]. Use returned well IDs. Log timestamps, parameters and a flag for uniform-within-column data separately from the scored result.
3. Emit the success RESULT before unloading. On unload failure the run still fails and the log identifies the last known or unknown locations.

### Return plates within phase 03

1. **Added**. Extend the reader carrier. Confirm “Move lid-off sample plate <barcode> from the reader to the operator bench, A1 back-left. Clear the carrier before it retracts and the Hettich indexes position 2.” Retract the carrier.
2. **Added**. Move to position 2 with `fast=True`. Confirm “Move the lid-on counterweight from Hettich position 2 to the operator bench, A1 back-left. Clear the door before it closes.” Close the door.
3. Log both plate locations and final device states. Door, carrier, start, stop and acknowledgement commands have no arguments. All prompts time out in 8 s on the simulator. Action-only prompts use the standard `confirmed` field and require it to be true. On an interrupted handoff, report location UNKNOWN and avoid automatic motion at the affected access point.

## RESULT and choices

- `protocol` is L2 and `plate` comes from the operator barcode. `weighings` contains each submitted weight pair in order.
- `spin` records the settings sent, with runtime reflecting the selected test profile and acknowledgement true only after the command succeeded. It is null on weight rejection.
- `wavelength_nm` is the protocol's 492 nm in both branches. `readings` maps returned IDs to OD, and `mean` is their unrounded arithmetic mean. The stop branch has empty readings and null mean.
- Use position 1 for the sample and 2 for the matching counterweight so each handoff is unambiguous. Weigh the same lid configuration used for spinning. Keep the reader lid off for clearance. Use 5 s shaker acceleration and the documented reader simulator settings. Retain the intended dwell for the final run. The fast profile scales dwell only, since the device controls ramp and brake.
- Keep the centrifuge door open at standstill between the two unload handoffs to avoid a redundant door cycle. The workflow reuses its checked SDK sessions for sequential calls, then closes them. A phase run by itself scopes its own sessions. A service lookup may retry once after a transport failure before any motion is submitted. This cuts the connector setup time observed during the rejection run.
- Keep provenance in separate log entries to preserve the exact protocol schema. Using the observed fast stages and adding both 108 s dwell differences and all nine 8 s prompt allowances gives an estimated worst success path of 591 s. This projection excludes lock waits and the DNS interruption.

## Verification

- Offline phase checks with mocked steps passed for three rejected pairs, acceptance at exactly 2 g on attempt three, simulator cycle acknowledgement and one restart, unexpected spin error propagation, shuffled well IDs, NaN and out-of-range OD, and a handoff timeout that left the carrier and door open for inspection.
- The live cycle-limit and unexpected device error branches depend on connector state. Do not exhaust cycles or inject faults into the shared devices to force them. The offline test injected an SDK error with the exact maintenance identifier.
- Local fixed weights can be supplied as one value reused for every occurrence or as an array consumed in prompt order. The automatic default operator remains random for unspecified protocol fields.

### Safety review

| SAFETY.md §4 checks | Review |
| --- | --- |
| 1–7 | Yes by inspection and timing estimate. Prompts have explicit 8 s limits, descriptions and next-motion warnings. The only action field is the SDK confirmation and false raises. Estimated worst-case duration is 591 s. The full worst case remains unmeasured. |
| 8–10 | Yes. Sample identity and weights come from forms, OD from the reader, and device names from the assigned set. Every device command supplies its required arguments. |
| 11–12 | Yes. Reader retracts before measurement and after confirmed unloading. Clamp releases before loading, secures before mixing and releases after mixing. |
| 13–19 | Yes. Errors log before cleanup and propagate. An unconfirmed handoff leaves the plate location unknown. Raw reply and validated RESULT precede unload. Well validation checks requested IDs, count, finiteness and OD range. |
| 20 | Partial. The RESULT is strict JSON and carries the protocol fields. Run identifier, UTC times, device names, complete parameters and simulator flag are in adjacent log entries so the scored schema stays exact. |
| 21–22 | Yes. No motion through an access point after a handoff timeout. Each SDK client closes. |
| 24, 28–30 | Yes with the protocol's simulator maintenance exception. Positive timed spin, closed door and confirmed opposite counterweight. Acknowledgement permits a single restart after the connector explicitly refused the first start. |
| 31–33, 36 | Yes. Verify idle after leaving ECO. Shake failure recovery stops and homes before opening the clamp. The workflow only targets checked simulator names. |
| 34 | Partial for real hardware. Sim uses 10 flashes, per DEVICES.md. Reader transfer removes the lid and run logs timestamp the standstill and read. |
| 35 | Not applicable. The protocol sets no OD decision threshold. Uniform-within-column output is flagged in the logs. |
| 23, 25–27, 37–42 | Not applicable. No STX, VSpin or robot arm is used. |

`uv run scripts/check.py` passed the repository checks apart from the expected absent `SUBMISSION.md`.

### Simulator runs

- Initial fast rejection attempt `runs/local/w12-level-2__2026-12-01_152742__level-2-reject.log` exited before plate setup. The connector reported the stopped shaker state as `stop`. The idle check was corrected to match that value. No plate handoff or spin occurred on this attempt.
- Fast rejection `runs/local/w12-level-2__2026-12-01_153347__level-2-reject.log` exited 0. Fixed 92 g versus 88 g produced three 4 g rejections. RESULT had three weighings, null spin, empty readings and null mean. The shaker finished idle with its clamp open and both plates were recorded on the operator bench.
- Fast balance and spin `runs/local/w12-level-2__2026-12-01_153530__level-2-balanced.log` tested rejection at 4 g and 3 g, followed by acceptance at exactly 2 g. The 1,000 × g spin completed with a 12 s fast-profile dwell and no cycle acknowledgement. After standstill, authentication DNS resolution failed before the first unload motion. The run exited 1 with the door closed, sample in position 1 and counterweight in position 2.
- Fast read and return recovery `runs/local/w12-level-2__2026-12-01_154205__level-2-recovery.log` resumed from the confirmed simulator checkpoint under the same device-set lock. It reused the logged barcode, weighings and completed spin settings. It made no second spin. Exit 0, one RESULT, 96 validated readings at 492 nm. Both plates returned to the operator bench, reader empty and retracted, rotor empty and stopped with the door closed, shaker idle with clamp open.
- Independent mean check from the raw reader log. Every row repeats the same 12 values. Row A sums to `0.0489008476504540719` OD. Dividing by 12 gives `0.004075070637537839325` OD, which agrees with the RESULT float `0.0040750706375378394`. The raw well ID/value pairs also match the emitted map, and both RESULT variants have exactly the requested keys.
- After the DNS failure, the workflow was changed to keep its checked Hettich connection across the spin and read phases. A mocked transport test passed for connection reuse and close, and a single retry restricted to service discovery.
