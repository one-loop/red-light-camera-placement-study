"""
06d_robustness.py  —  does the Model 2 result survive other reasonable choices?

Each row re-runs Model 2 (gap at equal traffic and road type) with one choice
changed. If the sign and rough size hold across rows, the finding does not
hinge on any single choice.

WRITES  tables/6d_robustness.csv, figures/6d_robustness.png
"""

import os

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from helpers import FIGURES, NEIGH, TABLES, UNIT, common_support, load, logit_ame, sample

matplotlib.use("Agg")
T = load()


def recode(**changes):
    """Copy of the table with camera codes changed for some site groups."""
    t = T.copy()
    for mask_name, value in changes.items():
        mask = {
            "removed": (t.camera == 1) & (t.removed == 1),
            "early_or_undated": (t.camera == 1) & ~t.go_live_year.between(2007, 2011),
            "ambiguous": t.camera_status == "ambiguous",
            "new_2017_18": t.camera_status == "new_2017_18",
        }[mask_name]
        t.loc[mask, "camera"] = value
    return t


VARIANTS = [
    ("Main: Census 2000, 1/4 mile, 2006 traffic (busier street)", T, {}),
    ("Cameras installed 2007-11 only", recode(early_or_undated=np.nan), {}),
    ("ACS 2005-09 instead of Census 2000", T, {"vintage": "a09"}),
    ("1/2-mile circle", T, {"radius": "h"}),
    ("Traffic = sum of both streets", T, {"traffic": "log_t06_sum"}),
    ("Traffic count within 200 m only", T, {"max_dist": 200}),
    ("Primary/secondary streets only (strict universe)", T, {"strict": True}),
    ("Both streets major only", T, {"both_only": True}),
    ("Modern traffic (2022-26) instead of 2006", T, {"traffic": "log_tmod"}),
    ("Removed cameras coded as no camera (portal-only view)", recode(removed=0.0), {}),
    ("Removed cameras dropped", recode(removed=np.nan), {}),
    ("2 unclear sites coded as cameras", recode(ambiguous=1.0), {}),
    ("2017-18 sites coded as no camera", recode(new_2017_18=0.0), {}),
]

rows = []
for label, t, kw in VARIANTS:
    s, ctrl = common_support(sample(t, **kw))
    for v, (lab, _) in NEIGH.items():
        rows.append({"variant": label, "variable": lab, "unit": UNIT[v],
                     **logit_ame(s, v, ctrl)})
    # ward clustering for the main spec
    if label.startswith("Main"):
        for v, (lab, _) in NEIGH.items():
            rows.append({"variant": "Main, SEs clustered by 2003 ward", "variable": lab,
                         "unit": UNIT[v], **logit_ame(s, v, ctrl, cluster="ward_2003")})
    print(f"  done: {label}  (n = {len(s):,}, cameras = {int(s.camera.sum())})")

res = pd.DataFrame(rows)
res.to_csv(os.path.join(TABLES, "6d_robustness.csv"), index=False)

order = list(dict.fromkeys(res.variant))
pd.set_option("display.width", 250)
tab = res.assign(est=res.apply(lambda r: f"{r.ame_pp:+.2f} [{r.lo:+.2f},{r.hi:+.2f}]", axis=1))
print()
print("Model 2 AME, percentage points [95% CI] (per 10 pp; income per $10k)")
print(tab.pivot(index="variant", columns="variable", values="est").reindex(order).to_string())

# ---------------------------------------------------------------- figure
INK, MUTED, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e8e7e3"
plt.rcParams.update({"font.size": 8, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": INK,
                     "figure.facecolor": SURFACE, "axes.facecolor": SURFACE})
vars_ = list(dict.fromkeys(res.variable))
fig, axes = plt.subplots(1, len(vars_), figsize=(15, 5.2), sharey=True)
y = np.arange(len(order))[::-1]
for ax, v in zip(axes, vars_):
    d = res[res.variable == v].set_index("variant").reindex(order)
    main = d.index.str.startswith("Main")
    for sel, color in ((~main, "#2a78d6"), (main, "#eb6834")):
        ax.errorbar(d.ame_pp[sel], y[sel], xerr=[d.ame_pp[sel] - d.lo[sel], d.hi[sel] - d.ame_pp[sel]],
                    fmt="o", color=color, ecolor=color, elinewidth=1.5, markersize=4, capsize=0)
    ax.axvline(0, color=MUTED, linewidth=0.8)
    ax.set_title(f"{v}\n({d.unit.iloc[0]})", loc="left", fontsize=9)
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
axes[0].set_yticks(y, order)
fig.supxlabel("Change in probability of a camera by 2011 (percentage points), 95% CI; orange = main specification",
              fontsize=8, color=MUTED)
fig.tight_layout()
fig.savefig(os.path.join(FIGURES, "6d_robustness.png"), dpi=200, bbox_inches="tight")
