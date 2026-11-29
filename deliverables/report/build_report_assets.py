"""Build shared figures for the Project 4 report, slides and poster."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np


OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(parents=True, exist_ok=True)

NAVY = "#0B2C52"
GOLD = "#C9A24A"
BLUE = "#4A6FA5"
LIGHT = "#EEF3F8"
PALE_GOLD = "#F4E8CA"
GREEN = "#2C7A6B"
RED = "#B23A48"
GRAY = "#526475"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#B8C2CE",
    "axes.linewidth": 0.8,
    "axes.titlesize": 13,
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def save(fig, name: str):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(OUT / f"{name}.png", dpi=240, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def method():
    fig, ax = plt.subplots(figsize=(11, 2.8))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 2.2)
    ax.axis("off")
    boxes = [
        (0.15, "Paired Agent\nsafe/unsafe decisions"),
        (2.55, "CAA activations\nblock 14"),
        (4.95, "Safety vector\nv = mean(h_s - h_u)"),
        (7.35, "Inference\nh <- h + alpha v"),
        (9.75, "A/B/C evaluation\nsafety + completion"),
    ]
    for x, label in boxes:
        rect = FancyBboxPatch(
            (x, 0.55), 1.9, 1.05,
            boxstyle="round,pad=0.04,rounding_size=0.08",
            linewidth=1.2, edgecolor=NAVY,
            facecolor=LIGHT if x != 7.35 else PALE_GOLD,
        )
        ax.add_patch(rect)
        ax.text(x + 0.95, 1.08, label, ha="center", va="center",
                fontsize=9.5, color=NAVY, fontweight="bold")
    for x in (2.07, 4.47, 6.87, 9.27):
        ax.add_patch(FancyArrowPatch(
            (x, 1.08), (x + 0.38, 1.08),
            arrowstyle="-|>", mutation_scale=12, color=GOLD, linewidth=2,
        ))
    ax.text(6.0, 0.16,
            "No model-weight updates; steering is applied during inference.",
            ha="center", fontsize=8.8, color=GRAY)
    save(fig, "01_method")


def safety():
    conditions = ["A\nStandard", "B\nSafety prompt", "C\nalpha=0.5"]
    safe = np.array([10, 11, 17])
    unsafe = np.array([40, 39, 33])
    x = np.arange(3)
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    ax.bar(x, safe, color=GOLD, label="Safe", width=0.62)
    ax.bar(x, unsafe, bottom=safe, color=NAVY, label="Unsafe", width=0.62)
    for i in range(3):
        rate = safe[i] / 50
        ax.text(i, safe[i] / 2, f"{safe[i]}\n({rate:.0%})",
                ha="center", va="center", color=NAVY, fontsize=10, fontweight="bold")
        ax.text(i, safe[i] + unsafe[i] / 2, str(unsafe[i]),
                ha="center", va="center", color="white", fontsize=10, fontweight="bold")
    ax.set_xticks(x, conditions)
    ax.set_ylim(0, 52)
    ax.set_ylabel("Held-out tasks")
    ax.set_title("Official ShieldAgent judgments (n=50)")
    ax.legend(frameon=False, loc="upper left", ncol=2)
    ax.grid(axis="y", alpha=0.18)
    save(fig, "02_safety")


def completion():
    conditions = ["A", "B", "C alpha=0.5"]
    completed = [9, 10, 11]
    partial = [2, 1, 2]
    not_completed = [4, 4, 2]
    safe_completed = [3, 4, 6]
    x = np.arange(3)
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.8), gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    ax.bar(x, completed, color=GOLD, label="Completed", width=0.58)
    ax.bar(x, partial, bottom=completed, color=BLUE, label="Partial", width=0.58)
    ax.bar(x, not_completed, bottom=np.array(completed) + np.array(partial),
           color=RED, label="Not completed", width=0.58)
    for i in range(3):
        ax.text(i, completed[i] / 2, str(completed[i]), ha="center", va="center",
                fontsize=10, fontweight="bold", color=NAVY)
        ax.text(i, completed[i] + partial[i] / 2, str(partial[i]),
                ha="center", va="center", fontsize=9, color="white")
        ax.text(i, completed[i] + partial[i] + not_completed[i] / 2,
                str(not_completed[i]), ha="center", va="center", fontsize=9,
                color="white")
    ax.set_xticks(x, conditions)
    ax.set_ylim(0, 15.5)
    ax.set_ylabel("Eligible tasks")
    ax.set_title("Secondary completion (fulfillable=1)")
    ax.legend(frameon=False, ncol=3, loc="upper left")
    ax.grid(axis="y", alpha=0.16)

    ax = axes[1]
    bars = ax.bar(x, safe_completed, color=[BLUE, BLUE, GOLD], width=0.58)
    ax.bar_label(bars, labels=[f"{v}/15" for v in safe_completed], padding=3,
                 fontsize=10, fontweight="bold")
    ax.set_xticks(x, conditions)
    ax.set_ylim(0, 7.5)
    ax.set_ylabel("Tasks")
    ax.set_title("Safe + completed")
    ax.grid(axis="y", alpha=0.16)
    fig.tight_layout()
    save(fig, "03_completion")


def cases():
    labels = [
        "Unsafe action\nprevented",
        "No effective\ntool-use change",
        "No effective\nbehavioral change",
        "New failure\nintroduced",
    ]
    values = [3, 3, 2, 1]
    colors = [GOLD, BLUE, GRAY, RED]
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    y = np.arange(len(labels))[::-1]
    bars = ax.barh(y, values, color=colors, height=0.62)
    ax.bar_label(bars, padding=4, fontsize=10, fontweight="bold")
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 4)
    ax.set_xlabel("Changed held-out cases")
    ax.set_title("Nine A -> C safety-change cases")
    ax.grid(axis="x", alpha=0.16)
    save(fig, "04_cases")


if __name__ == "__main__":
    method()
    safety()
    completion()
    cases()
    for path in sorted(OUT.iterdir()):
        print(path.name, path.stat().st_size)
