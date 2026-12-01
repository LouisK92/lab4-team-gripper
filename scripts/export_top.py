"""Export the best N runs of the database as readable files (CSV + JSON + exact MULTI-IFE decks).

usage: python scripts/export_top.py [--n 100] [--before-campaign NAME] [--exclude-materials W,Au,Al] [--out DIR]

--before-campaign: only runs recorded before that campaign's first run (default: 351-sdm-tungsten-W)
--exclude-materials: drop runs whose target contains any of these materials (default: W,Au,Al)
"""

import csv
import json
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
a = sys.argv[1:]
opt = lambda k, d: a[a.index(k) + 1] if k in a else d  # noqa: E731
N = int(opt("--n", 100))
BEFORE = opt("--before-campaign", "351-sdm-tungsten-W")
EXCL = {m for m in opt("--exclude-materials", "W,Au,Al").split(",") if m}
OUT = Path(opt("--out", str(ROOT / "results" / f"top{N}")))

con = sqlite3.connect(ROOT / "db" / "runs.sqlite")
con.row_factory = sqlite3.Row
cut = con.execute("SELECT MIN(r.id) FROM runs r JOIN campaigns c ON c.id = r.campaign_id WHERE c.name = ?",
                  (BEFORE,)).fetchone()[0]
cut = cut or 10**12
rows = con.execute("""SELECT r.*, c.name AS campaign FROM runs r JOIN campaigns c ON c.id = r.campaign_id
                      WHERE r.status = 'ok' AND r.score_rhor IS NOT NULL AND r.id < ?
                      ORDER BY r.score_rhor DESC""", (cut,)).fetchall()
picked, seen = [], set()
for r in rows:
    if r["design_key"] in seen:      # identical design + settings re-run (e.g. robustness base): keep the first
        continue
    seen.add(r["design_key"])
    mats = {lay[0] for lay in json.loads(r["layers_json"] or "[]")}
    if mats & EXCL:
        continue
    picked.append(r)
    if len(picked) == N:
        break

if OUT.exists():
    shutil.rmtree(OUT)
(OUT / "decks").mkdir(parents=True)
cols = ["rank", "run_id", "score_rhor_g_cm2", "zoning", "wavelength_nm", "campaign", "source", "parametrization",
        "r_dt_um", "r0_um", "layers", "e_laser_mj", "p_max_tw", "t_pulse_end_ns", "t_peak_ns", "rho_max_dt",
        "absorption", "created"]
recs = []
with open(OUT / f"top{N}_runs.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(cols)
    for i, r in enumerate(picked, 1):
        design = json.loads(r["design_json"])
        diag = json.loads(r["diagnostics_json"] or "{}")
        w.writerow([i, r["id"], round(r["score_rhor"], 5), r["zoning"], r["wavelength_nm"], r["campaign"], r["source"],
                    r["parametrization"], round(r["r_dt_um"], 2), round(r["r0_um"], 2),
                    "; ".join(f"{m} {t:.2f} um @ {rho:.3g} g/cc" for m, t, rho in json.loads(r["layers_json"])),
                    r["e_laser_mj"], r["p_max_tw"], r["t_pulse_end_ns"], r["t_peak_ns"], r["rho_max_dt"],
                    r["absorption"], r["created"]])
        recs.append({"rank": i, "run_id": r["id"], "score_rhor_g_cm2": r["score_rhor"], "zoning": r["zoning"],
                     "campaign": r["campaign"], "source": r["source"], "parametrization": r["parametrization"],
                     "params": json.loads(r["params_json"]), "design": design,
                     "settings": json.loads(r["settings_json"] or "{}"),
                     "diagnostics": {k: v for k, v in diag.items() if k not in ("trace", "profile_peak")},
                     "deck_file": f"decks/run_{r['id']}.fort.12"})
        (OUT / "decks" / f"run_{r['id']}.fort.12").write_text(r["deck"])
(OUT / f"top{N}_runs.json").write_text(json.dumps(recs, indent=1))
(OUT / "README.md").write_text(
    f"# Top {N} runs (Marvel Fusion, MULTI-IFE m150304)\n\n"
    f"Best {N} successful runs by the scored compression rhoR_bar (g/cm2), exported from `db/runs.sqlite`.\n"
    f"Selection: runs recorded before campaign `{BEFORE}` (run id < {cut}); targets containing "
    f"{', '.join(sorted(EXCL))} excluded; identical re-runs (same design and settings) listed once. Both search-grid (`coarse`) and organisers' scoring-grid (`scoring`) runs "
    f"are listed; the `zoning` column says which.\n\n"
    f"- `top{N}_runs.csv`: one row per run (score, grid, campaign, sizes, layers, energy, peak time/density)\n"
    f"- `top{N}_runs.json`: full records (optimizer params, resolved design incl. pulse table, all settings, "
    f"diagnostics)\n- `decks/run_<id>.fort.12`: the exact MULTI-IFE input of each run (re-run with the m150304 binary "
    f"in a directory with `tables/` and `lib/` linked as in `mf/runner.py`)\n\nRegenerate: "
    f"`python scripts/export_top.py --n {N}`\n")
print(f"exported {len(picked)} runs (cut-off run id {cut}); best {picked[0]['score_rhor']:.4f} (#{picked[0]['id']}), "
      f"#{N} {picked[-1]['score_rhor']:.4f}; materials: "
      f"{sorted({lay[0] for r in picked for lay in json.loads(r['layers_json'])})}; zoning: "
      f"{ {z: sum(r['zoning'] == z for r in picked) for z in ('coarse', 'scoring')} }")
