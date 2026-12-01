**Level 3 completed locally on Sim 5.** The run exited with code 0 and logged one `RESULT` for plate `BA392692`, with 96 wells per read and 30 sample results. The reads differed by 0.0%, so the workflow averaged them. The standard curve fit had R² = 0.999997. [Local run log](runs/local/w13-level-3__2026-12-01_150157__agent-v0.log)

Created `w13-level-3/` with the workflow, three phases, package configuration, and lockfile. Added shared BioShake and plate-reader steps, registered the workflow in `workflow-template.code-workspace`, and created the `SUBMISSION.md` required by the checker.

`uv sync --directory w13-level-3` and `uv run scripts/check.py` passed.