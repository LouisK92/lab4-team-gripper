"""Baseline for one wavelength: standard pulse ideas x target sizes (coarse), ablator materials, the K-knot
uniform approximation of the best standard designs, and scoring-zoning verification of the top designs.
Every run goes to db/runs.sqlite.

usage: python scripts/baseline.py 351
"""

import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import db, pulse, runner, space  # noqa: E402
from mf.config import energy_target_mj  # noqa: E402

WL = int(sys.argv[1]) if len(sys.argv) > 1 else 351
# v1/v2 had pulse tables truncated by MULTI's 80-char lines (flagged 'corrupt' in the DB); v3 = fixed decks
TAG = sys.argv[2] if len(sys.argv) > 2 else "v3"
import subprocess  # noqa: E402
if subprocess.run([sys.executable, str(Path(__file__).with_name("selftest.py"))]).returncode:
    sys.exit("selftest failed: not running MULTI")
con = db.connect()


CID = None   # campaign of the current section (set before each items() call)


def items(name, plist):
    out = []
    for q in plist:
        try:
            out.append((name, q, space.make_design(name, q, WL)))
        except (pulse.PulseError, ValueError) as e:
            db.insert_invalid(con, CID, "standard", WL, name, q, str(e))   # infeasible settings are kept too
            print(f"  invalid {name} R={q.get('r_dt_um')}: {e}")
    return out


# 1) standard ideas x target size x Be thickness
cid = db.campaign(con, f"{WL}-baseline-standard-{TAG}", WL, "std:*|1L",
                  description="Standard pulse ideas with default shape parameters x R_DT x Be thickness, coarse zoning")
CID = cid
jobs = []
for fam, r, th in itertools.product(pulse.FAMILIES, (300, 500, 700, 900, 1200), (20, 50, 100)):
    jobs += items(f"std:{fam}|1L", [{"r_dt_um": r, "abl_mat": "Be", "abl_um": th, "abl_rho_frac": 1.0}])
print(f"[1] {len(jobs)} standard-idea runs")
rows = runner.run_batch(jobs, cid, "standard")

ok = sorted([r for r in rows if r["score"] is not None], key=lambda r: -r["score"])
print("\nTop 10 standard designs:")
for r in ok[:10]:
    print(f"  {r['score']:.4f} g/cm2  {r['parametrization']:<28} {r['params']}")

# 2) ablator material at the best size (W: family B; C graphite: family A)
best = ok[0]["params"]
cid2 = db.campaign(con, f"{WL}-baseline-ablator-{TAG}", WL, "std:*|1L", parent=f"{WL}-baseline-standard-{TAG}",
                   description="Ablator material/thickness at the best standard design's size and pulse family")
fam_best = ok[0]["parametrization"]
CID = cid2
mats = [("Be", t) for t in (10, 30, 70)] + [("W", t) for t in (2, 5, 10)] + [("C", t) for t in (20, 50, 100)]
jobs = items(fam_best, [{**best, "abl_mat": m, "abl_um": t} for m, t in mats])
print(f"\n[2] {len(jobs)} ablator runs on {fam_best}, R_DT={best['r_dt_um']}")
rows2 = runner.run_batch(jobs, cid2, "standard")

# 3) standard ideas expressed in the general parametrization (knots_uniform K=16) for the top-5 designs
cid3 = db.campaign(con, f"{WL}-baseline-ku-projection-{TAG}", WL, "ku:K|1L", parent=f"{WL}-baseline-standard-{TAG}",
                   description="Top standard designs projected onto knots_uniform K=16/24/32: does rhoR survive?")
CID = cid3
jobs = []
import numpy as np
for r in ok[:3]:
    d = space.make_design(r["parametrization"], r["params"], WL)
    for K in (16, 24, 32):
        fit, err = pulse.fit_uniform(d.pulse, K, E=energy_target_mj(WL))
        if len(fit.t) != K + 2:
            print(f"  skip K={K}: knots merged ({len(fit.t)})")
            continue
        u = np.log10(np.maximum(fit.p[1:-1], 1e-4) / 330.0)
        q = {"t_end": float(fit.t[-1]), **{f"u{i + 1}": float(v) for i, v in enumerate(u)},
             **{k: v for k, v in r["params"].items() if not k.startswith("p_")},
             "_projected_from": r["parametrization"], "_rel_L1": round(err["rel_L1"], 4)}
        jobs += items(f"ku:{K}|1L", [q])
        print(f"  {r['parametrization']} {r['params']['r_dt_um']} -> ku{K} rel L1 {err['rel_L1']:.3f}")
rows3 = runner.run_batch(jobs, cid3, "standard")

# 4) verify the top 3 (all campaigns) at scoring zoning
cid4 = db.campaign(con, f"{WL}-baseline-verify-{TAG}", WL, "mixed", parent=f"{WL}-baseline-standard-{TAG}",
                   description="Top designs re-run with the organizers' scoring zoning")
top = con.execute("SELECT parametrization, params_json FROM runs WHERE wavelength_nm=? AND status='ok' "
                  "AND zoning='coarse' ORDER BY score_rhor DESC LIMIT 3", (WL,)).fetchall()
jobs = [(t["parametrization"], json.loads(t["params_json"]),
         space.make_design(t["parametrization"], json.loads(t["params_json"]), WL, zoning="scoring")) for t in top]
print(f"\n[4] verifying {len(jobs)} designs at scoring zoning")
runner.run_batch(jobs, cid4, "verify")
