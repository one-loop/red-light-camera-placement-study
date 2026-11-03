"""
06a_descriptive.py  —  camera rate by traffic band, poorer vs richer areas.

Within each fifth of traffic, compare the share of intersections that got a
camera in neighborhoods above vs below the city median (of the sample) for
poverty, % Black and % Hispanic.

WRITES  tables/6a_camera_rate_by_traffic.csv, figures/6a_camera_rate_by_traffic.png
"""

import os

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from helpers import FIGURES, TABLES, load, sample

matplotlib.use("Agg")

s = sample(load())
s["traffic_band"] = pd.qcut(s["traffic"], 5, labels=False) + 1
edges = np.exp(pd.qcut(s["traffic"], 5, retbins=True)[1])

PANELS = {"x_pct_poverty": "% in poverty", "x_pct_black": "% Black", "x_pct_hispanic": "% Hispanic"}
rows = []
for col, lab in PANELS.items():
    s["high"] = s[col] > s[col].median()
    g = s.groupby(["traffic_band", "high"])["camera"].agg(["mean", "sum", "size"]).reset_index()
    g["variable"] = lab
    rows.append(g)
tab = pd.concat(rows).rename(columns={"mean": "camera_rate", "sum": "cameras", "size": "intersections"})
tab["group"] = np.where(tab["high"], "above median", "below median")
tab = tab.drop(columns="high")
tab.to_csv(os.path.join(TABLES, "6a_camera_rate_by_traffic.csv"), index=False)

print("Traffic bands (cars/day, 2006):",
      ", ".join(f"{i + 1}: {edges[i]:,.0f}-{edges[i + 1]:,.0f}" for i in range(5)))
print(tab.pivot_table(index=["variable", "traffic_band"], columns="group",
                      values="camera_rate").round(3).to_string())

# ---------------------------------------------------------------- figure
INK, MUTED, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e8e7e3"
LOW, HIGH = "#2a78d6", "#eb6834"
plt.rcParams.update({"font.size": 9, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED,
                     "figure.facecolor": SURFACE, "axes.facecolor": SURFACE})
fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), sharey=True)
w = 0.38
for ax, (col, lab) in zip(axes, PANELS.items()):
    d = tab[tab.variable == lab].pivot(index="traffic_band", columns="group", values="camera_rate")
    x = np.arange(1, 6)
    ax.bar(x - w / 2 - 0.01, d["below median"], w, color=LOW, label=f"Below-median {lab}")
    ax.bar(x + w / 2 + 0.01, d["above median"], w, color=HIGH, label=f"Above-median {lab}")
    ax.set_xticks(x, [f"{edges[i] / 1000:.0f}-{edges[i + 1] / 1000:.0f}k" for i in range(5)])
    ax.set_xlabel("Traffic band, busier street (cars/day, 2006)")
    ax.set_title(lab, loc="left", fontsize=10)
    ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.05))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.legend(frameon=False, loc="upper left", fontsize=8)
axes[0].set_ylabel("Share of intersections with a camera by 2011")
fig.suptitle("Camera rate by 2011 rises with traffic. Within each band, compare the two bars",
             x=0.01, ha="left", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(FIGURES, "6a_camera_rate_by_traffic.png"), dpi=200, bbox_inches="tight")
print("figure written")
