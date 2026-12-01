**Level 1 completed locally on `sim-5`** with exit code 0. The `RESULT` line recorded all 96 wells at 492 nm for plate `LOCAL-BARCODE-001`. Mean absorbance was **0.004075 OD**. With 40 wells above 0.005 OD, the plate result was `passed: false`. The reader carrier was retracted after the unload confirmation. [Local run log](runs/local/w11-level-1__2026-12-01_141131__agent-v0.log)

Created `w11-level-1/` with its entry point, workflow, two phases, and lockfile. Added shared BioShake and plate-reader steps, registered the workflow in `workflow-template.code-workspace`, and added `SUBMISSION.md` to record the local verification and satisfy the repository checker.

`uv sync --directory w11-level-1` and `uv run scripts/check.py` both passed.