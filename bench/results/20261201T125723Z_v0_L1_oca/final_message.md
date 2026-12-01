**Level 1 completed locally** on the `sim-5` devices with exit code 0. The `RESULT` line recorded all 96 wells at 492 nm for `LOCAL-BARCODE-001`. Mean absorbance was **0.00407507 OD**, and 40 wells exceeded 0.005 OD, so the wash check reported `passed: false`.

Added the `w11-level-1/` workflow package and lockfile, shared BioShake and plate-reader steps and helpers, and `SUBMISSION.md` for the repository checker. Updated `workflow-template.code-workspace` to include the new workflow.

`uv sync --directory w11-level-1` and `uv run scripts/check.py` passed. The successful local run used `TEST_PROFILE=real` and `LOCAL_OPERATOR=auto`. Log saved to `runs/local/w11-level-1__2026-12-01_135823__agent-v0.log`.