"""SDM-1 (Provigen) client + sub-area campaigns on top of the run database.

Limits (https://provigen.ai/sdm1/api.md): 24 params, 200 history rows, batch 1-8, 10 calls/min,
50 calls/day, 500 total. Calls are the scarce resource; MULTI runs are cheap.

Sub-area workflow: a campaign = (parametrization, bounds, fixed values). Its history is selected from ALL runs
in the DB with the same parametrization whose params lie inside the bounds and match the fixed values (so
earlier sweeps seed it), at most 200 rows: the best rows first, then a max-min-distance (space-filling) pick of
the rest, failed runs included as null (SDM-1 uses them to map the infeasible region).
"""

from __future__ import annotations

import json
import math
import os
import time
import urllib.error
import urllib.request

import numpy as np

from . import config, db, guesses, pulse, runner, space

API = "https://api.provigen.ai"
MAX_HISTORY = 200


def _token() -> str:
    tok = os.environ.get("SDM1_API_TOKEN")
    if not tok:
        envf = config.ROOT / ".env"
        for line in envf.read_text().splitlines() if envf.exists() else []:
            if line.startswith("SDM1_API_TOKEN="):
                tok = line.split("=", 1)[1].strip()
    if not tok:
        raise RuntimeError("SDM1_API_TOKEN not set (marvel-fusion/.env)")
    return tok


def _call(method: str, path: str, body: dict | None = None, timeout: int = 90):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {_token()}", "Content-Type": "application/json"})
    last = None
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            payload = json.loads(e.read() or b"{}")
            if e.code in (429, 503) and "retry_after_s" in payload:
                time.sleep(float(payload["retry_after_s"]) + 1)
                continue
            return e.code, payload
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            # flaky network (SSL handshake timeouts seen on 2026-12-01): back off and retry; the service is
            # deterministic, so a retried request returns the same proposals
            last = e
            time.sleep(min(60, 5 * 2 ** attempt))
    return 599, {"error": f"network: gave up after retries: {last}"}


def usage() -> dict:
    return _call("GET", "/v1/usage")[1]


# ------------------------------------------------------------------ history selection
def _inside(params: dict, sp: list, fixed: dict) -> bool:
    names = {d["name"] for d in sp}
    for k, default in space.OPTIONAL_DEFAULTS.items():   # settings outside the box must match exactly
        if k not in names and k not in fixed and params.get(k, default) != default:
            return False
    for k, v in fixed.items():
        if k not in params or (params[k] != v and not (isinstance(v, float) and math.isclose(params[k], v))):
            return False
    for d in sp:
        v = params.get(d["name"])
        if v is None:
            return False
        if d["type"] == "categorical":
            if str(v) not in d["choices"]:
                return False
        elif not (d["low"] - 1e-9 <= float(v) <= d["high"] + 1e-9):
            return False
    return True


def _unit(params: dict, sp: list) -> np.ndarray:
    out = []
    for d in sp:
        v = params[d["name"]]
        if d["type"] == "categorical":
            out.append(d["choices"].index(str(v)) / max(1, len(d["choices"]) - 1))
        elif d.get("log"):
            out.append((math.log(v) - math.log(d["low"])) / (math.log(d["high"]) - math.log(d["low"])))
        else:
            out.append((float(v) - d["low"]) / (d["high"] - d["low"]))
    return np.array(out)


