"""
Generates high-resolution publication-grade Ishikawa (Fishbone) Diagram for Stage 8+ TQM.
Analyzes root causes of Duplicate Entries across the 6Ms.
"""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches

OUTPUT_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = OUTPUT_DIR / "ishikawa_fishbone.png"


def generate_fishbone():
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"

    fig, ax = plt.subplots(figsize=(16.5, 9.0), dpi=300)
    ax.set_xlim(-2.4, 15.2)
    ax.set_ylim(-1.1, 9.1)
    ax.axis("off")

    # Central Spine (Horizontal line from left to right)
    spine_x = [0.2, 11.4]
    spine_y = [4.0, 4.0]
    ax.plot(spine_x, spine_y, color="#1e3a8a", linewidth=5, zorder=2)

    # Fish Head (Problem Statement Box on the right)
    head_box = patches.FancyBboxPatch(
        (11.4, 2.7),
        3.2,
        2.6,
        boxstyle="round,pad=0.2",
        facecolor="#ef4444",
        edgecolor="#b91c1c",
        linewidth=2.5,
        zorder=3,
    )
    ax.add_patch(head_box)
    ax.text(
        13.0,
        4.0,
        "EFFECT:\nDuplicate Entries\nin Online\nAssessments",
        ha="center",
        va="center",
        color="#ffffff",
        fontsize=12.5,
        fontweight="bold",
        linespacing=1.35,
        zorder=5,
    )

    # 6 Branches (3 Top, 3 Bottom) - wide horizontal spacing to avoid label overlap
    branches = [
        # TOP 3 BRANCHES
        {
            "name": "MAN (People)",
            "start": (2.6, 4.0),
            "end": (1.4, 7.5),
            "subcauses": [
                ("Double-clicking Submit", 1.57, 7.0),
                ("Multiple Browser Tabs", 1.85, 6.2),
                ("Impatient Retries (Lag)", 2.12, 5.4),
                ("Accidental Copy-Paste", 2.40, 4.6),
            ],
            "color": "#2563eb",
            "y_offset": 0.4,
        },
        {
            "name": "METHOD (Process)",
            "start": (6.4, 4.0),
            "end": (5.2, 7.5),
            "subcauses": [
                ("Missing Search-Before-Add", 5.37, 7.0),
                ("Lack of Poka-Yoke Dialogs", 5.65, 6.2),
                ("Non-Idempotent APIs", 5.92, 5.4),
                ("No Atomic DB Transactions", 6.20, 4.6),
            ],
            "color": "#0284c7",
            "y_offset": 0.4,
        },
        {
            "name": "MACHINE (Technology)",
            "start": (10.2, 4.0),
            "end": (9.0, 7.5),
            "subcauses": [
                ("Network Latency & Lag", 9.17, 7.0),
                ("Unthrottled Endpoints", 9.45, 6.2),
                ("SQLite Concurrency Locks", 9.72, 5.4),
                ("Browser Cache & bfcache", 10.00, 4.6),
            ],
            "color": "#059669",
            "y_offset": 0.4,
        },
        # BOTTOM 3 BRANCHES
        {
            "name": "MATERIAL (Data)",
            "start": (2.6, 4.0),
            "end": (1.4, 0.5),
            "subcauses": [
                ("Multi-Space Variations", 1.57, 1.0),
                ("Case Variations (A vs a)", 1.85, 1.8),
                ("Blank / Empty Payloads", 2.12, 2.6),
                ("Inconsistent MCQ Options", 2.40, 3.4),
            ],
            "color": "#d97706",
            "y_offset": -0.4,
        },
        {
            "name": "MEASUREMENT (Testing)",
            "start": (6.4, 4.0),
            "end": (5.2, 0.5),
            "subcauses": [
                ("Missing Concurrency Tests", 5.37, 1.0),
                ("Incomplete Schema Check", 5.65, 1.8),
                ("Single-Threaded Mocks", 5.92, 2.6),
                ("Unvalidated Cache Checks", 6.20, 3.4),
            ],
            "color": "#7c3aed",
            "y_offset": -0.4,
        },
        {
            "name": "MILIEU (Environment)",
            "start": (10.2, 4.0),
            "end": (9.0, 0.5),
            "subcauses": [
                ("Simultaneous Exam Starts", 9.17, 1.0),
                ("Campus Wi-Fi Dropouts", 9.45, 1.8),
                ("Cross-Browser Form Quirks", 9.72, 2.6),
                ("Restricted Sandboxes", 10.00, 3.4),
            ],
            "color": "#db2777",
            "y_offset": -0.4,
        },
    ]

    for b in branches:
        # Draw main diagonal branch line
        bx = [b["start"][0], b["end"][0]]
        by = [b["start"][1], b["end"][1]]
        ax.plot(bx, by, color=b["color"], linewidth=3.2, zorder=2)

        # Draw Branch Category Header Box
        header_y = b["end"][1] - 0.28 + b["y_offset"] * 0.4
        header_patch = patches.FancyBboxPatch(
            (b["end"][0] - 1.35, header_y),
            2.7,
            0.66,
            boxstyle="round,pad=0.14",
            facecolor=b["color"],
            edgecolor="#0f172a",
            linewidth=1.5,
            zorder=4,
        )
        ax.add_patch(header_patch)
        ax.text(
            b["end"][0],
            header_y + 0.33,
            b["name"],
            ha="center",
            va="center",
            color="#ffffff",
            fontsize=10.5,
            fontweight="bold",
            zorder=6,
        )

        # Draw horizontal sub-cause ribs and text
        for text, sx, sy in b["subcauses"]:
            rib_len = 0.9
            ax.plot([sx - rib_len, sx], [sy, sy], color=b["color"], linewidth=1.5, linestyle="--", zorder=2)
            ax.text(
                sx - rib_len - 0.06,
                sy,
                text,
                ha="right",
                va="center",
                fontsize=8.3,
                color="#1e293b",
                fontweight="bold",
                zorder=5,
                bbox=dict(boxstyle="square,pad=0.1", facecolor="#ffffff", edgecolor="none", alpha=0.88),
            )

    # Title Banner & Pre-Release Scope Subtitle
    fig.suptitle(
        "Pre-Release Internal QA & Design Ishikawa (6M): Root Causes of Duplicate Entries",
        fontsize=14.5,
        fontweight="bold",
        color="#0f172a",
        y=0.975,
    )
    ax.set_title(
        "Scope: Proactive Architecture Analysis & Internal QA Defects DEF-001–DEF-020 (Pre-Deployment — Not Field Telemetry)",
        fontsize=10.0,
        color="#475569",
        pad=10,
    )

    fig.tight_layout(rect=[0, 0, 1, 0.935])
    plt.savefig(OUTPUT_FILE, dpi=300)
    print(f"Ishikawa fishbone diagram successfully generated: {OUTPUT_FILE}")


if __name__ == "__main__":
    generate_fishbone()
