"""Design -> MULTI-IFE input deck (fort.12). Fixed settings come only from config.py."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field

from . import config, materials
from .pulse import Pulse

# Zoning presets. "scoring" = what the organizers re-run with.
ZONING = {
    "coarse": {"dt_cells": 120, "abl_cell_um": 0.6, "abl_min_cells": 15},
    "medium": {"dt_cells": 200, "abl_cell_um": 0.3, "abl_min_cells": 20},
    "scoring": {"dt_cells": config.SCORING_DT_CELLS, "abl_cell_um": config.SCORING_ABLATOR_CELL_UM,
                "abl_min_cells": 1},
}

NUMERICS = {  # "Any" in the brief: ours, but they are part of the submitted deck
    # iwctrl = 1 ("optimize deposition factors", as in the MULTI examples). The crashes first blamed on it
    # came from pulse tables truncated at 80 chars (fixed: see _wrap). iwctrl = 0 (equal split) is the fallback:
    # same results within ~1-2 %.
    "iwctrl": 1,
    "nsplit": 10, "dtmin": 1e-18, "dtmax": 50e-12, "dtinit": 1e-12, "dtrvar": 0.05,
    "dttevar": 1e12, "dttivar": 1e12, "dtbreak": 2.0, "dtfactor": 1.5, "nexit": 5_000_000,
}


@dataclass
class Design:
    wavelength_nm: int
    r_dt_um: float                               # solid DT sphere radius
    layers: list                                 # [(material, thickness_um[, density]), ...] centre -> out
    pulse_t_ns: list
    pulse_p_tw: list
    zoning: str = "coarse"
    texit_s: float = config.T_EXIT_S
    dt_bout_ps: float = 10.0                     # output cadence (scored peak sampling)
    physics_overrides: dict = field(default_factory=dict)   # iheation / inegpre / alphal (free, plausible)
    meta: dict = field(default_factory=dict)     # family / params, not part of the physics

    @property
    def pulse(self) -> Pulse:
        import numpy as np
        return Pulse(np.array(self.pulse_t_ns, float), np.array(self.pulse_p_tw, float))

    @property
    def r0_um(self) -> float:
        return self.r_dt_um + sum(lay[1] for lay in self.layers)

    @property
    def materials(self) -> list:
        return [lay[0] for lay in self.layers]

    @property
    def family(self) -> str:
        return materials.family_of(["DT"] + self.materials)

    def physics_dict(self) -> dict:
        d = asdict(self)
        d.pop("meta")
        return d

    def settings(self) -> dict:
        """All &parameters values not derived from the design (fixed + assumed + overrides + numerics)."""
        return {**config.FIXED_PARAMETERS, **config.ASSUMED_PARAMETERS, **self.physics_overrides, **NUMERICS}

    def key(self) -> str:
        """Hash of everything that changes the result (design + all code settings): dedupe key."""
        blob = {"design": self.physics_dict(), "settings": self.settings(), "code": config.CODE_VERSION}
        return hashlib.sha256(json.dumps(blob, sort_keys=True).encode()).hexdigest()[:16]

    def check(self) -> list[str]:
        bad = []
        if self.wavelength_nm not in config.WAVELENGTHS_NM:
            bad.append(f"wavelength {self.wavelength_nm} not allowed")
        if self.r_dt_um <= 0 or any(lay[1] <= 0 for lay in self.layers):
            bad.append("non-positive radius/thickness")
        if not self.layers:
            bad.append("no ablator layer")
        for m in self.materials:
            if m in config.FORBIDDEN_MATERIALS or m == "DT":
                bad.append(f"material {m} not allowed as ablator")
        try:
            fam = self.family
            for lay in self.layers:
                solid = materials.get(fam, lay[0]).density
                rho = lay[2] if len(lay) > 2 else solid
                if not (config.FOAM_MIN_FRACTION * solid - 1e-9 <= rho <= solid + 1e-9):
                    bad.append(f"{lay[0]} density {rho} outside [{config.FOAM_MIN_FRACTION} x solid, solid]")
        except ValueError as e:
            bad.append(str(e))
        allowed = {"iheation", "inegpre", "alphal"}
        if set(self.physics_overrides) - allowed:
            bad.append(f"physics overrides {sorted(set(self.physics_overrides) - allowed)} are fixed by the brief")
        bad += self.pulse.check(config.ENERGY_MJ.get(self.wavelength_nm), tol=config.ENERGY_TOL)
        return bad


def _zones(design: Design):
    z = ZONING[design.zoning]
    out = [("DT", design.r_dt_um, z["dt_cells"], config.DT_ICE_DENSITY)]
    for lay in design.layers:
        m, th = lay[0], lay[1]
        rho = lay[2] if len(lay) > 2 else materials.get(design.family, m).density
        out.append((m, th, max(z["abl_min_cells"], math.ceil(th / z["abl_cell_um"] - 1e-9)), rho))
    return out


def cell_masses(design: Design):
    """Exact initial cell masses (g) in the order MULTI numbers the cells (uniform zoning, zonpar = 1)."""
    import numpy as np
    out, r = [], 0.0
    for _, th_um, nc, rho in _zones(design):
        edges = r + np.linspace(0.0, th_um * 1e-4, nc + 1)
        out.append(rho * 4.0 * np.pi / 3.0 * (edges[1:] ** 3 - edges[:-1] ** 3))
        r = edges[-1]
    return np.concatenate(out)


def _fmt(v):
    return f"{v}" if isinstance(v, int) else f"{v:.6g}"


def build_deck(design: Design) -> str:
    fam = design.family
    zones = _zones(design)
    nfuel = zones[0][2]
    r0_cm = design.r0_um * 1e-4
    par = {**design.settings(),
           "texit": design.texit_s, "nfuel": nfuel,
           "dt_bout": design.dt_bout_ps * 1e-12, "ns_bout": 10**9,
           "dt_aout": 1e6, "ns_aout": 10**9, "nreduce": 1,
           "irad_left": 1, "irad_right": sum(z[2] for z in zones) + 1}
    lines = ["! generated by mf.deck -- MULTI-IFE m150304 -- Marvel Fusion",
             f"! wavelength {design.wavelength_nm} nm, R_DT {design.r_dt_um} um, zoning {design.zoning}",
             f"! opacity family {fam}, layers (material, um, g/cc):"]
    lines += [f"!   {lay}"[:MAX_LINE] for lay in design.layers]
    lines.append("&parameters")
    lines += [f"   {k:<11} = {_fmt(v)}," for k, v in par.items()]
    lines.append("/")
    for name in dict.fromkeys(["DT"] + design.materials):
        lines.append(materials.get(fam, name).block())
    for name, th_um, nc, rho in zones:
        lines += ["&layer", f"   nc          = {nc},", f"   thick       = {th_um * 1e-4:.8g},",
                  f"   r0          = {rho:.6g},", f"   te0         = {config.CRYO_TEMP_EV},",
                  f"   ti0         = {config.CRYO_TEMP_EV},", "   zonpar      = 1.0,",
                  f"   material    = '{name}',", "/"]
    L = config.LASER_3D
    lines += ["&pulse_3d", f"   pimax       = {L['pimax']:g},", f"   pitime      = {L['pitime']:g},",
              f"   wl          = {design.wavelength_nm * 1e-7:.6g},", f"   itype       = {L['itype']},",
              f"   nr          = {L['nr']},", f"   rmax        = {L['rmax_per_R0'] * r0_cm:.8g},",
              f"   fwhm        = {L['fwhm_per_R0'] * r0_cm:.8g},", f"   bexp        = {L['bexp']},", "/"]
    t, p = design.pulse_t_ns, design.pulse_p_tw
    lines += ["&pulse_shape", f"   ntab        = {len(t)},", "   mtab        = 1,", "   expo        = 1,"]
    lines += _wrap("ttab", [f"{x:.4f}" for x in t]) + _wrap("ptab", [f"{x:.4f}" for x in p]) + ["/"]
    too_long = [ln for ln in "\n".join(lines).splitlines() if len(ln) > MAX_LINE]
    if too_long:   # MULTI's namelistblock() reads lines into character(len=80): longer lines are truncated
        raise ValueError(f"deck lines > {MAX_LINE} chars would be truncated by MULTI: {too_long[:2]}")
    return "\n".join(lines) + "\n"


MAX_LINE = 80


def _wrap(name: str, values: list[str], per_line: int = 6) -> list[str]:
    """Namelist array over several lines (Fortran namelist continues across lines), each <= 80 chars."""
    out = []
    for i in range(0, len(values), per_line):
        head = f"   {name:<11} = " if i == 0 else " " * 17
        out.append(head + ", ".join(values[i:i + per_line]) + ",")
    return out
