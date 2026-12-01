"""Generate publication-grade ACS 2-column benchmark figure from results.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

# Exact ACS publication figure rcParams (Word.md)
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "mathtext.fontset": "custom",
    "mathtext.rm": "Arial",
    "mathtext.it": "Arial:italic",
    "mathtext.bf": "Arial:bold",
    "font.size": 7,
    "axes.titlesize": 7,
    "axes.labelsize": 7,
    "xtick.labelsize": 6,
    "ytick.labelsize": 6,
    "legend.fontsize": 6,
    "axes.linewidth": 0.6,
    "lines.linewidth": 1.0,
    "lines.markersize": 3,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "xtick.minor.size": 1.5,
    "ytick.minor.size": 1.5,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.minor.width": 0.4,
    "ytick.minor.width": 0.4,
    "legend.frameon": False,
    "legend.handlelength": 1.5,
    "figure.dpi": 300,
    "savefig.dpi": 600,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
})

SINGLE = 3.25
DOUBLE = 7.0

# Calm academic palette (no Orange+Navy)
SLATE_BLUE = "#356996"
FOREST_GREEN = "#1E7A56"
BURGUNDY = "#A63A50"
COOL_GRAY = "#7A828A"
TEAL = "#2B8C9E"


def plot_benchmarks(results_path: Path, out_dir: Path) -> tuple[Path, Path]:
    data = json.loads(results_path.read_text(encoding="utf-8"))
    atomistic = data["atomistic_scaling"]
    polyhedra = data["polyhedra_scaling"]
    cycles = data.get("blender_cycles")

    out_dir.mkdir(parents=True, exist_ok=True)
    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(DOUBLE, 2.55), gridspec_kw={"width_ratios": [1.15, 1.0]})
    fig.subplots_adjust(wspace=0.28)

    # Panel (a): Scaling vs Atom Count (log-log)
    n_cu = np.array([r["n_atoms"] for r in atomistic], dtype=float)
    t_conv = np.array([r["convert_ms"] for r in atomistic], dtype=float)
    t_bond = np.array([r["bonds_ms"] for r in atomistic], dtype=float)
    t_vp = np.array([r["viewport_scene_ms"] for r in atomistic], dtype=float)

    n_ba = np.array([r["n_atoms"] for r in polyhedra], dtype=float)
    t_poly = np.array([r["polyhedra_ms"] for r in polyhedra], dtype=float)

    ax_a.loglog(n_cu, t_vp, "-o", color=SLATE_BLUE, label="ViewportScene total (Cu)")
    ax_a.loglog(n_cu, t_bond, "-s", color=FOREST_GREEN, label="Spatial-hash bonds (Cu)")
    ax_a.loglog(n_cu, t_conv, "-^", color=TEAL, label="ASE neutral convert (Cu)")
    ax_a.loglog(n_ba, t_poly, "-D", color=BURGUNDY, label=r"Polyhedra detect (BaTiO$_3$)")

    # Reference O(N) slope line
    x_ref = np.array([120.0, 12000.0])
    scale_ref = t_vp[-1] / n_cu[-1] * 1.45
    ax_a.loglog(x_ref, x_ref * scale_ref, "--", color=COOL_GRAY, linewidth=0.75, label=r"Linear $\mathcal{O}(N)$ slope")

    ax_a.set_xlabel("Number of atoms, $N$")
    ax_a.set_ylabel("Wall-clock time (ms)")
    ax_a.set_xlim(25, 22000)
    ax_a.legend(loc="upper left", fontsize=5.8)
    ax_a.text(-0.14, 1.04, "(a)", transform=ax_a.transAxes, fontsize=8, fontweight="bold", va="bottom", ha="left")

    # Panel (b): Cold CLI vs Persistent Warm Cycles Daemon
    if cycles:
        labels = [
            "Cold CLI\n(final quality)",
            "Warm daemon\n(final quality)",
            "Warm daemon\n(1st preview)",
            "Warm daemon\n(cached preview)",
        ]
        values = [
            float(cycles["cold_cli_median_ms"]),
            float(cycles["warm_final_median_ms"]),
            float(cycles["warm_preview_first_build_ms"]),
            float(cycles["warm_preview_orbit_median_ms"]),
        ]
        yerrs = [
            float(cycles.get("cold_cli_sd_ms", 0.0)),
            float(cycles.get("warm_final_sd_ms", 0.0)),
            0.0,
            float(cycles.get("warm_preview_orbit_sd_ms", 0.0)),
        ]
        colors = [COOL_GRAY, SLATE_BLUE, TEAL, FOREST_GREEN]
        x = np.arange(len(labels))
        bars = ax_b.bar(
            x,
            values,
            yerr=yerrs,
            capsize=2.5,
            error_kw={"elinewidth": 0.7, "ecolor": "#222222"},
            width=0.56,
            color=colors,
            edgecolor="#222222",
            linewidth=0.5,
        )

        sp_preview = cycles.get("warm_preview_orbit_speedup_vs_cold", cycles.get("warm_preview_orbit_speedup", 1.0))
        top_ref = max(v + e for v, e in zip(values, yerrs))
        for idx, (bar, val, err) in enumerate(zip(bars, values, yerrs)):
            if idx == 0:
                txt = f"{val:.0f} ms\n(1.0x)"
            elif idx == 1:
                txt = f"{val:.0f} ms\n({cycles['warm_final_speedup']:.1f}x)"
            elif idx == 2:
                sp = values[0] / max(1e-6, val)
                txt = f"{val:.0f} ms\n({sp:.1f}x)"
            else:
                txt = f"{val:.0f} ms\n({sp_preview:.1f}x*)"
            ax_b.text(
                bar.get_x() + bar.get_width() * 0.5,
                val + err + top_ref * 0.03,
                txt,
                ha="center",
                va="bottom",
                fontsize=5.8,
            )

        ax_b.set_xticks(x)
        ax_b.set_xticklabels(labels, fontsize=5.8)
        ax_b.set_ylabel("Cycles render latency (ms)")
        ax_b.set_ylim(0, top_ref * 1.24)
    else:
        ax_b.text(0.5, 0.5, "Blender Cycles data unavailable", ha="center", va="center", transform=ax_b.transAxes)
        ax_b.set_axis_off()

    ax_b.text(-0.14, 1.04, "(b)", transform=ax_b.transAxes, fontsize=8, fontweight="bold", va="bottom", ha="left")

    pdf_path = out_dir / "benchmark_performance.pdf"
    png_path = out_dir / "benchmark_performance.png"
    fig.savefig(pdf_path)
    fig.savefig(png_path, dpi=600)
    plt.close(fig)
    return pdf_path, png_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plot ATMOS benchmark results in ACS style.")
    parser.add_argument("--input", type=Path, default=Path(__file__).resolve().parent / "results.json")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "figures")
    args = parser.parse_args(argv)
    pdf_p, png_p = plot_benchmarks(args.input, args.out_dir)
    print(f"Saved -> {pdf_p} and {png_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
