"""Physics-intuition guesses added to every optimization batch (source 'guess', rationale in params['_why']).

Generators work on the campaign's current history (params + scores) inside the SDM-1 box:
  extrapolate  best + a (best - 2nd best): continue the last improving direction
  crossover    mean of the top-3: optima often lie between good designs
  smooth       3-point moving average of the pulse knots/corrections of the best (real optima are smooth;
               zig-zags are often fitted noise)
  hydro_scale  R_DT and the pulse time scale (p_tc or t_end) scaled together by (1 +- d): keeps shock timing
  thinner      ablator thickness -5 % (sensitivity study: thinner Be helped around the optimum)
Everything is clipped to the box; categorical params are taken from the best.
"""

from __future__ import annotations

import re

import numpy as np

KNOT = re.compile(r"^(c|u)(\d+)$")


def _clip(q: dict, sp: list) -> dict:
    out = dict(q)
    for d in sp:
        if d["type"] in ("continuous", "integer") and d["name"] in out:
            v = min(max(float(out[d["name"]]), d["low"]), d["high"])
            out[d["name"]] = int(round(v)) if d["type"] == "integer" else v
    return out


def _cont(sp):
    return [d["name"] for d in sp if d["type"] == "continuous"]


def generate(history: list[dict], sp: list, n: int, call_index: int) -> list[dict]:
    """history: [{"params", "value"}] (value None = failed). Returns <= n params dicts with '_why'."""
    ok = sorted([h for h in history if h["value"] is not None], key=lambda h: -h["value"])
    if not ok:
        return []
    best = ok[0]["params"]
    names = _cont(sp)
    out = []

    def add(q, why):
        q = _clip({**best, **q}, sp)
        q["_why"] = why
        if all(any(abs(q.get(k, 0) - o.get(k, 0)) > 1e-9 for k in names) for o in out) and \
                any(abs(q.get(k, 0) - best.get(k, 0)) > 1e-9 for k in names):
            out.append(q)

    gens = []
    if len(ok) >= 2:
        second = ok[1]["params"]
        for a in (0.5, 1.0):
            gens.append(({k: best[k] + a * (best[k] - second[k]) for k in names},
                         f"extrapolate best + {a} x (best - 2nd): continue the last improving direction"))
    if len(ok) >= 3:
        gens.append(({k: float(np.mean([h["params"][k] for h in ok[:3]])) for k in names},
                     "crossover: mean of the top-3 designs"))
    knots = sorted([k for k in names if KNOT.match(k)], key=lambda k: (k[0], int(KNOT.match(k).group(2))))
    if len(knots) >= 3:
        v = np.array([best[k] for k in knots])
        sm = v.copy()
        sm[1:-1] = (v[:-2] + v[1:-1] + v[2:]) / 3
        gens.append(({k: float(x) for k, x in zip(knots, sm)},
                      "smooth the best pulse knots (3-point mean): real optima are smooth"))
    tkey = "p_tc" if "p_tc" in names else ("t_end" if "t_end" in names else None)
    if "r_dt_um" in names and tkey:
        for dlt in (0.02, -0.02):
            gens.append(({"r_dt_um": best["r_dt_um"] * (1 + dlt), tkey: best[tkey] * (1 + dlt)},
                         f"hydro-similar: R_DT and {tkey} x {1 + dlt:.2f} together (keeps shock timing)"))
    elif "r_dt_um" in names:
        for dlt in (0.015, -0.015):
            gens.append(({"r_dt_um": best["r_dt_um"] * (1 + dlt)}, f"R_DT x {1 + dlt:.3f} (sharp size optimum)"))
    if "abl_um" in names:
        gens.append(({"abl_um": best["abl_um"] * 0.95}, "ablator -5 % (sensitivity: thinner Be helped)"))
    # rotate so different heuristics get their turn across calls
    if gens:
        start = (call_index * n) % len(gens)
        for g in gens[start:] + gens[:start]:
            if len(out) >= n:
                break
            add(*g)
    return out
