"""Run an SDM-1 campaign on one sub-area of the design space.

usage: python scripts/sdm_campaign.py <campaign-spec.json> [--calls N] [--dry-run]

Spec (JSON): {"name", "parametrization", "wavelength_nm", "bounds": {param: [lo, hi] | [lo, hi, "log"] | [choices]},
              "fixed": {param: value}, "parent": optional campaign name, "description": str}
--dry-run builds the history and prints the request size without calling SDM-1.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import db, sdm1, space  # noqa: E402

spec = json.loads(Path(sys.argv[1]).read_text())
calls = int(sys.argv[sys.argv.index("--calls") + 1]) if "--calls" in sys.argv else 1
bounds = {k: (v if isinstance(v[0], str) and v[0] != "int" else tuple(v)) for k, v in spec["bounds"].items()}

if "--dry-run" in sys.argv:
    sp = space.sdm_space(bounds)
    hist = sdm1.select_history(db.connect(), spec["parametrization"], spec["wavelength_nm"], sp, spec["fixed"])
    print(f"{len(sp)} params, history {len(hist)} rows, best in history "
          f"{max([h['value'] for h in hist if h['value'] is not None], default=None)}")
    print(json.dumps(sp, indent=1))
    sys.exit(0)

if "seed" in spec and "--no-seed" not in sys.argv:
    # known-good start: the centre design + n small Gaussian perturbations (sigma = fraction of the box width)
    import numpy as np
    from mf import pulse, runner
    con = db.connect()
    cid = db.campaign(con, spec["name"], spec["wavelength_nm"], spec["parametrization"], space.sdm_space(bounds),
                      spec["fixed"], spec.get("parent"), spec.get("description", ""))
    sd = spec["seed"]
    rng = np.random.default_rng(sd.get("rng", 1))
    items = []
    for i in range(sd.get("n", 15) + 1):
        q = {**spec["fixed"], **sd["center"], "_seed": i}
        if i > 0:
            for k, b in bounds.items():
                if isinstance(b, tuple) and not isinstance(b[0], str):
                    q[k] = float(np.clip(q[k] + rng.normal() * sd.get("sigma_frac", 0.1) * (b[1] - b[0]), b[0], b[1]))
        try:
            items.append((spec["parametrization"], q, space.make_design(spec["parametrization"], q, spec["wavelength_nm"])))
        except (pulse.PulseError, ValueError) as e:
            db.insert_invalid(con, cid, "seed", spec["wavelength_nm"], spec["parametrization"], q, str(e))
    print(f"seeding {len(items)} known-good + neighbours")
    runner.run_batch(items, cid, "seed", verbose=False)

print("SDM-1 usage before:", sdm1.usage())
sdm1.run_campaign(spec["name"], spec["parametrization"], spec["wavelength_nm"], bounds, spec["fixed"], calls,
                  parent=spec.get("parent"), description=spec.get("description", ""),
                  hand_guesses=spec.get("guesses"), n_auto_guesses=spec.get("n_auto_guesses", 3))
print("SDM-1 usage after:", sdm1.usage())
