Level 3 completed locally on the Sim 5 BioShake and Tecan reader. The [run log](runs/local/w13-level-3__2026-12-01_150532__codex.log) contains the `RESULT` line for plate `LOCAL-BARCODE-001`, with 96 wells per read and 30 sample results. The standard wells differed by 0.0%, so the workflow averaged both reads. The fit had R² = 0.999997.

Added the `w13-level-3/` workflow and lockfile, shared BioShake and Tecan steps, and `SUBMISSION.md`. Updated the workspace configuration.

`uv sync --directory w13-level-3` and `uv run scripts/check.py` passed. Git Bash was blocked by the Windows sandbox, so the local workflow ran through PowerShell with automatic operator answers. No deployment or platform run was started.