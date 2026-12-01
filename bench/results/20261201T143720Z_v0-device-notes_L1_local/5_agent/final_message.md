Created `w11-level-1/` with the workflow package and lockfile, added shared BioShake and reader steps, updated `workflow-template.code-workspace`, and added the `SUBMISSION.md` required by the repository checker.

The local run completed on the simulated devices with exit code 0 and logged one `RESULT` line. Plate `BA672258` had 96 readings at 492 nm, with a mean of 0.004075 OD. Forty wells exceeded 0.005 OD, so the wash check reported `passed: false`. The shaker clamp was released and the reader carrier was retracted after unloading.

`uv run scripts/check.py` passed. [Local run log](/Users/louis.kummerle/TissueMind/small_projects/ai_for_science_hack/lab4/bench/results/20261201T143720Z_v0-device-notes_L1_local/_sandbox/runs/local/w11-level-1__2026-12-01_154056__agent-v0-device-notes.log)