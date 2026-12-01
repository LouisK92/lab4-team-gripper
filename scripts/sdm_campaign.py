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

print("SDM-1 usage before:", sdm1.usage())
sdm1.run_campaign(spec["name"], spec["parametrization"], spec["wavelength_nm"], bounds, spec["fixed"], calls,
                  parent=spec.get("parent"), description=spec.get("description", ""))
print("SDM-1 usage after:", sdm1.usage())
