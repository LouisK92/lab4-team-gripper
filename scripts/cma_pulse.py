"""Free-shape pulse refinement with CMA-ES, warm-started from a known-good design.

usage: python scripts/cma_pulse.py <wavelength> <base_run_id> <tag> [--K 20] [--gens 25] [--pop 14] [--sigma 0.25]

The base design's pulse is projected onto `knots_uniform` with K knots (the general parametrization); CMA-ES then
searches  t_end, u1..uK (log10 P/Pmax), r_dt_um, abl_um  (ablator material/density fixed from the base).
Variables are normalized so one unit = a natural step: 1 decade of power, 1 ns, 100 um, 20 um.
Every evaluation is a normal DB run (campaign <wl>-<tag>-cma-ku<K>, source 'cma'), so the whole trajectory seeds
later SDM-1 campaigns on the same parametrization. Failed/invalid designs score 0.
"""

import json
import sys
from pathlib import Path

import cma
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import config, db, pulse, runner, space  # noqa: E402

a = sys.argv[1:]
WL, BASE_ID, TAG = int(a[0]), int(a[1]), a[2]
opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d  # noqa: E731
K, GENS, POP, SIGMA = opt("--K", 20), opt("--gens", 25), opt("--pop", 14), opt("--sigma", 0.25)

con = db.connect()
row = con.execute("SELECT parametrization, params_json, score_rhor FROM runs WHERE id = ?", (BASE_ID,)).fetchone()
base_q = {k: v for k, v in json.loads(row["params_json"]).items() if not k.startswith("_")}
base_d = space.make_design(row["parametrization"], base_q, WL)
fit, err = pulse.fit_uniform(base_d.pulse, K, E=config.energy_target_mj(WL) * base_q.get("e_frac", 1.0))
u0 = np.log10(np.maximum(fit.p[1:-1], 1e-4 * config.P_MAX_TW) / config.P_MAX_TW)
PAR = f"ku:{K}|1L"
FIXED = {k: base_q[k] for k in ("abl_mat", "abl_rho_frac", "e_frac", "iheation", "inegpre", "alphal") if k in base_q}
SCALE = np.array([1.0] + [1.0] * K + [100.0, 20.0])          # t_end [ns], u [decades], r_dt [um], abl [um]
LO = np.array([3.0] + [-4.0] * K + [300.0, 10.0])
HI = np.array([15.0] + [0.0] * K + [1500.0, 200.0])
x0 = np.concatenate([[fit.t[-1]], u0, [base_q["r_dt_um"], base_q["abl_um"]]])
print(f"base #{BASE_ID} {row['parametrization']} rhoR={row['score_rhor']:.4f}; projected onto {PAR} (rel L1 "
      f"{err['rel_L1']:.3f}), fixed {FIXED}")


def to_params(x):
    x = np.clip(x, LO, HI)
    q = {"t_end": float(x[0]), **{f"u{i + 1}": float(x[1 + i]) for i in range(K)},
         "r_dt_um": float(x[K + 1]), "abl_um": float(x[K + 2]), **FIXED}
    return q


cid = db.campaign(con, f"{WL}-{TAG}-cma-ku{K}", WL, PAR,
                  None, {"base_run": BASE_ID, **FIXED},
                  description=f"CMA-ES on knots_uniform K={K} + R_DT + ablator thickness, warm start from #{BASE_ID}")
es = cma.CMAEvolutionStrategy(x0 / SCALE, SIGMA, {"popsize": POP, "bounds": [list(LO / SCALE), list(HI / SCALE)],
                                                  "seed": 20261201, "verbose": -9})
# generation 0 includes the exact projection of the base design
best = (-1.0, None)
for gen in range(GENS):
    X = es.ask()
    if gen == 0:
        X[0] = x0 / SCALE
    items, idx_of, scores = [], [], [0.0] * len(X)
    for i, xn in enumerate(X):
        q = {**to_params(np.asarray(xn) * SCALE), "_cma_gen": gen}
        try:
            items.append((PAR, q, space.make_design(PAR, q, WL)))
            idx_of.append(i)
        except (pulse.PulseError, ValueError) as e:
            db.insert_invalid(con, cid, "cma", WL, PAR, q, str(e))
    res = runner.run_batch(items, cid, "cma", verbose=False, dedupe=False)
    by_params = {json.dumps(r["params"], sort_keys=True): r for r in res}
    for i, (par, q, _) in zip(idx_of, items):
        r = by_params[json.dumps(q, sort_keys=True)]
        scores[i] = r["score"] or 0.0
        if scores[i] > best[0]:
            best = (scores[i], r["run_id"])
    es.tell(X, [-s for s in scores])
    print(f"gen {gen:3d}: max {max(scores):.4f} mean {np.mean(scores):.4f} | best so far {best[0]:.4f} "
          f"(run #{best[1]}) sigma {es.sigma:.3f}", flush=True)
print(f"done. best {best[0]:.4f} run #{best[1]}")
