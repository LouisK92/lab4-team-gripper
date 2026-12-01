"""Material definitions (MULTI `&material` blocks) grouped by opacity family.

All materials in one run must share the same radiation group structure:
  family "B20keV": 30 groups 1 eV - 20 keV  -> DT (DT20keV opacities), Be, W
  family "A5keV" : 20 groups 1 eV - 5 keV   -> DT, Carbon, Al
"""

from dataclasses import dataclass, field

from . import config


@dataclass(frozen=True)
class Material:
    name: str            # name used in &layer blocks
    family: str
    zi: float
    ai: float
    density: float       # solid density used for layers, g/cm^3
    tables: dict = field(default_factory=dict)   # namelist key -> value (files relative to run dir)

    def block(self) -> str:
        lines = ["&material", f"   name        = '{self.name}',", f"   zi          = {self.zi},",
                 f"   ai          = {self.ai},"]
        for k, v in self.tables.items():
            lines.append(f"   {k:<11} = '{v}'," if isinstance(v, str) else f"   {k:<11} = {v},")
        lines.append("/")
        return "\n".join(lines)


_D = "tables/"          # distribution tables (symlinked into each run dir)
_W = "lib/mat_W-1.0/"   # MULTI-3D library (symlinked as lib/)

MATERIALS = {
    # ---- family B (20 keV, 30 groups) ----
    ("B20keV", "DT"): Material("DT", "B20keV", 1, 2.5, config.DT_ICE_DENSITY, {
        "eeos_id": 52711, "eeos_file": _D + "DT", "ieos_id": 52712, "ieos_file": _D + "DT", "z_id": -1,
        "planck_file": _D + "DT20keV.PLANCK", "ross_file": _D + "DT20keV.ROSS", "eps_id": -1}),
    ("B20keV", "Be"): Material("Be", "B20keV", 4, 9.012, 1.85, {
        "eeos_file": _D + "BE_eos_e", "ieos_file": _D + "BE_eos_i", "z_id": -1,
        "planck_file": _D + "Be20keV.PLANCK", "ross_file": _D + "Be20keV.ROSS", "eps_id": -1}),
    ("B20keV", "W"): Material("W", "B20keV", 74, 183.84, 19.25, {
        "eeos_file": _W + "Tungsten2015.i304", "ieos_file": _W + "Tungsten2015.i305",
        "z_id": 20152000, "z_file": _W + "Tungsten2015.ZKEV",
        "planck_file": _W + "Tungsten2015.PLANCK", "ross_file": _W + "Tungsten2015.ROSS",
        "eps_file": _W + "Tungsten2015.EPS"}),
    # ---- family A (5 keV, 20 groups) ----
    ("A5keV", "DT"): Material("DT", "A5keV", 1, 2.5, config.DT_ICE_DENSITY, {
        "eeos_id": 52711, "eeos_file": _D + "DT", "ieos_id": 52712, "ieos_file": _D + "DT", "z_id": -1,
        "planck_id": 10003000, "planck_file": _D + "DT", "ross_id": 10004000, "ross_file": _D + "DT",
        "eps_id": -1}),
    ("A5keV", "C"): Material("C", "A5keV", 6, 12.011, 2.2, {
        "eeos_id": 75901, "eeos_file": _D + "Carbon", "ieos_id": 75902, "ieos_file": _D + "Carbon",
        "z_id": -1, "planck_id": 50003000, "planck_file": _D + "Carbon", "ross_id": 50004000,
        "ross_file": _D + "Carbon", "eps_id": -1}),
}


def family_of(names) -> str:
    fams = {f for (f, n) in MATERIALS if n in names}
    for fam in ("B20keV", "A5keV"):
        if all((fam, n) in MATERIALS for n in names):
            return fam
    raise ValueError(f"no single opacity family holds all of {sorted(names)} (families: {sorted(fams)})")


def get(family: str, name: str) -> Material:
    return MATERIALS[(family, name)]
