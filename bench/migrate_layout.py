# /// script
# requires-python = ">=3.12"
# ///
"""One-off: move attempts written before 2026-12-01 13:20 into the layout 1_input .. 5_agent. Idempotent."""

import json
import shutil
from pathlib import Path

BENCH = Path(__file__).resolve().parent
REPO = BENCH.parent

MOVES = {
    "prompt.md": "1_input/prompt.md",
    "changes.patch": "2_workflow/changes.patch",
    "changes_stat.txt": "2_workflow/changes_stat.txt",
    "trace.txt": "4_eval/trace.txt",
    "check.json": "4_eval/check.json",
    "final_message.md": "5_agent/final_message.md",
    "usage.json": "5_agent/usage.json",
    "transcript.jsonl": "5_agent/transcript.jsonl",
    "codex_events.jsonl": "5_agent/codex_events.jsonl",
    "codex_stderr.log": "5_agent/codex_stderr.log",
    "sandbox": "_sandbox",
    "codex_home": "_codex_home",
}

for run in sorted((BENCH / "results").iterdir()):
    meta_path = run / "meta.json"
    if not meta_path.exists() or not meta_path.read_text().strip() or not (run / "prompt.md").exists():
        continue  # in progress, or already migrated
    for sub in ("1_input", "2_workflow", "3_run", "4_eval", "5_agent"):
        (run / sub).mkdir(exist_ok=True)
    for src, dst in MOVES.items():
        if (run / src).exists():
            shutil.move(run / src, run / dst)
    if (run / "code").is_dir():
        shutil.copytree(run / "code", run / "2_workflow", dirs_exist_ok=True)
        shutil.rmtree(run / "code")
    if (run / "local_logs").is_dir():
        for log in (run / "local_logs").glob("*.log"):
            shutil.move(log, run / "3_run" / log.name)
        shutil.rmtree(run / "local_logs")
    shutil.rmtree(run / "workflow", ignore_errors=True)  # duplicate of 2_workflow
    protocol = json.loads(meta_path.read_text()).get("protocol", "")
    if protocol and (REPO / protocol).exists():
        shutil.copy(REPO / protocol, run / "1_input" / "protocol.md")
    print(f"migrated {run.name}")
