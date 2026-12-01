"""Fixed rules from the brief and local paths. Everything the organizers fix lives here, nowhere else."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # marvel-fusion/
MULTI_DIR = ROOT / "multi-ife"
MULTI_BIN = MULTI_DIR / "m150304" / "multi"
TABLES_DIST = MULTI_DIR / "m150304" / "tables"       # MULTI distribution tables
TABLES_LIB = MULTI_DIR / "tables_lib"                # MULTI-3D.2026.2 material library
WORK_DIR = ROOT / "runs" / "work"                    # scratch run dirs (gitignored)
DB_PATH = ROOT / "db" / "runs.sqlite"                # tracked: every explored setting

CODE_VERSION = "MULTI-IFE m150304 (unmodified, gfortran -O2)"

# --- laser (brief section 1) ---
WAVELENGTHS_NM = (351, 527, 1053)
ENERGY_MJ = {351: 1.0, 527: 1.5, 1053: 2.0}          # delivered (incident) energy, fixed
P_MAX_TW = 330.0                                     # max power at any time
T_WINDOW_NS = (0.0, 15.0)                            # laser off afterwards
MIN_KNOT_SPACING_NS = 0.1
T_EXIT_S = 100e-9                                    # simulation runs to 100 ns

# --- MULTI-IFE fixed settings (brief section 3) ---
FIXED_PARAMETERS = {
    "igeo": 3, "xmin": 0.0, "model": 0, "flf": 0.06, "zmin": 0.1, "iradia": 1, "ihydro": 1,
    "ileft": 1, "iright": 0, "betal": 0.0, "betar": 0.0,
}
# Not fixed by the brief: free, but must be physically plausible (organizers, 2026-12-01). Defaults:
# ion heat conduction on, symmetric centre (full reflection of radiation at r = 0), EOS tension allowed.
ASSUMED_PARAMETERS = {"iheation": 1, "inegpre": 1, "alphal": 1.0, "alphar": 0.0,
                      "fheat": 8.0, "fei": 2.0, "flaser": 26.0, "itype": 2, "tau": 0.0, "trad": 0.0}
LASER_3D = {"itype": 4, "nr": 100, "bexp": 8.0, "fwhm_per_R0": 1.78, "rmax_per_R0": 3.55,
            "pimax": 1e19, "pitime": 1e-9}           # pimax/pitime: table units TW / ns

# --- scoring zoning (brief section 3) ---
SCORING_DT_CELLS = 400
SCORING_ABLATOR_CELL_UM = 0.15

# --- target ---
DT_ICE_DENSITY = 0.25        # g/cm^3, cryogenic solid DT (confirmed with organizers)
CRYO_TEMP_EV = 1.6e-3        # ~18.6 K
FORBIDDEN_MATERIALS = {"CH", "HDC", "Polystyrene", "Plastic"}
# Foams and graphite-density carbon are allowed if realistic (organizers). Layer density may be below solid;
# we bound it at FOAM_MIN_FRACTION of solid density (and never above solid density).
FOAM_MIN_FRACTION = 0.02
# Energy: incident energy must not exceed the budget (organizers: equal or less is fine).
ENERGY_TOL = 1e-4
# MULTI integrates P dt with its own time steps (~0.3 % above the exact table integral on sharp edges), and the
# organizers take the energy MULTI reports. We aim pulses at this fraction of the budget so MULTI stays below it
# (MULTI read up to +0.55 % above the table integral for steep Kidder cut-offs).
ENERGY_TARGET_FRACTION = 0.99   # 0.995 overshot by up to 0.55 % in MULTI (runs 672, 673, 790); rhoR cost of -1 % energy ~0.1 %


def energy_target_mj(wavelength_nm: int) -> float:
    return ENERGY_MJ[wavelength_nm] * ENERGY_TARGET_FRACTION
