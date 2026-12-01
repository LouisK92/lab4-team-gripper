"""Run designs through MULTI-IFE (in parallel), evaluate, and record every run in the database."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
import uuid
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from . import config, db, metrics
from .deck import Design, build_deck, cell_masses, _zones


def run_design(design: Design, timeout_s: float = 1800, keep: bool = False) -> dict:
    """Validate, run, evaluate one design. Never raises for physics/code problems: returns a status."""
    violations = design.check()
    if violations:
        return {"status": "invalid", "violations": violations}
    deck = build_deck(design)
    rd = config.WORK_DIR / f"{time.strftime('%H%M%S')}_{uuid.uuid4().hex[:8]}"
    rd.mkdir(parents=True)
    (rd / "tables").symlink_to(config.TABLES_DIST)
    (rd / "lib").symlink_to(config.TABLES_LIB)
    (rd / "fort.12").write_text(deck)
    t0 = time.time()
    res = {"deck": deck, "run_dir": str(rd)}
    try:
        with open(rd / "screen.out", "w") as so:
            p = subprocess.run([str(config.MULTI_BIN)], cwd=rd, stdout=so, stderr=subprocess.STDOUT,
                               timeout=timeout_s)
        res["runtime_s"] = time.time() - t0
        screen = (rd / "screen.out").read_text(errors="replace")
        if "ERROR" in screen or p.returncode != 0:
            err = screen[screen.find("ERROR"):][:300] if "ERROR" in screen else f"exit {p.returncode}"
            steps = re.findall(r"^\s+(\d+)\s+([0-9.E+-]+)\s+([0-9.E+-]+)\s+[0-9.E+-]+\s*$", screen, re.M)
            if steps:
                err += f" at t={float(steps[-1][1]) * 1e9:.3f} ns (step {steps[-1][0]})"
            res.update(status="failed", error=err)
        else:
            nfuel = _zones(design)[0][2]
            diag = metrics.evaluate(rd, nfuel, cell_masses(design))
            res["diagnostics"] = diag
            res["status"] = "ok"
            post = []
            if diag["e_laser_mj"] > config.ENERGY_MJ[design.wavelength_nm] * (1 + config.ENERGY_TOL):
                post.append(f"MULTI incident energy {diag['e_laser_mj']:.4f} MJ > budget")
            if diag["t_end_ns"] < design.texit_s * 1e9 * 0.999:
                post.append(f"run stopped at {diag['t_end_ns']:.2f} ns before texit")
            if abs(diag["mass_check_dt_peak"]) > 5e-3:
                post.append(f"DT mass check at peak off by {diag['mass_check_dt_peak']:.2e}")
            if post:   # energy over budget -> invalid design; early stop -> failed run
                bad = "stopped" in " ".join(post)
                res.update(status="failed" if bad else ("invalid" if "budget" in " ".join(post) else "ok"),
                           violations=post)
    except subprocess.TimeoutExpired:
        res.update(status="failed", error=f"timeout {timeout_s}s", runtime_s=time.time() - t0)
    except Exception as e:  # parsing problems etc.
        res.update(status="failed", error=f"{type(e).__name__}: {e}", runtime_s=time.time() - t0)
    if not keep:
        shutil.rmtree(rd, ignore_errors=True)
    return res


def _job(design: Design, timeout_s: float):
    return run_design(design, timeout_s)


POOL_SIZE = min(14, max(1, (os.cpu_count() or 2) - 2))   # 16 cores; ~150 MB per worker since the mmap parser


def run_batch(items, campaign_id: int, source: str, workers: int | None = None, timeout_s: float = 1800,
              dedupe: bool = True, verbose: bool = True) -> list[dict]:
    """items: list of (parametrization, params, Design[, source]). Runs in ONE parallel pool, records every run
    (an item's own source overrides `source`), returns rows."""
    con = db.connect()
    workers = workers or POOL_SIZE
    out, todo = [], []
    for it in items:
        par, params, d = it[:3]
        src = it[3] if len(it) > 3 else source
        hit = db.find_by_key(con, d.key()) if dedupe else None
        if hit is not None and hit["status"] != "failed":
            out.append({"run_id": hit["id"], "cached": True, "score": hit["score_rhor"], "status": hit["status"],
                        "params": params, "parametrization": par, "source": src})
        else:
            todo.append((par, params, d, src))
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(_job, d, timeout_s): (par, params, d, src) for par, params, d, src in todo}
        for f in as_completed(futs):
            par, params, d, src = futs[f]
            res = f.result()
            rid = db.insert_run(con, campaign_id, src, par, params, d, res)
            score = (res.get("diagnostics") or {}).get("score_rhor") if res["status"] == "ok" else None
            row = {"run_id": rid, "cached": False, "score": score, "status": res["status"], "params": params,
                   "parametrization": par, "source": src, "error": res.get("error"), "violations": res.get("violations"),
                   "runtime_s": res.get("runtime_s")}
            out.append(row)
            if verbose:
                s = f"{score:.4f}" if score is not None else "-"
                print(f"  run {rid:5d} {par:<28} {res['status']:<8} rhoR={s} g/cm2 "
                      f"({res.get('runtime_s') or 0:.0f}s) {res.get('error') or ''}"
                      f"{'; '.join(res.get('violations') or [])}", flush=True)
    con.close()
    return out
