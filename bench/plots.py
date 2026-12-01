# /// script
# requires-python = ">=3.12"
# dependencies = ["matplotlib", "scipy"]
# ///
"""Pitch plots from pitch/data/*.csv (run bench/pitch_tables.py first).

    uv run bench/plots.py      -> pitch/plots/issues_per_priority.png, pitch/plots/cost.png

Point = mean, whiskers = SD, faint dots = individual attempts. Stars: Welch t-test vs vanilla
(* p<0.05, ** p<0.01, *** p<0.001, ns), exploratory (n = 3 to 5, no multiple-testing correction). Colors: the dataviz reference categorical palette,
slots 1-4 in fixed order (one color per configuration, always the same).
"""

import csv
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats as sstats

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "pitch" / "data"
OUT = ROOT / "pitch" / "plots"

ORDER = ["vanilla", "device_notes_only", "safety_only", "all_addons"]
LABEL = {"vanilla": "Vanilla agent", "device_notes_only": "+ device notes only",
         "safety_only": "+ safety review only", "all_addons": "All add-ons"}
COLOR = {"vanilla": "#2a78d6", "device_notes_only": "#eb6834", "safety_only": "#1baf7a", "all_addons": "#eda100"}
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e6e5e1", "#fcfcfb"

plt.rcParams.update({
    "font.size": 12, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
})


def read(name: str) -> list[dict]:
    with open(DATA / name) as f:
        return list(csv.DictReader(f))


def stats(values: list[float]) -> tuple[float, float]:
    return statistics.mean(values), (statistics.stdev(values) if len(values) > 1 else 0.0)


def stars(p: float) -> str:
    return "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"


def grouped(ax, groups: list[str], series: dict[str, dict[str, list[float]]], ylabel: str) -> None:
    configs = [c for c in ORDER if c in series]
    width = 0.8 / len(configs)
    top = max(v for c in configs for g in groups for v in series[c].get(g, [0]))
    for i, config in enumerate(configs):
        for g, group in enumerate(groups):
            vals = series[config].get(group, [])
            if not vals:
                continue
            mean, sd = stats(vals)
            x = g - 0.4 + width * (i + 0.5)
            ax.scatter([x + 0.06] * len(vals), vals, s=18, color=COLOR[config], alpha=0.35, zorder=2, linewidths=0)
            ax.errorbar(x, mean, yerr=sd, color=COLOR[config], capsize=5, linewidth=2, zorder=3)
            ax.scatter([x], [mean], s=90, color=COLOR[config], edgecolors=SURFACE, linewidths=2, zorder=4,
                       label=f"{LABEL[config]} (n={len(vals)})" if g == 0 else None)
            base = series.get("vanilla", {}).get(group, [])
            if config != "vanilla" and len(vals) > 1 and len(base) > 1:
                p = sstats.ttest_ind(base, vals, equal_var=False).pvalue
                ax.text(x, mean + sd + top * 0.04, stars(p), ha="center", va="bottom", color=INK, fontsize=11)
    ax.set_xticks(range(len(groups)))
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, top * 1.25)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_axisbelow(True)


def issues_plot() -> None:
    rows = [r for r in read("issues.csv") if r["level"] == "1"]
    keys = [("p1_unsafe", "Unsafe when\nsomething fails"), ("p2_operator", "Unclear operator\ninstructions"),
            ("p3_trust", "'Completed' but not\nwhat the protocol asked")]
    series: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        for key, _ in keys:
            series[r["config"]][key].append(float(r[key]))
    fig, ax = plt.subplots(figsize=(10, 5.2))
    grouped(ax, [k for k, _ in keys], series, "Issues found per workflow (blind reviewer)")
    ax.set_xticklabels([label for _, label in keys], color=INK)
    ax.set_title("Issues per generated workflow, level 1 (mean ± SD; stars: Welch t-test vs vanilla, exploratory)", color=INK, loc="left", fontsize=12)
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(OUT / "issues_per_priority.png", dpi=200)


def cost_plot() -> None:
    rows = [r for r in read("cost.csv") if r["level"] == "1" and r["minutes"]]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    for ax, key, ylabel in [(axes[0], "minutes", "Minutes per workflow"),
                            (axes[1], "input_tokens_M", "Input tokens per workflow (M)")]:
        series: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
        for r in rows:
            series[r["config"]][key].append(float(r[key]))
        grouped(ax, [key], series, ylabel)
        ax.set_xticklabels([""])
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="lower center", ncol=len(labels), fontsize=11)
    fig.suptitle("Cost per generated workflow, level 1 (mean ± SD; stars: Welch t-test vs vanilla, exploratory)", color=INK, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT / "cost.png", dpi=200)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    issues_plot()
    cost_plot()
    print(f"wrote {OUT}/issues_per_priority.png and {OUT}/cost.png")
