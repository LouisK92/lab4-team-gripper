"""Structured record of every explored setting: SQLite at db/runs.sqlite (tracked in git).

Tables
  campaigns  : a named sweep of one sub-area of the design space (its search space, fixed values, notes)
  runs       : one MULTI-IFE run each: full design (physics), the parametrization + params that produced it,
               the exact input deck, status, the scored rhoR, diagnostics, a rhoR(t) trace
  sdm1_calls : every SDM-1 request/response (token never stored), for reproducibility

Nothing is ever deleted: failed and invalid runs are kept (they map the infeasible region for SDM-1).
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS campaigns (
  id INTEGER PRIMARY KEY,
  name TEXT UNIQUE NOT NULL,
  created TEXT NOT NULL,
  wavelength_nm INTEGER,
  parametrization TEXT,          -- pulse/target parametrization (e.g. 'standard:foot_main', 'knots_uniform:12')
  space_json TEXT,               -- search space (SDM-1 format) of this sub-area
  fixed_json TEXT,               -- values held fixed in this sub-area
  parent_id INTEGER REFERENCES campaigns(id),   -- sub-area refined from this campaign
  description TEXT
);
CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY,
  campaign_id INTEGER REFERENCES campaigns(id),
  created TEXT NOT NULL,
  source TEXT,                   -- 'baseline' | 'standard' | 'sdm1' | 'lhs' | 'manual' | 'refine' | 'verify'
  wavelength_nm INTEGER NOT NULL,
  parametrization TEXT,
  params_json TEXT,              -- optimizer-level parameters (what SDM-1 sees)
  design_json TEXT NOT NULL,     -- fully resolved physics design (layers, R_DT, pulse knots, zoning, overrides)
  design_key TEXT NOT NULL,      -- hash of design_json physics -> dedupe
  zoning TEXT,
  r_dt_um REAL, r0_um REAL, layers_json TEXT,
  e_pulse_mj REAL, p_max_tw REAL, t_pulse_end_ns REAL,
  status TEXT NOT NULL,          -- 'ok' | 'invalid' (rule violation, not run) | 'failed' (code error/timeout)
  violations_json TEXT,
  error TEXT,
  score_rhor REAL,               -- objective, g/cm^2 (NULL if not ok)
  t_peak_ns REAL, r_peak_um REAL, rho_max_dt REAL,
  absorption REAL, ekin_frac REAL, vimplo_max_kms REAL, ifar_max REAL, fusion_mj REAL,
  e_laser_mj REAL,               -- incident energy reported by MULTI
  diagnostics_json TEXT,         -- every metric from mf.metrics.evaluate (incl. trace, peak profile)
  deck TEXT,                     -- exact fort.12
  settings_json TEXT,            -- all &parameters settings (fixed, assumed, overrides, numerics) of this run
  runtime_s REAL,
  code_version TEXT
);
CREATE INDEX IF NOT EXISTS runs_campaign ON runs(campaign_id);
CREATE INDEX IF NOT EXISTS runs_wl_score ON runs(wavelength_nm, score_rhor);
CREATE INDEX IF NOT EXISTS runs_key ON runs(design_key);
CREATE TABLE IF NOT EXISTS sdm1_calls (
  id INTEGER PRIMARY KEY,
  campaign_id INTEGER REFERENCES campaigns(id),
  created TEXT NOT NULL,
  n_history INTEGER,
  batch INTEGER,
  request_json TEXT,
  response_json TEXT,
  status_code INTEGER,
  model_version TEXT
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path: Path = config.DB_PATH) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=60)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    cols = {r[1] for r in con.execute("PRAGMA table_info(runs)")}
    if "settings_json" not in cols:          # migration (2026-12-01): older rows ran with iwctrl = 1
        con.execute("ALTER TABLE runs ADD COLUMN settings_json TEXT")
        con.commit()
    return con


def campaign(con, name, wavelength_nm=None, parametrization=None, space=None, fixed=None, parent=None,
             description="") -> int:
    row = con.execute("SELECT id FROM campaigns WHERE name = ?", (name,)).fetchone()
    if row:
        return row["id"]
    parent_id = None
    if parent:
        parent_id = con.execute("SELECT id FROM campaigns WHERE name = ?", (parent,)).fetchone()["id"]
    cur = con.execute(
        "INSERT INTO campaigns(name, created, wavelength_nm, parametrization, space_json, fixed_json, parent_id,"
        " description) VALUES (?,?,?,?,?,?,?,?)",
        (name, now(), wavelength_nm, parametrization, json.dumps(space), json.dumps(fixed), parent_id, description))
    con.commit()
    return cur.lastrowid


def insert_run(con, campaign_id, source, parametrization, params, design, result) -> int:
    """`design`: mf.deck.Design, `result`: dict from mf.runner.run_design."""
    diag = result.get("diagnostics") or {}
    pul = design.pulse
    row = {
        "campaign_id": campaign_id, "created": now(), "source": source,
        "wavelength_nm": design.wavelength_nm, "parametrization": parametrization,
        "params_json": json.dumps(params, default=float), "design_json": json.dumps(design.physics_dict()),
        "design_key": design.key(), "zoning": design.zoning, "r_dt_um": design.r_dt_um, "r0_um": design.r0_um,
        "layers_json": json.dumps(design.layers), "e_pulse_mj": pul.energy_mj(), "p_max_tw": float(pul.p.max()),
        "t_pulse_end_ns": float(pul.t[-1]), "status": result["status"],
        "violations_json": json.dumps(result.get("violations", [])), "error": result.get("error"),
        "score_rhor": diag.get("score_rhor") if result["status"] == "ok" else None,   # invalid -> not scored
        "t_peak_ns": diag.get("t_peak_ns"), "r_peak_um": diag.get("r_peak_um"), "rho_max_dt": diag.get("rho_max_dt"),
        "absorption": diag.get("absorption"), "ekin_frac": diag.get("ekin_frac"),
        "vimplo_max_kms": diag.get("vimplo_max_kms"), "ifar_max": diag.get("ifar_max"),
        "fusion_mj": diag.get("fusion_mj"), "e_laser_mj": diag.get("e_laser_mj"),
        "diagnostics_json": json.dumps(diag), "deck": result.get("deck"), "settings_json": json.dumps(design.settings()), "runtime_s": result.get("runtime_s"),
        "code_version": config.CODE_VERSION,
    }
    cols = ", ".join(row)
    cur = con.execute(f"INSERT INTO runs({cols}) VALUES ({', '.join('?' * len(row))})", tuple(row.values()))
    con.commit()
    return cur.lastrowid


def insert_invalid(con, campaign_id, source, wavelength_nm, parametrization, params, error) -> int:
    """Record a parameter set that could not even be turned into a design (e.g. pulse does not fit the window)."""
    blob = json.dumps(params, sort_keys=True, default=float)
    import hashlib
    key = "invalid-" + hashlib.sha256((parametrization + str(wavelength_nm) + blob).encode()).hexdigest()[:16]
    row = con.execute("SELECT id FROM runs WHERE design_key = ?", (key,)).fetchone()
    if row:
        return row["id"]
    cur = con.execute(
        "INSERT INTO runs(campaign_id, created, source, wavelength_nm, parametrization, params_json, design_json,"
        " design_key, zoning, status, error, code_version) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (campaign_id, now(), source, wavelength_nm, parametrization, blob, "{}", key, "coarse", "invalid", error,
         config.CODE_VERSION))
    con.commit()
    return cur.lastrowid


def find_by_key(con, key: str):
    return con.execute("SELECT * FROM runs WHERE design_key = ? ORDER BY id DESC LIMIT 1", (key,)).fetchone()
