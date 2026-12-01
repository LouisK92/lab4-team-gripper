# /// script
# requires-python = ">=3.12"
# ///
"""Reproducibility: how different are the workflows that repeated attempts wrote?

    uv run bench/repro.py --level 1          # prints a CSV row per attempt + distinct counts per version

From each attempt's 2_workflow/*.py (AST, not text) it extracts:
  steps       the set of device commands called: `<feature>_controller.<command>` (e.g. clamp_controller.secure)
  params      those commands with their literal keyword arguments (e.g. start_for_time speed=500 acceleration=5)
  errors      the error-handling shape: number of try/finally, try/except, and whether the shaker is stopped
              before the clamp is released on failure
Two attempts are "the same" in a category when their signatures are equal.
"""

import argparse
import ast
import collections
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"


def signature(workflow: Path) -> dict:
    steps, params, n_finally, n_except = set(), set(), 0, 0
    stop_before_release = False
    for path in sorted(workflow.rglob("*.py")):
        try:
            tree = ast.parse(path.read_text())
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Try):
                n_finally += bool(node.finalbody)
                n_except += len(node.handlers)
                body = ast.unparse(node)
                if "stop" in body and "release" in body and body.find("stop") < body.rfind("release"):
                    stop_before_release = True
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                owner = node.func.value
                if isinstance(owner, ast.Attribute) and owner.attr.endswith(("_controller", "_service", "_provider")):
                    cmd = f"{owner.attr}.{node.func.attr}"
                    steps.add(cmd)
                    lits = sorted(
                        f"{k.arg}={ast.unparse(k.value)}" for k in node.keywords
                        if k.arg and isinstance(k.value, ast.Constant)
                    )
                    params.add(cmd + "(" + ",".join(lits) + ")")
    return {
        "steps": sorted(steps),
        "params": sorted(params),
        "errors": f"finally={n_finally},except={n_except},stop_before_release={stop_before_release}",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--level", required=True)
    args = parser.parse_args()

    by_version: dict[str, list[dict]] = collections.defaultdict(list)
    print("attempt,version,n_steps,steps_sig,params_sig,errors")
    for run in sorted(RESULTS.iterdir()):
        meta_path = run / "meta.json"
        if not meta_path.exists() or not (run / "2_workflow").is_dir():
            continue
        meta = json.loads(meta_path.read_text() or "{}")
        if str(meta.get("level")) != args.level or meta.get("invalid"):
            continue
        sig = signature(run / "2_workflow")
        by_version[meta["version"]].append(sig)
        print(f"{run.name},{meta['version']},{len(sig['steps'])},{hash(tuple(sig['steps'])) % 10000},"
              f"{hash(tuple(sig['params'])) % 10000},\"{sig['errors']}\"")

    print("\nversion,n_runs,distinct_step_sequences,distinct_parameter_sets,distinct_error_handling")
    for version, sigs in sorted(by_version.items()):
        def distinct(key: str) -> int:
            return len({json.dumps(s[key]) for s in sigs})
        print(f"{version},{len(sigs)},{distinct('steps')},{distinct('params')},{distinct('errors')}")


if __name__ == "__main__":
    main()
