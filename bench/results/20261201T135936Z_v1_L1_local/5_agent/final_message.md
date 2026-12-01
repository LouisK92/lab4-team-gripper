**Level 1 completed locally with exit code 0.** The simulator reported 96 readings at 492 nm for test barcode `BA167810`, a mean of `0.0040750706375378394` OD, and 40 wells above 0.005 OD (`passed: false`). The run ended with simulated operator custody, the shaker idle with its clamp open, and the reader carrier retracted. No deployment or platform run was started. [Local run log](runs/local/w11-level-1__2026-12-01_151122__lab4.log)

Updated the [shaker phase](w11-level-1/src/w11_level_1/phase_01_mix.py), [plate tracking](w11-level-1/src/w11_level_1/run_state.py), and [plan](w11-level-1/PLAN.md). The rerun used the full 60-second shake, 5-second acceleration, documented simulator reader settings, and three 120-second operator pauses. `uv run scripts/check.py` reported only the expected missing `SUBMISSION.md`.

| Finding | Disposition |
|---|---|
| 1 · Operator evidence | **Rejected.** The requested local test uses automatic answers. Its generated barcode comes from the operator input helper and provides evidence of simulator behavior only. |
| 2 · Recovery cancellation | **Fixed.** Recovery logs cancellation and re-raises the original shake failure. I verified this by injecting cancellation separately during stop, home, and release. |
| 3 · Confirmation fields | **Rejected.** The SDK’s standard confirmation uses the same `confirmed` field but discards its value. The current calls use the standard confirmation schema, display the instructions on the form, and stop on `False`. The data-entry form contains only `barcode`. |
| 4 · Initial plate location | **Fixed.** Tracking starts at `UNKNOWN`. The first recorded location follows confirmed shaker loading. |
| 5 · RESULT provenance | **Rejected.** The protocol requires exactly seven RESULT keys. The adjacent pre-unload log records provenance and flags, and the final log records the actual end time. |