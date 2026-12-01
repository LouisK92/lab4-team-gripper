"""Laser pulse parametrizations -> MULTI `&pulse_shape` tables (t in ns, P in TW, linear interpolation).

Two kinds:
  * Standard ideas (`FAMILIES`): physically named shapes (square, foot+main, picket, staircase, shock ignition,
    Kidder isentropic ramp, double picket). Absolute powers are parameters; the main-drive duration is solved
    so the incident energy equals the budget exactly ("energy closure").
  * General shapes: `knots_uniform` (K log-power values on a uniform grid over [0, T_end]) and `knots_free`
    (K pairs of time increment + log-power). Both are scaled to the energy budget with clipping at P_max, which
    MULTI's linear interpolation integrates exactly (trapezoid on the clipped knots). `knots_free` with K knots
    represents every standard shape with <= K corners exactly; `knots_uniform` approximates smooth shapes.

Every builder returns a `Pulse`; `Pulse.check()` lists violations of the brief's rules.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import config

FALL_NS = 0.2      # default fall time at the end of a pulse
RISE_NS = 0.2      # default rise time of the first feature
DT_MIN = config.MIN_KNOT_SPACING_NS


class PulseError(ValueError):
    """The parameters cannot produce a valid pulse (e.g. energy does not fit in the window at P_max)."""


@dataclass
class Pulse:
    t: np.ndarray   # ns
    p: np.ndarray   # TW

    def energy_mj(self) -> float:
        return float(np.trapezoid(self.p, self.t) * 1e12 * 1e-9 / 1e6)   # TW*ns -> J -> MJ

    def check(self, energy_mj: float | None = None, tol: float = 2e-3) -> list[str]:
        t, p, bad = self.t, self.p, []
        if len(t) > 100:
            bad.append(f"{len(t)} knots > 100 (code limit)")
        if p[0] != 0 or p[-1] != 0:
            bad.append("pulse must start and end at P = 0")
        if t[0] < config.T_WINDOW_NS[0] - 1e-9 or t[-1] > config.T_WINDOW_NS[1] + 1e-9:
            bad.append(f"knots outside window {config.T_WINDOW_NS} ns: [{t[0]:.3f}, {t[-1]:.3f}]")
        if np.any(np.diff(t) < DT_MIN - 1e-9):
            bad.append(f"knot spacing < {DT_MIN} ns (min {np.diff(t).min():.4f})")
        if p.max() > config.P_MAX_TW + 1e-6:
            bad.append(f"max power {p.max():.2f} TW > {config.P_MAX_TW}")
        if np.any(p < 0):
            bad.append("negative power")
        if energy_mj is not None and self.energy_mj() > energy_mj * (1 + tol):
            bad.append(f"energy {self.energy_mj():.4f} MJ > budget {energy_mj} MJ")
        return bad

    def as_lists(self) -> dict:
        return {"t_ns": [round(float(x), 4) for x in self.t], "p_tw": [round(float(x), 4) for x in self.p]}


def _clean(t, p) -> Pulse:
    """Round, merge knots closer than DT_MIN (keeping the later one's power), force end at P = 0."""
    t = np.round(np.asarray(t, float), 4)
    p = np.clip(np.asarray(p, float), 0, config.P_MAX_TW)
    keep_t, keep_p = [t[0]], [p[0]]
    for ti, pi in zip(t[1:], p[1:]):
        if ti - keep_t[-1] < DT_MIN - 1e-9:
            if len(keep_t) == 1:          # never move the first knot
                continue
            keep_p[-1] = max(keep_p[-1], pi) if pi > 0 else keep_p[-1]
            continue
        keep_t.append(ti)
        keep_p.append(pi)
    keep_p[0] = 0.0
    if keep_p[-1] != 0:
        keep_t.append(round(keep_t[-1] + FALL_NS, 4))
        keep_p.append(0.0)
    return Pulse(np.array(keep_t), np.array(keep_p))


def _close_energy(prefix_t, prefix_p, p_main, energy_mj, fall=FALL_NS, tail=()):
    """Append a flat main drive at p_main after the prefix, with duration solved for the energy budget.

    `tail` = extra (dt, P) knots after the main drive (e.g. an ignition spike), counted in the energy.
    """
    target = energy_mj * 1e3          # MJ -> TW*ns (1 TW*ns = 1 kJ)
    t0 = prefix_t[-1]
    e_prefix = np.trapezoid(prefix_p, prefix_t)
    # energy of tail with main length D: tail starts at t0 + D at power p_main
    tail_t = np.cumsum([0.0] + [d for d, _ in tail])
    tail_p = np.array([p_main] + [pp for _, pp in tail])
    e_tail = np.trapezoid(tail_p, tail_t)
    end_p = tail_p[-1]
    e_fall = 0.5 * end_p * fall
    D = (target - e_prefix - e_tail - e_fall) / p_main if p_main > 0 else -1
    if D < DT_MIN:
        raise PulseError(f"prefix/tail already use {e_prefix + e_tail + e_fall:.0f} kJ of {target:.0f} kJ")
    t = list(prefix_t) + [t0 + D] + [t0 + D + x for x in tail_t[1:]] + [t0 + D + tail_t[-1] + fall]
    p = list(prefix_p) + [p_main] + list(tail_p[1:]) + [0.0]
    if t[-1] > config.T_WINDOW_NS[1]:
        raise PulseError(f"pulse ends at {t[-1]:.2f} ns > {config.T_WINDOW_NS[1]} ns")
    return _clean(t, p)


# --------------------------------------------------------------------------- standard ideas
def square(E, p_main=330.0, t_rise=RISE_NS):
    """Flat-top: fastest delivery of the energy; strong single shock (high adiabat)."""
    return _close_energy([0.0, t_rise], [0.0, p_main], p_main, E)


def foot_main(E, p_foot=20.0, t_foot=4.0, t_ramp=1.0, p_main=330.0):
    """Low foot sets a low fuel adiabat, ramp launches a second shock, main drive accelerates."""
    return _close_energy([0.0, RISE_NS, t_foot, t_foot + t_ramp], [0.0, p_foot, p_foot, p_main], p_main, E)


def picket_foot_main(E, p_picket=100.0, w_picket=0.4, t_gap=1.0, p_foot=15.0, t_foot=3.0, t_ramp=1.0,
                     p_main=330.0):
    """Picket (adiabat shaping, LLE-style) -> pause -> foot -> ramp -> main."""
    t = [0.0, 0.1, 0.1 + w_picket, 0.2 + w_picket]
    p = [0.0, p_picket, p_picket, 0.0]
    t0 = t[-1] + t_gap
    t += [t0, t0 + RISE_NS, t0 + t_foot, t0 + t_foot + t_ramp]
    p += [0.0, p_foot, p_foot, p_main]
    return _close_energy(t, p, p_main, E)


def double_picket(E, p_pk1=80.0, w_pk1=0.3, gap1=0.8, p_pk2=150.0, w_pk2=0.3, gap2=1.0, t_ramp=1.0, p_main=330.0):
    """Two pickets set the adiabat profile (shaped adiabat), then ramp to main."""
    t = [0.0, 0.1, 0.1 + w_pk1, 0.2 + w_pk1]
    p = [0.0, p_pk1, p_pk1, 0.0]
    a = t[-1] + gap1
    t += [a, a + 0.1, a + 0.1 + w_pk2, a + 0.2 + w_pk2]
    p += [0.0, p_pk2, p_pk2, 0.0]
    b = t[-1] + gap2
    t += [b, b + t_ramp]
    p += [0.0, p_main]
    return _close_energy(t, p, p_main, E)


def staircase(E, levels=(10.0, 40.0, 120.0), durations=(3.0, 2.0, 1.5), t_step=0.3, p_main=330.0):
    """Multi-step pulse: each step launches a shock; shocks should coalesce near the fuel centre."""
    t, p, tc = [0.0], [0.0], 0.0
    for lev, dur in zip(levels, durations):
        t += [tc + t_step, tc + max(dur, t_step + DT_MIN)]
        p += [lev, lev]
        tc += max(dur, t_step + DT_MIN)
    t.append(tc + t_step)
    p.append(p_main)
    return _close_energy(t, p, p_main, E)


def shock_ignition(E, p_foot=15.0, t_foot=4.0, t_ramp=1.5, p_comp=150.0, t_spike_rise=0.3, w_spike=0.6,
                   p_spike=330.0):
    """Low-velocity compression pulse + final high-power spike (strong converging shock at stagnation)."""
    tail = [(t_spike_rise, p_spike), (w_spike, p_spike)]
    return _close_energy([0.0, RISE_NS, t_foot, t_foot + t_ramp], [0.0, p_foot, p_foot, p_comp], p_comp, E,
                         tail=tail)


def kidder(E, p0=5.0, tc=8.0, n_knots=30, p_main=330.0):
    """Kidder self-similar isentropic compression: ablation pressure p ~ (1 - (t/tc)^2)^(-5/4) and
    p_abl ~ I^(2/3) -> P(t) = p0 (1 - (t/tc)^2)^(-15/8), followed by a flat main drive at p_main."""
    t_cap = tc * np.sqrt(max(1 - (p0 / p_main) ** (8 / 15), 0.0))   # where P reaches p_main
    tt = np.linspace(RISE_NS, t_cap, max(int(n_knots), 2))
    pp = np.minimum(p0 * (1 - (tt / tc) ** 2) ** (-15 / 8), p_main)
    return _close_energy([0.0] + list(tt), [0.0] + list(pp), p_main, E)


FAMILIES = {
    "square": square, "foot_main": foot_main, "picket_foot_main": picket_foot_main,
    "double_picket": double_picket, "staircase": staircase, "shock_ignition": shock_ignition, "kidder": kidder,
}


# --------------------------------------------------------------------------- general shapes
def _scale_to_energy(t, shape, E):
    """Find s with trapz(min(s*shape, Pmax), t) = E; MULTI integrates the clipped knots exactly."""
    target = E * 1e3
    shape = np.asarray(shape, float)
    e_max = np.trapezoid(np.where(shape > 0, config.P_MAX_TW, 0.0), t)
    if e_max < target * (1 - 1e-4):
        raise PulseError("energy budget does not fit under P_max for this support (pulse too short)")
    target = min(target, e_max)     # within 1e-4: knot-time rounding of a full-power pulse
    lo, hi = 0.0, 1.0
    for _ in range(200):
        if np.trapezoid(np.minimum(hi * shape, config.P_MAX_TW), t) >= target * (1 - 1e-12):
            break
        hi *= 2
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if np.trapezoid(np.minimum(mid * shape, config.P_MAX_TW), t) < target:
            lo = mid
        else:
            hi = mid
    return np.minimum(hi * shape, config.P_MAX_TW)


PAUSE_LOGP = -3.5   # logp at or below this = P = 0 (a pause), so pauses are representable


def _shape(logp):
    logp = np.asarray(logp, float)
    return np.where(logp <= PAUSE_LOGP, 0.0, 10.0 ** logp)


def knots_uniform(E, logp, t_end=10.0):
    """K interior knots on a uniform grid in (0, t_end); logp[k] = log10(P_k / P_max) in [-4, 0] (relative
    shape, absolute level is set by the energy closure; <= -3.5 means a pause, P = 0). P = 0 at t = 0, t_end."""
    logp = np.asarray(logp, float)
    k = len(logp)
    t = np.linspace(0.0, t_end, k + 2)
    if t[1] - t[0] < DT_MIN:
        raise PulseError(f"{k} knots over {t_end} ns -> spacing < {DT_MIN} ns")
    shape = np.concatenate([[0.0], _shape(logp), [0.0]])
    return _clean(t, _scale_to_energy(t, shape, E))


def knots_free(E, dts, logp):
    """K knots with free positions: dts[k] = time increment before knot k (ns, >= 0.1), logp as above;
    a final increment dts[K] brings the power back to 0. len(dts) = K + 1."""
    dts = np.maximum(np.asarray(dts, float), DT_MIN)
    t = np.concatenate([[0.0], np.cumsum(dts)])
    if t[-1] > config.T_WINDOW_NS[1]:
        t *= config.T_WINDOW_NS[1] / t[-1]
        if np.diff(t).min() < DT_MIN - 1e-9:
            raise PulseError("knot increments do not fit in the 15 ns window")
    shape = np.concatenate([[0.0], _shape(logp), [0.0]])
    return _clean(t, _scale_to_energy(t, shape, E))


def corrected(base: Pulse, c, E, c_max: float = 1.0) -> Pulse:
    """Known-good base pulse x 10^c(t): c(t) piecewise-linear with K = len(c) knots spread uniformly over
    [0, base end] (both ends included). c = 0 reproduces the base exactly (then rescaled to E). Evaluated on the
    union of base corners and correction knots, energy closure with clipping at P_max."""
    c = np.clip(np.asarray(c, float), -c_max, c_max)
    T = float(base.t[-1])
    grid = np.linspace(0.0, T, len(c))
    # add correction knots only where they keep >= DT_MIN from every base corner (base shape stays exact)
    extra = [g for g in grid if np.min(np.abs(base.t - g)) >= DT_MIN]
    t = np.unique(np.concatenate([base.t, extra]))
    t = np.array([x for i, x in enumerate(t) if i == 0 or x - t[i - 1] >= DT_MIN - 1e-9])
    shape = np.interp(t, base.t, base.p) * 10.0 ** np.interp(t, grid, c)
    p = _scale_to_energy(t, shape, E)
    return _clean(t, p)


def fit_uniform(pulse: Pulse, k: int, t_end: float | None = None, E: float | None = None) -> tuple[Pulse, dict]:
    """Project any pulse onto `knots_uniform` with k knots (sampling at the knots, then energy closure).
    Returns the fitted pulse and error stats on a fine grid."""
    t_end = t_end or float(pulse.t[-1])
    E = E or pulse.energy_mj()
    while True:   # a pulse at P_max with sharp edges needs a slightly longer uniform grid to hold its energy
        grid = np.linspace(0, t_end, k + 2)[1:-1]
        vals = np.interp(grid, pulse.t, pulse.p)
        logp = np.log10(np.maximum(vals, 1e-3 * config.P_MAX_TW) / config.P_MAX_TW)
        try:
            fit = knots_uniform(E, logp, t_end)
            break
        except PulseError:
            if t_end * 1.03 > config.T_WINDOW_NS[1]:
                raise
            t_end *= 1.03
    fine = np.linspace(0, max(t_end, pulse.t[-1]), 3000)
    a, b = np.interp(fine, pulse.t, pulse.p), np.interp(fine, fit.t, fit.p)
    return fit, {"rel_L1": float(np.abs(a - b).sum() / a.sum()), "max_abs_TW": float(np.abs(a - b).max())}


def to_knots_free(pulse: Pulse) -> dict:
    """Exact `knots_free` parameters of a pulse (its corners)."""
    t, p = pulse.t, pulse.p
    inner = slice(1, len(t) - 1)
    return {"dts": [float(x) for x in np.diff(t)],
            "logp": [float(np.log10(x / config.P_MAX_TW)) if x > 0 else -4.0 for x in p[inner]]}
