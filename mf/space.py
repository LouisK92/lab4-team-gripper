"""Parametrizations: flat optimizer params (what SDM-1 / sweeps see) -> Design.

A parametrization name has the form  "<pulse>|<target>":
  pulse  : "std:<family>"      standard idea from mf.pulse.FAMILIES, kwargs = params prefixed "p_"
           "corr:<family>:<K>" standard idea (p_ params) x 10^c(t), c1..cK uniform over the pulse (c = 0 -> base)
           "ku:<K>"            knots_uniform with K knots: params t_end, u1..uK  (log10 P/Pmax, <= -3.5 = pause)
           "kf:<K>"            knots_free with K knots: params d0..dK (ns increments), u1..uK
  target : "1L"                DT + one ablator layer: r_dt_um, abl_mat, abl_um, abl_rho_frac
           "2L"                DT + inner layer + outer layer: + in_mat, in_um, in_rho_frac (inner sits on DT)
Optional for any parametrization: e_frac (pulse energy / target energy, <= 1), iheation, inegpre, alphal.

`sdm_space(name, bounds)` builds the SDM-1 space list (<= 24 params) for a sub-area.
"""

from __future__ import annotations

from . import config, materials, pulse
from .deck import Design

PHYS_KEYS = ("iheation", "inegpre", "alphal")
# Optional params and the value an absent key means. History selection requires every optional key that is not
# in the SDM-1 space to equal its default (or the campaign's fixed value), so different settings never mix.
OPTIONAL_DEFAULTS = {"e_frac": 1.0, "abl_rho_frac": 1.0, "iheation": 1, "inegpre": 1, "alphal": 1.0}


def _target(kind: str, q: dict):
    fam = None
    layers = []
    if kind in ("1L", "2L"):
        mats = [q["abl_mat"]] + ([q["in_mat"]] if kind == "2L" else [])
        fam = materials.family_of(["DT"] + mats)
        if kind == "2L":
            solid = materials.get(fam, q["in_mat"]).density
            layers.append((q["in_mat"], float(q["in_um"]), solid * float(q.get("in_rho_frac", 1.0))))
        solid = materials.get(fam, q["abl_mat"]).density
        layers.append((q["abl_mat"], float(q["abl_um"]), solid * float(q.get("abl_rho_frac", 1.0))))
    else:
        raise ValueError(f"unknown target kind {kind}")
    return float(q["r_dt_um"]), layers


def _pulse(kind: str, q: dict, E: float) -> pulse.Pulse:
    head, _, arg = kind.partition(":")
    if head == "std":
        kw = {k[2:]: v for k, v in q.items() if k.startswith("p_")}
        n = sum(1 for k in kw if k.startswith("l") and k[1:].isdigit())
        if arg == "staircase" and n:   # flatten staircase lists p_l1.., p_d1.. (absent -> builder defaults)
            kw = {"levels": [kw.pop(f"l{i}") for i in range(1, n + 1)],
                  "durations": [kw.pop(f"d{i}") for i in range(1, n + 1)], **kw}
        return pulse.FAMILIES[arg](E, **kw)
    if head == "corr":
        fam, _, kk = arg.partition(":")
        base = _pulse(f"std:{fam}", q, E)
        return pulse.corrected(base, [q[f"c{i}"] for i in range(1, int(kk) + 1)], E)
    k = int(arg)
    u = [q[f"u{i}"] for i in range(1, k + 1)]
    if head == "ku":
        return pulse.knots_uniform(E, u, q["t_end"])
    if head == "kf":
        return pulse.knots_free(E, [q[f"d{i}"] for i in range(k + 1)], u)
    raise ValueError(f"unknown pulse kind {kind}")


def make_design(name: str, params: dict, wavelength_nm: int, zoning: str = "coarse") -> Design:
    """Keys starting with "_" are annotations (provenance), ignored for the physics."""
    params = {k: v for k, v in params.items() if not k.startswith("_")}
    pk, _, tk = name.partition("|")
    E = config.energy_target_mj(wavelength_nm) * float(params.get("e_frac", 1.0))
    p = _pulse(pk, params, E)
    r_dt, layers = _target(tk, params)
    over = {k: params[k] for k in PHYS_KEYS if k in params}
    return Design(wavelength_nm, r_dt, layers, [float(x) for x in p.t], [float(x) for x in p.p], zoning=zoning,
                  physics_overrides=over, meta={"parametrization": name, "params": params})


def full_params(name: str, params: dict) -> dict:
    """params + the builder defaults of a standard family (as p_<arg>), so default-valued runs match a box."""
    import inspect
    pk = name.partition("|")[0]
    if pk.startswith("corr:"):
        fam, _, kk = pk[5:].partition(":")
        out = full_params(f"std:{fam}|", params)
        for i in range(1, int(kk) + 1):
            out.setdefault(f"c{i}", 0.0)
        return out
    if not pk.startswith("std:"):
        return {**OPTIONAL_DEFAULTS, **params}
    sig = inspect.signature(pulse.FAMILIES[pk[4:]])
    out = {f"p_{k}": v.default for k, v in list(sig.parameters.items())[1:]
           if not isinstance(v.default, (tuple, list))}
    out.update(params)
    for k, v in OPTIONAL_DEFAULTS.items():
        out.setdefault(k, v)
    return out


def sdm_space(bounds: dict) -> list:
    """bounds: name -> (low, high) | (low, high, 'log') | [choices] | ('int', low, high). Order preserved."""
    out = []
    for n, b in bounds.items():
        if isinstance(b, list):
            out.append({"name": n, "type": "categorical", "choices": [str(c) for c in b]})
        elif b[0] == "int":
            out.append({"name": n, "type": "integer", "low": b[1], "high": b[2]})
        else:
            d = {"name": n, "type": "continuous", "low": float(b[0]), "high": float(b[1])}
            if len(b) > 2 and b[2] == "log":
                d["log"] = True
            out.append(d)
    if len(out) > 24:
        raise ValueError(f"{len(out)} parameters > SDM-1 limit 24: split the space into sub-areas")
    return out
