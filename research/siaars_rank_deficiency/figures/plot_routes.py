"""Render the per-input speedup distributions from the released median timing tables.

Run from any directory, after extracting the experiment beside figures/. Optional
arguments select an alternate results directory and output directory. Requires
matplotlib; no plotting dependency is needed to verify the experiment.
"""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import geometric_mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator, PercentFormatter

HERE = Path(__file__).resolve().parent
STYLES = (("Changed route (50 inputs)", "#006b64", "-"),
          ("Same route (133 inputs)", "#65556f", "--"))


def read_cases(path):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    by_id = {}
    for row in rows:
        name = row["id"]
        if name in by_id or row["candidate_status"] != row["previous_status"]:
            raise ValueError(f"Unmatched or repeated decision for {name}")
        ratio = float(row["previous_ms"]) / float(row["candidate_ms"])
        if not (math.isfinite(ratio) and ratio > 0):
            raise ValueError(f"Invalid timing for {name}")
        by_id[name] = (row["previous_path"], row["candidate_path"], ratio)
    return by_id


def distribution(cases, changed):
    return sorted(ratio for old, new, ratio in cases.values()
                  if (old != new) == changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=HERE.parent / "experiment/results")
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    cold = read_cases(args.results / "case_timings.csv")
    warm = read_cases(args.results / "warm_cases.csv")
    if cold.keys() != warm.keys() or any(cold[k][:2] != warm[k][:2] for k in cold):
        raise ValueError("The paired experiments differ in input or route.")
    cold_summary = json.loads((args.results / "benchmark_summary.json").read_text())
    warm_summary = json.loads((args.results / "warm_summary.json").read_text())

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                        "axes.labelcolor": "#263b41", "text.color": "#263b41",
                        "axes.edgecolor": "#678086", "xtick.color": "#263b41",
                        "ytick.color": "#263b41", "pdf.fonttype": 42,
                        "savefig.facecolor": "white"})
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.13), sharex=True, sharey=True)
    for ax, cases, label, published in zip(
            axes, (cold, warm), ("A   Cold process", "B   Warm worker"),
            (cold_summary["changed_route"]["vs_previous"]["geomean"],
             warm_summary["changed"]["geomean"])):
        ax.set_xscale("log")
        ax.set_xlim(0.60, 10.5)
        ax.set_ylim(-0.025, 1.035)
        ax.xaxis.set_major_locator(FixedLocator([2/3, 1, 2, 4, 8]))
        ax.set_xticklabels(["⅔×", "1×", "2×", "4×", "8×"])
        ax.xaxis.set_minor_locator(NullLocator())
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.grid(axis="y", color="#dce3e4", linewidth=0.55)
        ax.axvline(1, color="#333b3b", linewidth=1, linestyle=":", zorder=1)
        ax.set_title(label, loc="left", pad=6, fontweight="bold", fontsize=10)
        for changed, (caption, color, style) in zip((True, False), STYLES):
            values = distribution(cases, changed)
            count = len(values)
            if count != (50 if changed else 133):
                raise ValueError("Unexpected cohort size")
            if changed and (values[0] <= 1 or not math.isclose(geometric_mean(values), published)):
                raise ValueError("Changed-route ratios differ from the released summary")
            xs = [0.60, *values, 10.5]
            ys = [0, *(i / count for i in range(1, count + 1)), 1]
            ax.step(xs, ys, where="post", label=caption, color=color, linestyle=style,
                    linewidth=1.8, zorder=3 if changed else 2)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(length=3, pad=3)
    axes[0].set_ylabel("Fraction of cohort at or below ratio")
    fig.supxlabel("Speed ratio per input (previous runtime / candidate runtime)", x=0.55,
                  y=0.14, fontsize=9)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=2, frameon=False, loc="lower center",
               bbox_to_anchor=(0.55, -0.005), handlelength=2.6)
    fig.subplots_adjust(left=0.105, right=0.985, bottom=0.295, top=0.89, wspace=0.13)
    args.out.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out / "route_speedups.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(args.out / "route_speedups.png", dpi=230)
    plt.close(fig)


if __name__ == "__main__":
    main()
