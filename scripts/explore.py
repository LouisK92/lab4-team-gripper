"""Seed from a known-good design, then learn the impact of every parameter around it.

usage: python scripts/explore.py <wavelength> <base_run_id> <tag> [--lhs N] [--skip-oat] [--skip-lhs]

Phase 1  one-at-a-time (OAT) scans of every parameter around the base design (campaign <wl>-<tag>-oat)
Phase 2  joint Latin-hypercube sample in a box around the base (campaign <wl>-<tag>-lhs), same parametrization
         as the base so every run also seeds later SDM-1 campaigns on that box
Analysis OAT main effects + quadratic ridge fit of the LHS (standardized main effects, curvature, interactions)
         -> results/<wl>-<tag>-sensitivity.{md,json,png}
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import db, pulse, runner, space  # noqa: E402

args = sys.argv[1:]
WL, BASE_ID, TAG = int(args[0]), int(args[1]), args[2]
N_LHS = int(args[args.index("--lhs") + 1]) if "--lhs" in args else 160
OUT = Path(__file__).resolve().parents[1] / "results"
con = db.connect()

base_row = con.execute("SELECT parametrization, params_json, score_rhor, zoning FROM runs WHERE id = ?",
                       (BASE_ID,)).fetchone()
PAR = base_row["parametrization"]
BASE = {k: v for k, v in json.loads(base_row["params_json"]).items() if not k.startswith("_")}
BASE = space.full_params(PAR, BASE)
print(f"base #{BASE_ID} {PAR} ({base_row['zoning']} rhoR {base_row['score_rhor']:.4f}): {BASE}")


def build(par, q, cid, source):
    try:
        return [(par, q, space.make_design(par, q, WL))]
    except (pulse.PulseError, ValueError) as e:
        db.insert_invalid(con, cid, source, WL, par, q, str(e))
        print(f"  invalid {q}: {e}")
        return []


# ----------------------------------------------------------------------------------------------- phase 1: OAT
# (kind, values): "mul" = factors of the base value, "abs" = absolute values, "cat" = categorical alternatives
OAT = {
    "p_p0": ("mul", [0.25, 0.5, 0.75, 1.33, 2.0, 3.0, 5.0]),
    "p_tc": ("mul", [0.8, 0.88, 0.94, 0.97, 1.03, 1.06, 1.12, 1.2]),
    "p_p_main": ("abs", [180.0, 220.0, 260.0, 290.0, 310.0]),
    "p_n_knots": ("abs", [10, 20, 50]),
    "r_dt_um": ("mul", [0.6, 0.75, 0.88, 0.94, 1.06, 1.12, 1.25, 1.4]),
    "abl_um": ("mul", [0.4, 0.6, 0.8, 0.9, 1.1, 1.2, 1.4, 1.8]),
    "abl_mat": ("cat", ["Be", "C"]),
    "abl_rho_frac": ("abs", [0.1, 0.2, 0.35, 0.5, 0.7, 0.85]),          # foam at the same thickness
    "foam_iso_mass": ("abs", [0.2, 0.35, 0.5, 0.7, 0.85]),             # foam at the same ablator mass
    "e_frac": ("abs", [0.85, 0.9, 0.95, 0.98]),
    "iheation": ("abs", [0]), "inegpre": ("abs", [0]), "alphal": ("abs", [0.0]),
}
W_LAYER = [0.1, 0.3, 1.0, 2.0, 4.0]                                     # um of W between DT and ablator

if "--skip-oat" not in args:
    cid = db.campaign(con, f"{WL}-{TAG}-oat", WL, PAR, None, {"base_run": BASE_ID},
                      description=f"One-at-a-time scans of every parameter around run #{BASE_ID}")
    jobs = build(PAR, {**BASE, "_oat": "base"}, cid, "oat")
    for k, (kind, vals) in OAT.items():
        for v in vals:
            q = dict(BASE)
            if k == "foam_iso_mass":
                q["abl_rho_frac"], q["abl_um"] = v, BASE["abl_um"] / v
            elif kind == "mul":
                q[k] = BASE[k] * v
            else:
                if k in BASE and q.get(k) == v:
                    continue
                q[k] = v
            q["_oat"] = f"{k}={v}"
            jobs += build(PAR, q, cid, "oat")
    par2 = PAR.replace("|1L", "|2L")
    for t in W_LAYER:
        jobs += build(par2, {**BASE, "in_mat": "W", "in_um": t, "in_rho_frac": 1.0, "_oat": f"W_inner_um={t}"},
                      cid, "oat")
    print(f"[OAT] {len(jobs)} runs")
    runner.run_batch(jobs, cid, "oat", verbose=False, dedupe=False)   # keep every scan point in this campaign

# ----------------------------------------------------------------------------------------------- phase 2: LHS
BOX = {  # around the base: (lo, hi, scale)
    "p_p0": (BASE["p_p0"] / 2, BASE["p_p0"] * 2, "log"),
    "p_tc": (BASE["p_tc"] * 0.88, BASE["p_tc"] * 1.12, "lin"),
    "p_p_main": (250.0, 330.0, "lin"),
    "r_dt_um": (BASE["r_dt_um"] * 0.75, BASE["r_dt_um"] * 1.25, "lin"),
    "abl_um": (BASE["abl_um"] * 0.65, BASE["abl_um"] * 1.35, "lin"),
    "abl_rho_frac": (0.3, 1.0, "lin"),
}
CATS = {"abl_mat": ["Be", "C"]}
if "--skip-lhs" not in args:
    rng = np.random.default_rng(20261201 + BASE_ID)
    cid = db.campaign(con, f"{WL}-{TAG}-lhs", WL, PAR,
                      [{"name": k, "low": lo, "high": hi, "log": s == "log"} for k, (lo, hi, s) in BOX.items()],
                      {"base_run": BASE_ID}, description=f"Latin hypercube ({N_LHS}) in a box around run #{BASE_ID}")
    n, keys = N_LHS, list(BOX)
    u = (np.argsort(rng.random((len(keys), n)), axis=1).T + rng.random((n, len(keys)))) / n
    jobs = []
    for i in range(n):
        q = dict(BASE)
        for j, k in enumerate(keys):
            lo, hi, s = BOX[k]
            q[k] = float(math.exp(math.log(lo) + u[i, j] * (math.log(hi) - math.log(lo)))) if s == "log" \
                else float(lo + u[i, j] * (hi - lo))
        for k, ch in CATS.items():
            q[k] = ch[i % len(ch)]
        q["_lhs"] = i
        jobs += build(PAR, q, cid, "lhs")
    print(f"[LHS] {len(jobs)} runs")
    runner.run_batch(jobs, cid, "lhs", verbose=False, dedupe=False)

# ----------------------------------------------------------------------------------------------- analysis
rep = {"base_run": BASE_ID, "base_params": BASE, "oat": {}, "lhs": {}}
lines = [f"# Sensitivity around run #{BASE_ID} ({WL} nm, {PAR})", ""]
oat_rows = con.execute("SELECT r.params_json, r.score_rhor, r.status, r.error FROM runs r JOIN campaigns c ON "
                       "c.id = r.campaign_id WHERE c.name = ?", (f"{WL}-{TAG}-oat",)).fetchall()
base_score = next((r["score_rhor"] for r in oat_rows if json.loads(r["params_json"]).get("_oat") == "base"), None)
by = {}
for r in oat_rows:
    tag = json.loads(r["params_json"]).get("_oat", "?")
    if tag == "base":
        continue
    k, _, v = tag.partition("=")
    by.setdefault(k, []).append((v, r["score_rhor"], r["status"]))
lines += [f"Base (coarse): rhoR = {base_score:.4f} g/cm2", "", "## One-at-a-time", "",
          "| parameter | base | value -> rhoR (status) | best | range |", "|---|---|---|---|---|"]
for k, vals in by.items():
    def sortkey(x):
        try:
            return float(x[0])
        except ValueError:
            return 0.0
    vals.sort(key=sortkey)
    sc = [s for _, s, _ in vals if s is not None]
    bv = BASE.get(k, "-")
    cells = ", ".join(f"{float(v):.3g}->{s:.3f}" if s is not None and v.replace('.', '').replace('-', '').isdigit()
                      else f"{v}->{s if s is None else round(s, 3)}({st})" for v, s, st in vals)
    rng_ = (max(sc + [base_score]) - min(sc + [base_score])) if sc else None
    rep["oat"][k] = {"values": vals, "range": rng_}
    lines.append(f"| {k} | {bv if not isinstance(bv, float) else round(bv, 3)} | {cells} | "
                 f"{max(sc) if sc else float('nan'):.3f} | {rng_ if rng_ is None else round(rng_, 3)} |")

lhs_rows = con.execute("SELECT r.params_json, r.score_rhor FROM runs r JOIN campaigns c ON c.id = r.campaign_id "
                       "WHERE c.name = ? AND r.status = 'ok'", (f"{WL}-{TAG}-lhs",)).fetchall()
if len(lhs_rows) > 20:
    keys = list(BOX) + ["abl_mat"]
    X, y = [], []
    for r in lhs_rows:
        q = json.loads(r["params_json"])
        row = []
        for k in BOX:
            lo, hi, s = BOX[k]
            v = math.log(q[k]) if s == "log" else q[k]
            a, b = (math.log(lo), math.log(hi)) if s == "log" else (lo, hi)
            row.append(2 * (v - a) / (b - a) - 1)           # -> [-1, 1]
        row.append(1.0 if q["abl_mat"] == "C" else -1.0)
        X.append(row)
        y.append(r["score_rhor"])
    X, y = np.array(X), np.array(y)
    m = X.shape[1]
    feats, names = [np.ones(len(X))], ["1"]
    for i in range(m):
        feats.append(X[:, i]); names.append(keys[i])
    for i in range(m - 1):
        feats.append(X[:, i] ** 2); names.append(keys[i] + "^2")
    for i in range(m):
        for j in range(i + 1, m):
            feats.append(X[:, i] * X[:, j]); names.append(f"{keys[i]}*{keys[j]}")
    A = np.array(feats).T
    lam = 1e-3 * len(y)
    coef = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ y)
    pred = A @ coef
    r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    # leave-one-out-ish check: 5-fold CV R2
    idx = np.random.default_rng(0).permutation(len(y)); folds = np.array_split(idx, 5); cv_err = 0
    for f in folds:
        tr = np.setdiff1d(idx, f)
        c = np.linalg.solve(A[tr].T @ A[tr] + lam * np.eye(A.shape[1]), A[tr].T @ y[tr])
        cv_err += ((y[f] - A[f] @ c) ** 2).sum()
    cv_r2 = 1 - cv_err / ((y - y.mean()) ** 2).sum()
    terms = sorted(zip(names[1:], coef[1:]), key=lambda t: -abs(t[1]))
    rep["lhs"] = {"n": len(y), "best": float(y.max()), "mean": float(y.mean()), "r2": float(r2),
                  "cv_r2": float(cv_r2), "terms": [(n_, float(c_)) for n_, c_ in terms],
                  "best_params": json.loads(lhs_rows[int(y.argmax())]["params_json"]), "box": BOX}
    lines += ["", f"## Joint sample (LHS, n = {len(y)}): best {y.max():.4f}, mean {y.mean():.4f}", "",
              f"Quadratic ridge fit on parameters scaled to [-1, 1]: R² = {r2:.2f}, 5-fold CV R² = {cv_r2:.2f}.",
              "Coefficient = change in rhoR (g/cm²) per half box width (linear), or curvature / interaction.", "",
              "| term | coefficient |", "|---|---|"]
    lines += [f"| {n_} | {c_:+.4f} |" for n_, c_ in terms[:15]]
    lines += ["", "Box:", ""] + [f"- {k}: [{lo:.4g}, {hi:.4g}] ({s})" for k, (lo, hi, s) in BOX.items()]

(OUT / f"{WL}-{TAG}-sensitivity.md").write_text("\n".join(lines) + "\n")
(OUT / f"{WL}-{TAG}-sensitivity.json").write_text(json.dumps(rep, indent=1, default=str))
print("\n".join(lines))
