"""Fast consistency checks (no MULTI runs). Run before every campaign: python scripts/selftest.py

Catches the bugs found on 2026-12-01: pulse tables truncated by MULTI's 80-char line buffer, and
parametrization -> builder mismatches (staircase ran as a square pulse).
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import config, deck, pulse, space  # noqa: E402

TARGET = {"r_dt_um": 700, "abl_mat": "Be", "abl_um": 50, "abl_rho_frac": 1.0}
fails = 0


def check(cond, msg):
    global fails
    if not cond:
        fails += 1
        print("FAIL", msg)


for wl in config.WAVELENGTHS_NM:
    E = config.energy_target_mj(wl)
    for name, fn in pulse.FAMILIES.items():
        try:
            direct = fn(E)
        except pulse.PulseError as e:   # defaults are tuned for 351 nm: a physical limit, not a bug
            print(f"note {wl} {name}: default parameters infeasible ({e})")
            continue
        d = space.make_design(f"std:{name}|1L", TARGET, wl)
        check(np.allclose(d.pulse_t_ns, direct.t) and np.allclose(d.pulse_p_tw, direct.p),
              f"{wl} {name}: space.make_design pulse != pulse.{name} defaults")
        check(not d.check(), f"{wl} {name}: violations {d.check()}")
        txt = deck.build_deck(d)
        check(max(len(ln) for ln in txt.splitlines()) <= 80, f"{wl} {name}: deck line > 80 chars")
        check(f"ntab        = {len(d.pulse_t_ns)}," in txt, f"{wl} {name}: ntab mismatch")
        # every pulse value written to the deck
        tab = txt[txt.index("&pulse_shape"):]
        nums = [float(x) for x in tab.replace("ttab", " ").replace("ptab", " ").replace("=", " ")
                .replace(",", " ").split() if x.replace(".", "").replace("-", "").isdigit()]
        check(len(nums) >= 2 * len(d.pulse_t_ns), f"{wl} {name}: pulse values missing in deck")
        kf = pulse.to_knots_free(direct)
        back = pulse.knots_free(E, kf["dts"], kf["logp"])
        grid = np.linspace(0, 15, 2000)
        check(np.allclose(np.interp(grid, direct.t, direct.p), np.interp(grid, back.t, back.p), atol=0.05),
              f"{wl} {name}: knots_free round trip not exact")
    for K in (8, 16, 24):
        q = {"t_end": 10.0, **{f"u{i}": -1.0 + 0.5 * np.sin(i) for i in range(1, K + 1)}, **TARGET}
        d = space.make_design(f"ku:{K}|1L", q, wl)
        check(len(d.pulse_t_ns) == K + 2 and not d.check(), f"{wl} ku:{K}: {len(d.pulse_t_ns)} knots, {d.check()}")
        check(max(len(ln) for ln in deck.build_deck(d).splitlines()) <= 80, f"{wl} ku:{K}: deck line > 80")
    for mats in (("Be",), ("W",), ("C",)):
        d = space.make_design("std:foot_main|1L", {**TARGET, "abl_mat": mats[0]}, wl)
        check(not d.check(), f"{wl} ablator {mats}: {d.check()}")
    d = space.make_design("std:foot_main|2L", {**TARGET, "in_mat": "W", "in_um": 2.0, "in_rho_frac": 1.0}, wl)
    check(not d.check() and d.layers[0][0] == "W", f"{wl} 2L W+Be: {d.layers} {d.check()}")
    d = space.make_design("std:foot_main|1L", {**TARGET, "abl_rho_frac": 0.1}, wl)
    check(abs(d.layers[0][2] - 0.185) < 1e-9 and not d.check(), f"{wl} foam density {d.layers}")

# corrected pulses: c = 0 reproduces the base standard pulse (up to the energy rescale)
for wl in (351,):
    E = config.energy_target_mj(wl)
    for name in ("kidder", "foot_main"):
        base = pulse.FAMILIES[name](E)
        d = space.make_design(f"corr:{name}:20|1L", {**TARGET, **{f"c{i}": 0.0 for i in range(1, 21)}}, wl)
        grid = np.linspace(0, 15, 3000)
        check(np.allclose(np.interp(grid, base.t, base.p), np.interp(grid, d.pulse_t_ns, d.pulse_p_tw), atol=0.05),
              f"corr:{name}: c = 0 does not reproduce the base pulse")
        d2 = space.make_design(f"corr:{name}:20|1L", {**TARGET, **{f"c{i}": 0.3 * np.sin(i) for i in range(1, 21)}}, wl)
        check(not d2.check() and len(d2.pulse_t_ns) <= 100, f"corr:{name} perturbed: {d2.check()}")
        check(max(len(ln) for ln in deck.build_deck(d2).splitlines()) <= 80, f"corr:{name}: deck line > 80")

print("selftest:", "OK" if not fails else f"{fails} failure(s)")
sys.exit(1 if fails else 0)
