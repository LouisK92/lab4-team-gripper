"""(1) Literature reference anchors at 351 nm, adapted to the rules; (2) a fair family tournament (SDM-1 regions per
standard pulse family, each with target size, seeded by its default + its reference anchor, plus intuition guesses).

usage: python scripts/references_and_tournament.py [--calls 10] [--skip-refs] [--families a,b,...]

Anchors are APPROXIMATIONS of published pulse shapes (shape only; rescaled to 0-15 ns, <= 330 TW, energy budget),
on our best solid-DT target (R_DT 790 um, Be 65 um). Stored with source 'reference' and the origin in params['_ref'].
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import config, db, pulse, runner, sdm1, space  # noqa: E402

a = sys.argv[1:]
CALLS = int(a[a.index("--calls") + 1]) if "--calls" in a else 10
WL = 351
E = config.energy_target_mj(WL)
TARGET = {"r_dt_um": 790.0, "abl_um": 65.0, "abl_mat": "Be", "abl_rho_frac": 1.0}
con = db.connect()


def kf_params(t, p):
    """Exact knots_free parameters for a (t, P) shape (relative powers; energy closure rescales)."""
    pl = pulse.Pulse(np.array(t, float), np.array(p, float))
    kf = pulse.to_knots_free(pl)
    q = {f"d{i}": v for i, v in enumerate(kf["dts"])}
    q.update({f"u{i + 1}": v for i, v in enumerate(kf["logp"])})
    return f"kf:{len(kf['logp'])}|1L", q


# ---------------------------------------------------------------------------------------------- 1) anchors
REFS = []
# MULTI-IFE CPC 2016 direct-drive example (2015DIR.input): ttab 12..22.7 ns, peak 630 TW -> shift to 0, keep shape
t = np.array([12, 15, 18.7, 20, 20.8, 21.8, 22.7]) - 12 + 0.2
pw = np.array([1.3, 15, 80, 200, 480, 630, 430]) * 330 / 630
REFS.append(("MULTI-IFE 2015DIR example pulse (Ramis & Meyer-ter-Vehn 2016), shifted to t=0, scaled to <=330 TW",
             *kf_params([0.0, *t, t[-1] + 0.2], [0.0, *pw, 0.0])))
# LLE triple-picket (OMEGA cryo, ~30 kJ) scaled hydro-equivalently: times x (1 MJ / 30 kJ)^(1/3) ~ 3.2
s = 3.2
tp = [0, 0.05, 0.15, 0.2, 0.55, 0.6, 0.7, 0.75, 1.1, 1.15, 1.25, 1.3, 1.9, 2.2, 3.4, 3.6]
pp = [0, 1, 1, 0.05, 0.05, 1.1, 1.1, 0.05, 0.05, 1.3, 1.3, 0.1, 0.1, 3.0, 3.0, 0]
REFS.append(("LLE-style triple-picket OMEGA pulse, times x3.2 (hydro-equivalent 30 kJ -> 1 MJ), relative powers",
             *kf_params([x * s for x in tp], [max(v, 0.0) for v in pp])))
# Shock ignition (Betti/Perkins-type): assembly pulse ~ 60-70 % of energy at low power, then 330 TW spike
REFS.append(("shock-ignition (Betti 2007 / Perkins 2009 type): low-adiabat assembly + late 330 TW spike",
             "std:shock_ignition|1L", {"p_p_foot": 10.0, "p_t_foot": 5.0, "p_t_ramp": 2.5, "p_p_comp": 90.0,
                                       "p_t_spike_rise": 0.3, "p_w_spike": 1.0, "p_p_spike": 330.0}))
# NIF-like 4-shock staircase (indirect-drive heritage), shocks timed to coalesce late
REFS.append(("NIF-like 4-step (4-shock) staircase, levels ~ 1:4:12:40, timed to fill the window",
             "std:staircase|1L", {"p_l1": 8.0, "p_l2": 30.0, "p_l3": 95.0, "p_d1": 6.0, "p_d2": 2.5, "p_d3": 2.0,
                                  "p_t_step": 0.4, "p_p_main": 330.0}))
# Kidder homogeneous isentropic compression of a solid sphere (Kidder 1974/76): our best Kidder knobs
REFS.append(("Kidder homogeneous isentropic compression of a solid sphere (Kidder 1974/76), best knobs (#907)",
             "std:kidder|1L", {"p_p0": 4.07, "p_tc": 13.41, "p_p_main": 330.0, "p_n_knots": 30}))

if "--skip-refs" not in a:
    cid = db.campaign(con, f"{WL}-reference-anchors", WL, "mixed", None, TARGET,
                      description="Literature reference pulses (approximate shapes) adapted to the rules, on our best "
                                  "solid-DT target. Benchmark + seeds.")
    items = []
    for why, par, q in REFS:
        qq = {**TARGET, **q, "_ref": why}
        try:
            items.append((par, qq, space.make_design(par, qq, WL)))
        except (pulse.PulseError, ValueError) as e:
            db.insert_invalid(con, cid, "reference", WL, par, qq, str(e))
            print("invalid reference:", why, e)
    for r in runner.run_batch(items, cid, "reference", verbose=False, dedupe=False):
        print(f"  reference {r['score'] if r['score'] is None else round(r['score'], 4)}: {r['params']['_ref']}")

# ---------------------------------------------------------------------------------------------- 2) tournament
SIZE = {"r_dt_um": [600.0, 950.0], "abl_um": [40.0, 100.0]}
FAM = {
    "staircase": ({"p_l1": [2.0, 40.0, "log"], "p_l2": [8.0, 120.0, "log"], "p_l3": [30.0, 330.0, "log"],
                   "p_d1": [1.0, 9.0], "p_d2": [0.5, 5.0], "p_d3": [0.3, 4.0], "p_t_step": [0.1, 1.0],
                   "p_p_main": [250.0, 330.0]},
                  {"p_l1": 10.0, "p_l2": 40.0, "p_l3": 120.0, "p_d1": 3.0, "p_d2": 2.0, "p_d3": 1.5, "p_t_step": 0.3,
                   "p_p_main": 330.0}),
    "shock_ignition": ({"p_p_foot": [2.0, 40.0, "log"], "p_t_foot": [1.0, 10.0], "p_t_ramp": [0.3, 4.0],
                        "p_p_comp": [40.0, 250.0], "p_t_spike_rise": [0.1, 1.0], "p_w_spike": [0.2, 2.0],
                        "p_p_spike": [200.0, 330.0]},
                       {"p_p_foot": 15.0, "p_t_foot": 4.0, "p_t_ramp": 1.5, "p_p_comp": 150.0, "p_t_spike_rise": 0.3,
                        "p_w_spike": 0.6, "p_p_spike": 330.0}),
    "picket_foot_main": ({"p_p_picket": [10.0, 330.0, "log"], "p_w_picket": [0.1, 0.8], "p_t_gap": [0.1, 3.0],
                          "p_p_foot": [2.0, 40.0, "log"], "p_t_foot": [1.0, 10.0], "p_t_ramp": [0.3, 4.0],
                          "p_p_main": [250.0, 330.0]},
                         {"p_p_picket": 100.0, "p_w_picket": 0.4, "p_t_gap": 1.0, "p_p_foot": 15.0, "p_t_foot": 3.0,
                          "p_t_ramp": 1.0, "p_p_main": 330.0}),
    "double_picket": ({"p_p_pk1": [10.0, 330.0, "log"], "p_w_pk1": [0.1, 0.6], "p_gap1": [0.1, 3.0],
                       "p_p_pk2": [10.0, 330.0, "log"], "p_w_pk2": [0.1, 0.6], "p_gap2": [0.1, 4.0],
                       "p_t_ramp": [0.3, 4.0], "p_p_main": [250.0, 330.0]},
                      {"p_p_pk1": 80.0, "p_w_pk1": 0.3, "p_gap1": 0.8, "p_p_pk2": 150.0, "p_w_pk2": 0.3,
                       "p_gap2": 1.0, "p_t_ramp": 1.0, "p_p_main": 330.0}),
    "foot_main": ({"p_p_foot": [1.0, 60.0, "log"], "p_t_foot": [1.0, 12.0], "p_t_ramp": [0.3, 5.0],
                   "p_p_main": [200.0, 330.0]},
                  {"p_p_foot": 20.0, "p_t_foot": 4.0, "p_t_ramp": 1.0, "p_p_main": 330.0}),
}
# hand guesses per family (intuition): reference anchor if one exists + longer/lower-adiabat variants
HAND = {
    "staircase": [{"params": REFS[3][2], "why": "reference anchor: NIF-like 4-step"},
                  {"params": {**REFS[3][2], "p_l1": 5.0, "p_d1": 7.5},
                   "why": "lower, longer first step: lower adiabat, use the full window like Kidder"}],
    "shock_ignition": [{"params": REFS[2][2], "why": "reference anchor: shock ignition"},
                       {"params": {**REFS[2][2], "p_p_foot": 5.0, "p_t_foot": 7.0},
                        "why": "Kidder-like low 5 TW foot for longer, spike late"}],
    "picket_foot_main": [{"params": {"p_p_picket": 40.0, "p_w_picket": 0.3, "p_t_gap": 1.5, "p_p_foot": 5.0,
                                     "p_t_foot": 8.0, "p_t_ramp": 2.5, "p_p_main": 330.0},
                          "why": "weak picket (adiabat shaping) + Kidder-like 5 TW foot filling the window"}],
    "double_picket": [{"params": {"p_p_pk1": 30.0, "p_w_pk1": 0.2, "p_gap1": 1.5, "p_p_pk2": 60.0, "p_w_pk2": 0.2,
                                  "p_gap2": 3.0, "p_t_ramp": 3.0, "p_p_main": 330.0},
                       "why": "weak, well separated pickets, long ramp: LLE-like but stretched to the window"}],
    "foot_main": [{"params": {"p_p_foot": 5.0, "p_t_foot": 10.0, "p_t_ramp": 2.5, "p_p_main": 330.0},
                   "why": "Kidder lesson: ~5 TW foot for ~10 ns, steep late ramp"}],
}
fams = a[a.index("--families") + 1].split(",") if "--families" in a else list(FAM)
for fam in fams:
    b, default = FAM[fam]
    bounds = {**{k: (tuple(v) if not isinstance(v[0], str) else v) for k, v in b.items()},
              **{k: tuple(v) for k, v in SIZE.items()}}
    name = f"{WL}-tournament-{fam}"
    par = f"std:{fam}|1L"
    fixed = {"abl_mat": "Be", "abl_rho_frac": 1.0}
    cid = db.campaign(con, name, WL, par, space.sdm_space(bounds), fixed, "351-reference-anchors",
                      description=f"Family tournament: {fam} pulse knobs + R_DT + ablator, SDM-1 + guesses")
    seed = {**default, "r_dt_um": 790.0, "abl_um": 65.0, **fixed, "_seed": "family default on best target"}
    items = [(par, seed, space.make_design(par, seed, WL))] if True else []
    hand = [{"params": {**h["params"], "r_dt_um": 790.0, "abl_um": 65.0}, "why": h["why"]} for h in HAND.get(fam, [])]
    try:
        runner.run_batch(items, cid, "seed", verbose=False)
    except Exception as e:  # noqa: BLE001
        print("seed failed", e)
    sdm1.run_campaign(name, par, WL, bounds, fixed, CALLS, parent="351-reference-anchors",
                      hand_guesses=hand)   # guesses fill the worker pool by default
