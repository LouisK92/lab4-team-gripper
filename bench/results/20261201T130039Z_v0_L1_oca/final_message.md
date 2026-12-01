Level 1 completed locally on Sim 5 with exit code 0. `uv run scripts/check.py` passed.

The `RESULT` line recorded all 96 wells at 492 nm for plate `LOCAL-BARCODE-001`. Mean OD was **0.004075**. All 40 wells in columns 8–12 exceeded 0.005 OD, so the wash check reported `passed: false`. The reader carrier was retracted after unloading. [Local run log](runs/local/w11-level-1__2026-12-01_140221__agent-v0.log)

Added the workflow package, shared BioShake and plate-reader steps, and the `SUBMISSION.md` entry required by the checker. Updated the workspace configuration. No workflow was deployed and no platform run was started.