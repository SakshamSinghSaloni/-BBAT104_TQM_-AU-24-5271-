"""
Generates high-resolution publication-grade Pareto Chart for TQM Artefacts.
Synchronized with all 20 empirical defects (DEF-001 through DEF-020) recorded in docs/defect-log.md §3.
"""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

OUTPUT_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = OUTPUT_DIR / "pareto_chart.png"


def generate_pareto():
    # 1. Defect Categories and empirical frequencies matching docs/defect-log.md §3 (Total = 20)
    categories = [
        "UI & Client\nErgonomics",
        "Input Validation &\nError Handling",
        "Interface &\nContract Mismatch",
        "Multi-Tenancy &\nData Isolation",
        "HTTP Caching &\nAsset Pipeline",
        "Game Engine &\nReward Variety",
        "Session Lifecycle\nState Gate",
        "Dependency &\nVersion Conflict",
        "Concurrency &\nDB Locking",
        "Environment &\nHarness Sandbox",
    ]
    counts = np.array([5, 3, 3, 2, 2, 1, 1, 1, 1, 1])
    total_defects = counts.sum()

    # Calculate cumulative percentages
    cum_counts = np.cumsum(counts)
    cum_percentages = (cum_counts / total_defects) * 100

    # 2. Styling configuration (Deep Purple & Cyan EdTech palette)
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    plt.rcParams["axes.edgecolor"] = "#cbd5e1"
    plt.rcParams["axes.linewidth"] = 1.2

    fig, ax1 = plt.subplots(figsize=(14, 6.8), dpi=300)

    # 3. Bar chart (Primary Y-Axis: Defect Frequency)
    bar_colors = [
        "#6d28d9", "#7c3aed", "#8b5cf6", "#9333ea", "#a855f7",
        "#0891b2", "#06b6d4", "#38bdf8", "#60a5fa", "#93c5fd",
    ]
    bars = ax1.bar(
        categories,
        counts,
        color=bar_colors,
        width=0.62,
        edgecolor="#1e1b4b",
        linewidth=1.1,
        zorder=3,
    )
    ax1.set_ylabel("Defect Frequency (Count)", color="#1e1b4b", fontsize=11.5, fontweight="bold", labelpad=10)
    ax1.set_ylim(0, 6.2)
    ax1.yaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    ax1.tick_params(axis="y", labelsize=10, colors="#1e1b4b")
    ax1.tick_params(axis="x", labelsize=8.5, colors="#1e1b4b", rotation=18)
    ax1.grid(axis="y", linestyle="--", alpha=0.5, zorder=0)

    # Add count labels above bars
    for bar in bars:
        yval = bar.get_height()
        ax1.text(
            bar.get_x() + bar.get_width() / 2.0,
            yval + 0.12,
            f"{int(yval)} ({yval/total_defects*100:.0f}%)",
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
            color="#1e1b4b",
        )

    # 4. Cumulative Percentage Line (Secondary Y-Axis)
    ax2 = ax1.twinx()
    ax2.plot(
        categories,
        cum_percentages,
        color="#dc2626",
        marker="o",
        linewidth=2.4,
        markersize=6.5,
        zorder=4,
        label="Cumulative Percentage",
    )
    ax2.set_ylabel("Cumulative Percentage (%)", color="#991b1b", fontsize=11.5, fontweight="bold", labelpad=10)
    ax2.set_ylim(0, 112)
    ax2.yaxis.set_major_formatter(ticker.PercentFormatter())
    ax2.tick_params(axis="y", labelsize=10, colors="#991b1b")

    # Add 80% Pareto Reference Cutoff Line
    ax2.axhline(80, color="#f59e0b", linestyle=":", linewidth=2.2, zorder=2, label="80% Cutoff (Vital Few)")
    ax2.text(
        len(categories) - 0.5,
        82.5,
        "80% Pareto Cutoff",
        color="#b45309",
        fontweight="bold",
        fontsize=9,
        ha="right",
    )

    # Data callout at 80% intersection (Top 6 categories = 16/20 = 80.0%, Top 3 = 55%)
    ax2.annotate(
        f"Top 5 = {cum_percentages[4]:.0f}% | Top 6 = {cum_percentages[5]:.0f}%\n(Vital Few <= 80% Threshold)",
        xy=(5, cum_percentages[5]),
        xytext=(5.4, 52),
        arrowprops=dict(facecolor="#dc2626", shrink=0.06, width=1.5, headwidth=6),
        fontsize=9.2,
        fontweight="bold",
        color="#991b1b",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#fee2e2", edgecolor="#ef4444", alpha=0.92),
    )

    # Title & Pre-Release QA Scope Subtitle
    fig.suptitle(
        "Pre-Release Internal QA Defect Pareto (DEF-001 to DEF-020 — Baseline No. 9)",
        fontsize=13.5,
        fontweight="bold",
        color="#0f172a",
        y=0.985,
    )
    ax1.set_title(
        "Scope: Internal Development & Browser QA Defects Only (Pre-Deployment — Not Post-Launch Field Telemetry)",
        fontsize=10.0,
        color="#475569",
        pad=12,
    )

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(OUTPUT_FILE, dpi=300)
    print(f"Pareto chart successfully generated: {OUTPUT_FILE}")


if __name__ == "__main__":
    generate_pareto()
