"""
Generates high-resolution publication-grade Ishikawa (Fishbone) Diagram for Stage 8 TQM.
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

    fig, ax = plt.subplots(figsize=(15, 8.5), dpi=300)
    ax.set_xlim(-1.2, 13)
    ax.set_ylim(-1, 9)
    ax.axis("off")

    # Central Spine (Horizontal line from left to right)
    spine_x = [0.5, 9.8]
    spine_y = [4.0, 4.0]
    ax.plot(spine_x, spine_y, color="#1e3a8a", linewidth=5, zorder=2)

    # Fish Head (Problem Statement Box on the right)
    head_box = patches.FancyBboxPatch(
        (9.8, 2.7),
        2.9,
        2.6,
        boxstyle="round,pad=0.2",
        facecolor="#ef4444",
        edgecolor="#b91c1c",
        linewidth=2.5,
        zorder=3,
    )
    ax.add_patch(head_box)
    ax.text(
        11.25,
        4.0,
        "EFFECT:\nDuplicate Entries\nin Online\nAssessments",
        ha="center",
        va="center",
        color="#ffffff",
        fontsize=12,
        fontweight="bold",
        linespacing=1.3,
    )

    # 6 Branches (3 Top, 3 Bottom)
    # 4 subcauses per 6M category matching fishbone.md exactly
    branches = [
        # TOP 3 BRANCHES
        {
            "name": "MAN (People)",
            "start": (2.2, 4.0),
            "end": (1.0, 7.5),
            "subcauses": [
                ("Double-clicking Submit", 1.17, 7.0),
                ("Multiple Browser Tabs", 1.45, 6.2),
                ("Impatient Retries (Lag)", 1.72, 5.4),
                ("Accidental Copy-Paste", 2.00, 4.6),
            ],
            "color": "#2563eb",
            "y_offset": 0.4,
        },
        {
            "name": "METHOD (Process)",
            "start": (5.2, 4.0),
            "end": (4.0, 7.5),
            "subcauses": [
                ("Missing Search-Before-Add", 4.17, 7.0),
                ("Lack of Poka-Yoke Dialogs", 4.45, 6.2),
                ("Non-Idempotent APIs", 4.72, 5.4),
                ("No Atomic DB Transactions", 5.00, 4.6),
            ],
            "color": "#0284c7",
            "y_offset": 0.4,
        },
        {
            "name": "MACHINE (Technology)",
            "start": (8.2, 4.0),
            "end": (7.0, 7.5),
            "subcauses": [
                ("Network Latency & Server Lag", 7.17, 7.0),
                ("Unthrottled Endpoints", 7.45, 6.2),
                ("SQLite Concurrency Locks", 7.72, 5.4),
                ("Async Event Loop Freezes", 8.00, 4.6),
            ],
            "color": "#059669",
            "y_offset": 0.4,
        },
        # BOTTOM 3 BRANCHES
        {
            "name": "MATERIAL (Data)",
            "start": (2.2, 4.0),
            "end": (1.0, 0.5),
            "subcauses": [
                ("Untrimmed Whitespaces", 1.17, 1.0),
                ("Case Variations (A vs a)", 1.45, 1.8),
                ("Blank / Empty Payloads", 1.72, 2.6),
                ("Inconsistent MCQ Options", 2.00, 3.4),
            ],
            "color": "#d97706",
            "y_offset": -0.4,
        },
        {
            "name": "MEASUREMENT (Testing)",
            "start": (5.2, 4.0),
            "end": (4.0, 0.5),
            "subcauses": [
                ("Missing Concurrency Tests", 4.17, 1.0),
                ("Incomplete Schema Check", 4.45, 1.8),
                ("Single-Threaded Mocks", 4.72, 2.6),
                ("Unvalidated UI Form Assertions", 5.00, 3.4),
            ],
            "color": "#7c3aed",
            "y_offset": -0.4,
        },
        {
            "name": "MILIEU (Environment)",
            "start": (8.2, 4.0),
            "end": (7.0, 0.5),
            "subcauses": [
                ("Simultaneous Exam Starts", 7.17, 1.0),
                ("Campus Wi-Fi Dropouts", 7.45, 1.8),
                ("Cross-Browser Form Quirks", 7.72, 2.6),
                ("Restricted Sandboxes", 8.00, 3.4),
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

        # Draw Branch Category Header Box (enhanced readability & size)
        header_patch = patches.FancyBboxPatch(
            (b["end"][0] - 1.05, b["end"][1] - 0.28 + b["y_offset"] * 0.4),
            2.1,
            0.62,
            boxstyle="round,pad=0.15",
            facecolor=b["color"],
            edgecolor="#0f172a",
            linewidth=1.4,
            zorder=4,
        )
        ax.add_patch(header_patch)
        ax.text(
            b["end"][0],
            b["end"][1] + b["y_offset"] * 0.4 + 0.03,
            b["name"],
            ha="center",
            va="center",
            color="#ffffff",
            fontsize=10.5,
            fontweight="bold",
        )

        # Draw horizontal sub-cause ribs and text
        for text, sx, sy in b["subcauses"]:
            rib_len = 1.15
            ax.plot([sx - rib_len, sx], [sy, sy], color=b["color"], linewidth=1.5, linestyle="--", zorder=2)
            ax.text(
                sx - rib_len - 0.05,
                sy,
                text,
                ha="right",
                va="center",
                fontsize=8.5,
                color="#1e293b",
                fontweight="bold",
            )

    # Title Banner
    plt.title(
        "Ishikawa (Fishbone) Cause-and-Effect Diagram: Root Causes of Duplicate Entries",
        fontsize=14.5,
        fontweight="bold",
        pad=16,
        color="#0f172a",
    )

    fig.tight_layout()
    plt.savefig(OUTPUT_FILE, dpi=300)
    print(f"Ishikawa fishbone diagram successfully generated: {OUTPUT_FILE}")


if __name__ == "__main__":
    generate_fishbone()
