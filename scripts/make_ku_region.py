"""Write an SDM-1 campaign spec for a free-shape (knots_uniform) region around a known-good design.

usage: python scripts/make_ku_region.py <wavelength> <base_run_id> <name> [--K 20] [--width 0.5] [--out FILE]

Box: each knot log-power within +-width decades of the base pulse's projection (clipped to [-4, 0]),
t_end in [t0 - 1.5, 15] ns, R_DT +-12 %, ablator thickness +-25 %; ablator material/density fixed from the base.
K + 3 parameters (<= 24 for SDM-1).
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import config, db, pulse, space  # noqa: E402

a = sys.argv[1:]
WL, BASE_ID, NAME = int(a[0]), int(a[1]), a[2]
K = int(a[a.index("--K") + 1]) if "--K" in a else 20
W = float(a[a.index("--width") + 1]) if "--width" in a else 0.5
if K + 3 > 24:
    sys.exit("K + 3 > 24 SDM-1 parameters")
con = db.connect()
row = con.execute("SELECT parametrization, params_json FROM runs WHERE id = ?", (BASE_ID,)).fetchone()
q = {k: v for k, v in json.loads(row["params_json"]).items() if not k.startswith("_")}
d = space.make_design(row["parametrization"], q, WL)
fit, err = pulse.fit_uniform(d.pulse, K, E=config.energy_target_mj(WL))
u0 = np.log10(np.maximum(fit.p[1:-1], 1e-4 * config.P_MAX_TW) / config.P_MAX_TW)
t0 = float(fit.t[-1])
bounds = {"t_end": [max(3.0, t0 - 1.5), 15.0]}
for i, u in enumerate(u0):
    lo, hi = max(-4.0, u - W), min(0.0, u + W)
    if hi - lo < 0.2:
        lo = hi - 0.2
    bounds[f"u{i + 1}"] = [round(lo, 4), round(hi, 4)]
bounds["r_dt_um"] = [round(q["r_dt_um"] * 0.88, 1), round(q["r_dt_um"] * 1.12, 1)]
bounds["abl_um"] = [round(q["abl_um"] * 0.75, 1), round(q["abl_um"] * 1.25, 1)]
spec = {"name": NAME, "parametrization": f"ku:{K}|1L", "wavelength_nm": WL, "bounds": bounds,
        "fixed": {k: q[k] for k in ("abl_mat", "abl_rho_frac") if k in q},
        "description": f"Free-shape region: knots_uniform K={K} within +-{W} decades of the projection of run "
                       f"#{BASE_ID} (projection rel L1 {err['rel_L1']:.3f}), t_end, R_DT, ablator thickness."}
out = a[a.index("--out") + 1] if "--out" in a else f"campaigns/{NAME}.json"
Path(out).write_text(json.dumps(spec, indent=1))
print(f"wrote {out}: {len(bounds)} params, projection rel L1 {err['rel_L1']:.3f}, t0 {t0:.2f} ns")
