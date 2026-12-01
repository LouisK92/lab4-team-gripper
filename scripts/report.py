"""Summarize the run database: per campaign counts, best designs, failures.

usage: python scripts/report.py [wavelength] [--campaign NAME]
"""

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import db  # noqa: E402

args = sys.argv[1:]
wl = int(args[0]) if args and args[0].isdigit() else None
camp = args[args.index("--campaign") + 1] if "--campaign" in args else None
con = db.connect()

where, par = [], []
if wl:
    where.append("r.wavelength_nm = ?"); par.append(wl)
if camp:
    where.append("c.name = ?"); par.append(camp)
w = ("WHERE " + " AND ".join(where)) if where else ""

print("== campaigns")
for row in con.execute(f"""SELECT c.name, COUNT(*) n, SUM(r.status='ok') ok, SUM(r.status='failed') failed,
        SUM(r.status='invalid') invalid, MAX(r.score_rhor) best FROM runs r JOIN campaigns c ON c.id=r.campaign_id
        {w} GROUP BY c.id ORDER BY c.id""", par):
    print(f"  {row['name']:<34} n={row['n']:4d} ok={row['ok']:4d} failed={row['failed']:3d} "
          f"invalid={row['invalid']:3d} best={row['best'] or 0:.4f}")

print("\n== best per pulse parametrization (coarse)")
for row in con.execute(f"""SELECT r.parametrization p, MAX(r.score_rhor) best, COUNT(*) n FROM runs r
        JOIN campaigns c ON c.id=r.campaign_id {w + ' AND' if w else 'WHERE'} r.zoning='coarse'
        GROUP BY r.parametrization ORDER BY best DESC""", par):
    print(f"  {row['p']:<30} best={row['best'] or 0:.4f}  (n={row['n']})")

print("\n== top 12 runs")
for row in con.execute(f"""SELECT r.id, r.zoning, r.score_rhor, r.parametrization, r.r_dt_um, r.layers_json,
        r.t_peak_ns, r.absorption, r.rho_max_dt, r.vimplo_max_kms, r.e_laser_mj, r.params_json
        FROM runs r JOIN campaigns c ON c.id=r.campaign_id {w + ' AND' if w else 'WHERE'} r.status='ok'
        ORDER BY r.score_rhor DESC LIMIT 12""", par):
    print(f"  #{row['id']:<5} {row['zoning']:<7} rhoR={row['score_rhor']:.4f} {row['parametrization']:<24} "
          f"R_DT={row['r_dt_um']:.0f} {row['layers_json']} t_pk={row['t_peak_ns']:.2f}ns "
          f"abs={row['absorption']:.2f} rho_max={row['rho_max_dt']:.0f} v={row['vimplo_max_kms']:.0f}km/s "
          f"E={row['e_laser_mj']:.4f}")

print("\n== failures (first 8)")
for row in con.execute(f"""SELECT r.id, r.parametrization, r.error, r.violations_json FROM runs r
        JOIN campaigns c ON c.id=r.campaign_id {w + ' AND' if w else 'WHERE'} r.status!='ok' LIMIT 8""", par):
    print(f"  #{row['id']} {row['parametrization']} {(row['error'] or '')[:90]} {row['violations_json']}")
