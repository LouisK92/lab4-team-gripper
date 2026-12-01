"""Re-run the top-N coarse designs of a campaign with the organizers' scoring zoning.

usage: python scripts/verify_top.py <campaign-name> [N]
Results go to campaign '<name>-verify' (source 'verify').
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import db, runner, space  # noqa: E402

name = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
con = db.connect()
c = con.execute("SELECT id, wavelength_nm FROM campaigns WHERE name = ?", (name,)).fetchone()
rows = con.execute("SELECT id, parametrization, params_json, score_rhor FROM runs WHERE campaign_id = ? AND "
                   "status = 'ok' AND zoning = 'coarse' ORDER BY score_rhor DESC LIMIT ?", (c["id"], n)).fetchall()
cid = db.campaign(con, f"{name}-verify", c["wavelength_nm"], "mixed", parent=name,
                  description=f"Top {n} coarse designs of {name} at scoring zoning")
items = []
for r in rows:
    q = {**json.loads(r["params_json"]), "_coarse_run_id": r["id"]}
    items.append((r["parametrization"], q, space.make_design(r["parametrization"], q, c["wavelength_nm"], "scoring")))
    print(f"  coarse #{r['id']} rhoR={r['score_rhor']:.4f} {json.loads(r['params_json'])}")
runner.run_batch(items, cid, "verify")