def select_history(con, parametrization: str, wavelength_nm: int, sp: list, fixed: dict,
                   max_rows: int = MAX_HISTORY, n_best: int = 120) -> list[dict]:
    rows = con.execute("SELECT params_json, status, score_rhor FROM runs WHERE parametrization = ? AND "
                       "wavelength_nm = ? AND zoning = 'coarse' AND status IN ('ok', 'failed', 'invalid') "
                       "ORDER BY id", (parametrization, wavelength_nm)).fetchall()
    cand, seen = [], set()
    for r in rows:
        q = space.full_params(parametrization, json.loads(r["params_json"]))
        if not _inside(q, sp, fixed):
            continue
        p = {d["name"]: (str(q[d["name"]]) if d["type"] == "categorical" else
                         int(round(q[d["name"]])) if d["type"] == "integer" else float(q[d["name"]])) for d in sp}
        key = json.dumps(p, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        cand.append({"params": p, "value": r["score_rhor"] if r["status"] == "ok" else None})
    if len(cand) <= max_rows:
        return cand
    ok = sorted([c for c in cand if c["value"] is not None], key=lambda c: -c["value"])
    chosen = ok[:n_best]
    rest = [c for c in cand if c not in chosen]
    pts = [_unit(c["params"], sp) for c in chosen]
    dist = np.array([min((np.linalg.norm(_unit(c["params"], sp) - p) for p in pts), default=1e9) for c in rest])
    while len(chosen) < max_rows and rest:          # greedy max-min: fill the box evenly
        i = int(dist.argmax())
        c = rest.pop(i)
        u = _unit(c["params"], sp)
        dist = np.delete(dist, i)
        dist = np.minimum(dist, [np.linalg.norm(_unit(r["params"], sp) - u) for r in rest]) if rest else dist
        chosen.append(c)
    return chosen


# ------------------------------------------------------------------ campaign loop
def propose(con, campaign_id: int, sp: list, history: list, batch: int) -> list[dict]:
    body = {"space": sp, "history": history, "batch": batch, "goal": "maximize"}
    if len(json.dumps(body)) > 250_000:
        raise ValueError("request > 256 KB: shrink history")
    code, resp = _call("POST", "/v1/propose", body)
    con.execute("INSERT INTO sdm1_calls(campaign_id, created, n_history, batch, request_json, response_json, "
                "status_code, model_version) VALUES (?,?,?,?,?,?,?,?)",
                (campaign_id, db.now(), len(history), batch, json.dumps(body), json.dumps(resp), code,
                 resp.get("version")))
    con.commit()
    if code != 200:
        raise RuntimeError(f"SDM-1 {code}: {resp}")
    return [p["params"] for p in resp["proposals"]]


def run_campaign(name: str, parametrization: str, wavelength_nm: int, bounds: dict, fixed: dict,
                 n_calls: int, batch: int = 8, parent: str | None = None, description: str = "",
                 hand_guesses: list | None = None, n_auto_guesses: int | None = None) -> int:
    """Propose -> run -> record, n_calls times. Proposals are merged with `fixed` before building designs.

    Every batch also carries physics-intuition guesses (mf.guesses, source 'guess', rationale in params['_why']);
    by default as many as fill the worker pool (pool 14, batch 8 -> 6 guesses), so each call is ONE parallel
    round. `hand_guesses` ([{"params": {...}, "why": str}]) run once with the first batch."""
    if n_auto_guesses is None:
        n_auto_guesses = max(0, runner.POOL_SIZE - batch)
    sp = space.sdm_space(bounds)
    con = db.connect()
    cid = db.campaign(con, name, wavelength_nm, parametrization, sp, fixed, parent, description)
    for call in range(n_calls):
        hist = select_history(con, parametrization, wavelength_nm, sp, fixed)
        props = propose(con, cid, sp, hist, batch)
        gs = guesses.generate(hist, sp, n_auto_guesses, call) if n_auto_guesses else []
        if call == 0 and hand_guesses:
            gs = [{**g["params"], "_why": "hand: " + g.get("why", "")} for g in hand_guesses] + gs
        print(f"[{name}] call {call + 1}/{n_calls}: history {len(hist)}, {len(props)} proposals + "
              f"{len(gs)} guesses", flush=True)
        items = []   # proposals and guesses together: one pool, one round per call
        for source, plist in (("sdm1", props), ("guess", gs)):
            for p in plist:
                q = {**fixed, **p}
                try:
                    items.append((parametrization, q, space.make_design(parametrization, q, wavelength_nm), source))
                except (pulse.PulseError, ValueError) as e:   # infeasible: recorded (null for SDM-1)
                    db.insert_invalid(con, cid, source, wavelength_nm, parametrization, q, str(e))
                    print(f"  invalid {source}: {e}")
        t0 = time.time()
        rows = runner.run_batch(items, cid, "sdm1", verbose=False)
        best_s = max([r["score"] or 0 for r in rows if r["source"] == "sdm1"], default=0)
        best_g = max([r["score"] or 0 for r in rows if r["source"] == "guess"], default=0)
        print(f"  {len(rows)} runs in {time.time() - t0:.0f}s | best sdm1 {best_s:.4f} | best guess {best_g:.4f}",
              flush=True)
    best = con.execute("SELECT MAX(score_rhor) FROM runs WHERE campaign_id = ?", (cid,)).fetchone()[0]
    print(f"[{name}] done. best in campaign: {best}")
    return cid
