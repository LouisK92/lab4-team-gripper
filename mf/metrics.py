"""Read MULTI-IFE `fort.10` and compute the scored rhoR plus diagnostics.

Scored objective (brief section 4):
    rhoR_bar(R, t) = 3 M(R, t) / (4 pi R^2),  M(R, t) = DT mass inside R
    score = max_t  max_{R <= R_DT(t), M(R) >= 0.5 M_DT}  rhoR_bar(R, t)          [g/cm^2]

Exactness: inside one cell (uniform density rho) M(R) = M_k + rho 4pi/3 (R^3 - X_k^3), so
rhoR_bar(R) = A / R^2 + rho R with A constant: convex in R. Its maximum over a cell is therefore at an end point,
so evaluating at the interfaces X_k plus the exact 50 %-mass radius R_half (interpolated inside its cell)
gives the exact maximum over R for each output record. The time maximum is limited by the output cadence
(`dt_bout`), which we keep at 10 ps.

fort.10 layout (MULTI write_output_record): a static block [count, labels, indices, values] followed by a
dynamic block [count, labels, indices] and then one record of `count` values per output time.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

FOUR_PI_3 = 4.0 * np.pi / 3.0
_EXP3 = re.compile(r"(\d)([+-]\d{3})\b")       # Fortran drops 'E' for 3-digit exponents: 0.1234-100


def _floats(lines: list[str]) -> np.ndarray:
    text = " ".join(lines)
    if _EXP3.search(text):
        text = _EXP3.sub(r"\1E\2", text)
    return np.array(text.split(), dtype=float)


def _groups(labels: list[str]) -> dict[str, slice]:
    out, start = {}, 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            out[labels[start].strip()] = slice(start, i)
            start = i
    return out


NEEDED = {"X", "R", "TI", "TIME", "LASER", "DELAS", "REF", "TRA", "VIMPLO", "RHORDT", "RHORHS", "IFAR", "ENKI",
          "FUSION", "NEUTRONS", "ENIE", "ENII"}


def _to_float(a: np.ndarray) -> np.ndarray:
    """Fixed-width Fortran e12.5 byte strings -> float. Handles 3-digit exponents written without 'E'."""
    try:
        return a.astype(float)
    except ValueError:
        flat = a.reshape(-1).copy()
        bad = np.char.find(flat, b"E") < 0
        flat[bad] = [_EXP3.sub(r"\1E\2", x.decode()).encode() for x in flat[bad]]
        return flat.astype(float).reshape(a.shape)


def read_fort10(path: Path, needed=NEEDED) -> tuple[dict, dict]:
    """Return (static: name -> array, dynamic: name -> array[nrec, m]) for the `needed` dynamic variables.

    Value lines are fixed width (e12.5 + newline = 13 bytes), so the record body is memory-mapped and only the
    needed columns are converted: memory stays small even for 100 MB files and many parallel runs."""
    path = Path(path)
    with open(path, "rb") as fh:
        def line():
            return fh.readline().decode().rstrip("\n")
        n0 = int(line())
        s_lab = [line() for _ in range(n0)]
        for _ in range(n0):
            line()
        s_val = _floats([line() for _ in range(n0)])
        n1 = int(line())
        d_lab = [line() for _ in range(n1)]
        for _ in range(n1):
            line()
        offset = fh.tell()
    static = {k: s_val[v] for k, v in _groups(s_lab).items()}
    size = path.stat().st_size - offset
    nrec = size // (13 * n1)
    body = np.memmap(path, dtype="S13", mode="r", offset=offset, shape=(nrec, n1))
    dyn = {}
    for k, v in _groups(d_lab).items():
        if k in needed:
            dyn[k] = _to_float(np.char.strip(np.asarray(body[:, v])))
    del body
    return static, dyn


def scored_rhor(x: np.ndarray, rho: np.ndarray, nfuel: int, dm: np.ndarray):
    """Per record: max rhoR_bar over admissible R. x: [nrec, n+1] interface radii (cm), rho: [nrec, n],
    dm: [n] cell masses (g, Lagrangian, constant). Returns (score[nrec], r_at[nrec], k_at[nrec])."""
    m = np.concatenate([[0.0], np.cumsum(dm[:nfuel])])           # M at interfaces 0..nfuel
    mdt = m[-1]
    half = 0.5 * mdt
    j = int(np.searchsorted(m, half, side="left")) - 1          # cell j holds the 50 % mass radius
    j = max(j, 0)
    # exact R_half inside cell j (density varies in time)
    xj = x[:, j]
    r_half = np.cbrt(xj ** 3 + (half - m[j]) / (FOUR_PI_3 * rho[:, j]))
    f_half = 3.0 * half / (4.0 * np.pi * r_half ** 2)
    ks = np.arange(j + 1, nfuel + 1)                            # interfaces with M >= half
    xi = x[:, ks]
    f_int = 3.0 * m[ks][None, :] / (4.0 * np.pi * xi ** 2)
    best_int = f_int.argmax(axis=1)
    f_int_max = f_int[np.arange(len(x)), best_int]
    use_half = f_half >= f_int_max
    score = np.where(use_half, f_half, f_int_max)
    r_at = np.where(use_half, r_half, xi[np.arange(len(x)), best_int])
    k_at = np.where(use_half, -1, ks[best_int])
    return score, r_at, k_at


SCALARS = ["TIME", "LASER", "DELAS", "REF", "TRA", "VIMPLO", "RHORDT", "RHORHS", "IFAR", "ENKI", "FUSION",
           "NEUTRONS", "ENIE", "ENII"]


def evaluate(run_dir: Path, nfuel: int, dm: np.ndarray, trace_points: int = 400) -> dict:
    """Scored rhoR and diagnostics for a finished run directory. `dm`: exact cell masses from the deck (g);
    fort.10 prints 5 significant digits, too few to rebuild masses from x^3 differences."""
    static, d = read_fort10(Path(run_dir) / "fort.10")
    x, rho = d["X"], d["R"]
    n = rho.shape[1]
    if x.shape[1] != n + 1:
        raise ValueError(f"output thinned (nreduce != 1?): {x.shape[1]} interfaces for {n} cells")
    if len(dm) != n:
        raise ValueError(f"{len(dm)} deck cells vs {n} output cells")
    score_t, r_at, k_at = scored_rhor(x, rho, nfuel, dm)
    i = int(np.nanargmax(score_t))
    t = d["TIME"][:, 0]
    sc = {k: d[k][:, 0] for k in SCALARS if k in d}
    mdt = dm[:nfuel].sum()
    # consistency check (DT at the peak record, limited by 5-digit output): Lagrangian masses are constant
    dm_peak = rho[i, :nfuel] * FOUR_PI_3 * (x[i, 1:nfuel + 1] ** 3 - x[i, :nfuel] ** 3)
    mass_check = float(dm_peak.sum() / mdt - 1)
    # diagnostics at peak
    rho_dt_peak = rho[i, :nfuel]
    e_laser = float(sc["LASER"][-1])
    stride = max(1, len(t) // trace_points)
    idx = np.unique(np.concatenate([np.arange(0, len(t), stride), np.arange(max(0, i - 50), min(len(t), i + 51))]))
    out = {
        "score_rhor": float(score_t[i]),                      # g/cm^2, the objective
        "t_peak_ns": float(t[i] * 1e9),
        "r_peak_um": float(r_at[i] * 1e4),
        "r_dt_peak_um": float(x[i, nfuel] * 1e4),
        "peak_at_half_mass_radius": bool(k_at[i] < 0),
        "rho_max_dt": float(rho_dt_peak.max()),
        "rho_mean_dt_peak": float(mdt / (FOUR_PI_3 * x[i, nfuel] ** 3)),
        "rhor_line_dt_peak": float(sc["RHORDT"][i]) if "RHORDT" in sc else None,
        "rhor_line_dt_max": float(sc["RHORDT"].max()) if "RHORDT" in sc else None,
        "m_dt_mg": float(mdt * 1e3),
        "e_laser_mj": e_laser * 1e-13,                        # incident, erg -> MJ
        "e_abs_mj": float(sc["DELAS"][-1]) * 1e-13,
        "absorption": float(sc["DELAS"][-1] / e_laser) if e_laser > 0 else None,
        "ekin_max_mj": float(sc["ENKI"].max()) * 1e-13,
        "ekin_frac": float(sc["ENKI"].max() / e_laser) if e_laser > 0 else None,   # total KE incl. blow-off
        "vimplo_max_kms": float(np.abs(sc["VIMPLO"]).max() * 1e-5) if "VIMPLO" in sc else None,
        "ifar_max": float(np.nanmax(sc["IFAR"])) if "IFAR" in sc else None,
        "fusion_mj": float(sc["FUSION"][-1]) * 1e-13,
        "neutrons": float(sc["NEUTRONS"][-1]),
        "ti_dt_peak_ev": float(d["TI"][i, :nfuel].max()) if "TI" in d else None,
        "t_end_ns": float(t[-1] * 1e9),
        "n_records": int(len(t)),
        "mass_check_dt_peak": mass_check,
        "trace": {"t_ns": [round(float(v) * 1e9, 4) for v in t[idx]],
                  "rhor": [round(float(v), 5) for v in score_t[idx]],
                  "rho_max": [round(float(v), 3) for v in rho[idx, :nfuel].max(axis=1)]},
        "profile_peak": {"r_um": [round(float(v) * 1e4, 3) for v in x[i, :nfuel + 1]],
                         "rho": [round(float(v), 4) for v in rho[i, :nfuel]]},
    }
    return out
