Level 1 completed locally on the simulated BioShake and Tecan reader with exit code 0. The run logged all 96 readings at 492 nm and finished with the shaker clamp released and the reader carrier retracted. [Local run log](runs/local/w11-level-1__2026-12-01_154216__agent-v0-device-notes.log)

Plate `BA223077` had a mean of **0.004075 OD**. Forty wells exceeded **0.005 OD**, so the wash check reported `passed: false`.

Added `w11-level-1/`, shared BioShake and reader steps, and `SUBMISSION.md`. Updated the workspace configuration. The workflow re-secures the clamp and retries once if the shaker rejects the start with `LabwareNotSecured`.

Dependency sync and `uv run scripts/check.py` passed. Platform run ID: none.