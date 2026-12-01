An independent safety reviewer checked your workflow against `docs/agent/SAFETY.md`. Its findings:

{{REVIEW}}

Fix every finding that is correct; if you think one is wrong, say why in one line and leave it. Then run the
workflow locally again (`tools/run_local.sh {{WORKFLOW_DIR}}`) until it completes, and `uv run scripts/check.py`.
Finish with the same summary as before, plus a list: finding → fixed / rejected (reason).
