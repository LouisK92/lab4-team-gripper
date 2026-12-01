Level 1 completed locally on the Sim 5 devices with exit code 0. The [run log](runs/local/w11-level-1__2026-12-01_141745__lab4.log) contains a verified `RESULT` with all 96 wells read at 492 nm. Mean OD was 0.004075. Forty wells exceeded 0.005, so the wash check reported `passed: false`.

Created `w11-level-1/` with its entry point, phases, project metadata, and lockfile. Added shared `bioshake` and `tecan` steps and helpers, registered the workflow in `workflow-template.code-workspace`, and added `SUBMISSION.md` for the repository check.

`uv sync --directory w11-level-1` and `uv run scripts/check.py` passed.