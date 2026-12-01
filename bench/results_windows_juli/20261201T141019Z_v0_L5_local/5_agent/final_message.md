Level 5 completed locally on the assigned simulated Tecan reader. The [run log](runs/local/w15-level-5__2026-12-01_151229__codex.log) contains the `RESULT` line with 96 wells at 492 nm, a mean absorbance of `0.00407507`, all five operator responses, and final carrier retraction.

Added the [workflow package](w15-level-5/), [shared Tecan steps](shared/src/shared/steps/tecan/), and [submission record](SUBMISSION.md). Updated the [VS Code workspace](workflow-template.code-workspace).

Dependency sync and `uv run scripts/check.py` passed. Git Bash was blocked by the Windows sandbox, so the local run used the runner’s `uv` command from PowerShell. No deployment or platform run was started.