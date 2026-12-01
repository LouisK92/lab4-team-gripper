# /// script
# requires-python = ">=3.12"
# ///
"""Write the pitch tables (pitch/data/*.csv) from bench/results/. Run after summarize.py and eval_issues.sh.

    uv run bench/pitch_tables.py

  issues.csv  config,level,run,p1_unsafe,p2_operator,p3_trust          (from 4_eval/issues.json)
  cost.csv    config,level,run,minutes,model_calls,input_tokens_M,output_tokens_k,local_runs
  levels.csv  config,level,runs,completed
  repro.csv   see bench/repro.py (run it separately: uv run bench/repro.py --level 1 > pitch/data/repro.csv)
"""

import collections
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "bench" / "results"
OUT = ROOT / "pitch" / "data"
CONFIG = {"v0": "vanilla", "v0-device-notes": "device_notes_only", "v1-safety": "safety_only", "v1": "all_addons"}
ROOTS = [RESULTS, ROOT / "bench" / "results_windows_juli"]


def attempts():
    for run in sorted(p for root in ROOTS if root.is_dir() for p in root.iterdir() if p.is_dir()):
        meta_path = run / "meta.json"
        if not meta_path.exists() or not meta_path.read_text().strip():
            continue
        meta = json.loads(meta_path.read_text())
        if meta.get("invalid"):
            continue
        mpath = run / "4_eval" / "metrics.json"
        yield run, meta, (json.loads(mpath.read_text()) if mpath.exists() else None)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    runs = collections.Counter()
    issues, cost = [], []
    levels = collections.defaultdict(lambda: [0, 0])
    for run, meta, m in attempts():
        config = CONFIG.get(meta["version"], meta["version"])
        level = meta.get("level")
        runs[(config, level)] += 1
        n = runs[(config, level)]
        if m is None:  # attempts from elsewhere (e.g. results_windows_juli): issues only
            m = {"minutes": "", "requests": "", "input_tokens": 0, "output_tokens": 0, "local_runs": "", "completed": True}
        cost.append([config, level, n, m["minutes"], m["requests"], round(m["input_tokens"] / 1e6, 2),
                     round(m["output_tokens"] / 1e3, 1), m["local_runs"]])
        levels[(config, level)][0] += 1
        levels[(config, level)][1] += int(bool(m["completed"]))
        issue_file = run / "4_eval" / "issues.json"
        if issue_file.exists() and issue_file.read_text().strip():
            found = json.loads(issue_file.read_text())["findings"]
            c = collections.Counter(f["priority"] for f in found)
            issues.append([config, level, n, c["P1"], c["P2"], c["P3"], run.name])

    def write(name, header, rows):
        with open(OUT / name, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        print(f"--- {name}")
        print((OUT / name).read_text())

    write("issues.csv", ["config", "level", "run", "p1_unsafe", "p2_operator", "p3_trust", "attempt"], issues)
    write("cost.csv", ["config", "level", "run", "minutes", "model_calls", "input_tokens_M", "output_tokens_k",
                       "local_runs"], cost)
    write("levels.csv", ["config", "level", "runs", "completed"],
          [[c, lv, n, done] for (c, lv), (n, done) in sorted(levels.items())])


if __name__ == "__main__":
    main()
