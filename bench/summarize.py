# /// script
# requires-python = ">=3.12"
# ///
"""Summarize every agent run in bench/results/ and write bench/RESULTS.md.

    uv run bench/summarize.py            # all runs
    uv run bench/summarize.py --level 1  # one level

For each attempt folder it writes into 4_eval/:
  trace.txt   the decisions that matter, from the last local run log: steps in order, operator prompts and
              answers, errors, the RESULT line. Compare two runs with `diff a/trace.txt b/trace.txt`.
  check.json  the level's checker (bench/checks/level_<N>.py), if there is one.
  metrics.json  completed, local runs, minutes, tokens.
"""

import argparse
import importlib.util
import json
import re
from pathlib import Path

BENCH = Path(__file__).resolve().parent
RESULTS = BENCH / "results"

LINE = re.compile(r"^\d\d:\d\d:\d\d\.\d+ \| (\w+)\s*\| (Task|Flow) run '([^']*)' - (.*)$")


def last_local_log(run: Path) -> Path | None:
    logs = sorted((run / "3_run").glob("*.log")) if (run / "3_run").is_dir() else []
    return logs[-1] if logs else None


def trace(log: Path) -> list[str]:
    """Compact, comparable sequence: step starts, operator lines, warnings/errors, RESULT, exit code."""
    out, seen_tasks = [], set()
    for raw in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if raw.startswith("# exit code"):
            out.append(raw.lstrip("# "))
            continue
        m = LINE.match(raw)
        if not m:
            continue
        level, kind, name, msg = m.groups()
        if "prefect" in msg.lower() and level != "ERROR":
            continue
        if kind == "Task":
            step = re.sub(r"-[0-9a-f]{3}$", "", name)
            if name not in seen_tasks:
                seen_tasks.add(name)
                out.append(f"STEP  {step.removeprefix('Step: ')}")
            if level in ("WARNING", "ERROR"):
                out.append(f"  {level} {msg[:160]}")
            continue
        if msg.startswith("Beginning subflow run"):
            out.append(f"PHASE {msg.split('for flow ')[-1].strip(chr(39)).removeprefix('Phase: ')}")
        elif msg.startswith(("OPERATOR ACTION REQUIRED", "LOCAL OPERATOR")):
            out.append(f"OPER  {msg[:200]}")
        elif msg.startswith("RESULT "):
            out.append(f"RESULT {msg[7:][:200]}{'...' if len(msg) > 207 else ''}")
        elif level in ("WARNING", "ERROR") or "Finished in state Failed" in msg:
            out.append(f"{level} {msg[:160]}")
    return out


def checker(level: str):
    path = BENCH / "checks" / f"level_{level}.py"
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(f"level_{level}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.check


def tokens(run: Path) -> tuple[int, int, int]:
    path = run / "5_agent" / "usage.json"
    if not path.exists():
        return 0, 0, 0
    reqs = json.loads(path.read_text())["requests"]
    return (sum(r["input_tokens"] for r in reqs), sum(r["output_tokens"] for r in reqs), len(reqs))


def minutes(meta: dict) -> float:
    from datetime import datetime

    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return (datetime.strptime(meta["ended"], fmt) - datetime.strptime(meta["started"], fmt)).total_seconds() / 60


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--level")
    args = parser.parse_args()

    rows = []
    for run in sorted(p for p in RESULTS.iterdir() if (p / "meta.json").exists() and (p / "1_input").is_dir()):
        meta = json.loads((run / "meta.json").read_text())
        if args.level and str(meta.get("level")) != args.level:
            continue
        log = last_local_log(run)
        n_logs = len(list((run / "3_run").glob("*.log"))) if (run / "3_run").is_dir() else 0
        ev = run / "4_eval"
        ev.mkdir(exist_ok=True)
        completed = bool(log) and log.read_text().rstrip().endswith("# exit code: 0")
        if log:
            (ev / "trace.txt").write_text("\n".join(trace(log)) + "\n")
        check_txt = "no checker"
        check_fn = checker(str(meta.get("level")))
        if check_fn and log:
            result = check_fn(run, log)
            (ev / "check.json").write_text(json.dumps(result, indent=2) + "\n")
            failed = [k for k, v in result.items() if not v["ok"]]
            check_txt = f"{len(result) - len(failed)}/{len(result)}" + (f" (fail: {', '.join(failed)})" if failed else "")
        t_in, t_out, n_req = tokens(run)
        (ev / "metrics.json").write_text(json.dumps({
            "completed": completed, "local_runs": n_logs, "minutes": round(minutes(meta), 2),
            "input_tokens": t_in, "output_tokens": t_out, "requests": n_req, "checks": check_txt,
            "invalid": meta.get("invalid")}, indent=2) + "\n")
        if meta.get("invalid"):
            check_txt = f"INVALID ({meta['invalid'][:60]}...)"
        rows.append(
            f"| {run.name} | {meta['version']} | {meta.get('level')} | {meta['stage']} | "
            f"{'yes' if completed else 'NO'} | {check_txt} | {n_logs} | {minutes(meta):.1f} | "
            f"{t_in / 1e6:.2f} M / {t_out / 1e3:.1f} k / {n_req} |"
        )

    table = (
        "# Agent runs (generated by `uv run bench/summarize.py`; do not edit)\n\n"
        "| Run | Version | Level | Stage | Completed | Checks | Local runs | Minutes | Tokens in / out / requests |\n"
        "|---|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n"
    )
    (BENCH / "RESULTS.md").write_text(table)
    print(table)


if __name__ == "__main__":
    main()
