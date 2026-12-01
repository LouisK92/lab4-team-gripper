The Level 1 wash check completed on Lab 4’s simulated devices and logged a `RESULT` with all 96 readings at 492 nm. Mean OD was `0.0040750706375378394`. Forty wells exceeded `0.005`, so the wash check reported `passed: false`.

- Created `w11-level-1/` and shared BioShake and plate-reader steps. Updated `workflow-template.code-workspace` and added the `SUBMISSION.md` required by the repository check.
- `uv sync --directory w11-level-1` and `uv run scripts/check.py` both passed.
- Git Bash could not start in the Windows sandbox. The local run used the equivalent PowerShell invocation with `LOCAL_OPERATOR=auto` and an in-memory Prefect database. Log: `runs/local/w11-level-1__2026-12-01_145829__codex.log`.