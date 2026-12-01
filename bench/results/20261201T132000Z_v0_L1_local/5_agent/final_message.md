Implemented `Level 1` in `w11-level-1/`, added shared BioShake and plate-reader steps, updated `workflow-template.code-workspace`, and added `SUBMISSION.md` for the repository check.

The local run completed on the assigned simulated devices, retracted the reader carrier after unloading, and logged all 96 readings at 492 nm. Mean optical density was **0.004075**. Forty wells exceeded **0.005**, so the wash check reported `passed: false`. [Local run log](runs/local/w11-level-1__2026-12-01_142226__agent-v0.log)

`uv sync --directory w11-level-1` succeeded, and `uv run scripts/check.py` passed.