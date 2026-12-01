"""Check every standard pulse idea against the brief's rules, and how well the general parametrizations
represent them: knots_free reproduces each standard shape exactly (corners -> knots); knots_uniform with K knots
approximates it (relative L1 error on a fine grid). Writes results/pulse_param_test.json and a figure."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mf import config, pulse  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(exist_ok=True)

E = config.energy_target_mj(351)
report = {}
for name, fn in pulse.FAMILIES.items():
    p = fn(E)
    viol = p.check(config.ENERGY_MJ[351], tol=config.ENERGY_TOL)
    kf = pulse.to_knots_free(p)
    k = len(kf["logp"])
    p2 = pulse.knots_free(E, kf["dts"], kf["logp"])
    exact = bool(np.allclose(np.interp(np.linspace(0, 15, 3000), p.t, p.p),
                             np.interp(np.linspace(0, 15, 3000), p2.t, p2.p), atol=0.05))
    fits = {}
    for K in (8, 12, 16, 24, 32):
        try:
            _, err = pulse.fit_uniform(p, K)
            fits[K] = round(err["rel_L1"], 4)
        except pulse.PulseError as e:
            fits[K] = f"n/a ({e})"
    report[name] = {"n_corners": len(p.t), "energy_mj": round(p.energy_mj(), 5), "t_end_ns": float(p.t[-1]),
                    "violations": viol, "knots_free_K": k, "knots_free_exact": exact, "knots_uniform_rel_L1": fits}
    print(f"{name:18s} corners={len(p.t):3d} E={p.energy_mj():.4f} end={p.t[-1]:5.2f}ns viol={viol} "
          f"kf(K={k}) exact={exact}  ku relL1={fits}")

(OUT / "pulse_param_test.json").write_text(json.dumps(report, indent=1))

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(len(pulse.FAMILIES), 1, figsize=(8, 2.0 * len(pulse.FAMILIES)), sharex=True)
    for ax, (name, fn) in zip(axs, pulse.FAMILIES.items()):
        p = fn(E)
        ax.plot(p.t, p.p, "k-", lw=2, label=f"{name} (standard)")
        for K, c in ((12, "tab:orange"), (24, "tab:blue")):
            f, err = pulse.fit_uniform(p, K)
            ax.plot(f.t, f.p, "--", color=c, label=f"knots_uniform K={K} (L1 {err['rel_L1']:.2f})")
        ax.set_ylabel("P [TW]")
        ax.legend(fontsize=7, loc="upper left")
    axs[-1].set_xlabel("t [ns]")
    fig.tight_layout()
    fig.savefig(OUT / "pulse_param_test.png", dpi=110)
    print("figure:", OUT / "pulse_param_test.png")
except ImportError:
    pass
