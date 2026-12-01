Level 1 completed locally on the assigned simulated devices. The [run log](runs/local/w11-level-1__2026-12-01_140659__agent-v0.log) contains one `RESULT` line with all 96 readings at 492 nm. The mean OD was **0.004075**, and 40 wells exceeded 0.005, so the wash check reported `passed: false`.

Created `w11-level-1/` with its lockfile, added shared BioShake and plate reader steps, updated `workflow-template.code-workspace`, and added `SUBMISSION.md` for the repository checker.

`uv sync --directory w11-level-1` and `uv run scripts/check.py` passed. The successful local run used `TEST_PROFILE=real` and `LOCAL_OPERATOR=auto`. No deployment or platform run occurred.