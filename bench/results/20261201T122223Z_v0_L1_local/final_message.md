Level 1 completed locally on `sim-5` with exit code 0 and logged a verified `RESULT` for all 96 wells at 492 nm. The mean optical density was **0.00407507**. Forty wells exceeded 0.005, so the wash check reported `passed: false`. [Local run log](runs/local/w01-level-1__2026-12-01_132346__agent-v0.log)

Added the `w01-level-1/` package and lockfile, shared BioShake and reader steps, and a `SUBMISSION.md` with the local result. Updated the workspace configuration to include the workflow.

`uv sync --directory w01-level-1` and `uv run scripts/check.py` both passed. The successful local run used a temporary Prefect directory to work around a read-only database.