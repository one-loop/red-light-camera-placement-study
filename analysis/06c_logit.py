"""
06c_logit.py  —  logistic regressions, one neighborhood variable at a time.

  Model 1: camera ~ X                                   (the raw gap)
  Model 2: camera ~ X + spline(log traffic, 4 df)
                      + both streets major + number of legs  (gap at equal traffic)

Results are average marginal effects: the change in the probability of
having a camera by 2011, in percentage points, per 10 points of X (per
$10,000 for income). Standard errors clustered by community area (77).

Timing, on the 143 camera sites with a known install year (removed sites
and the re-install have none and are dropped, not used as controls):
  - waves: 2004-06 cameras vs never-camera; 2007-11 cameras vs never-camera
  - discrete-time hazard: intersection-years 2004-2011, year effects

WRITES  tables/6c_logit.csv, tables/6c_timing.csv, figures/6c_ame.png
"""

import os

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from helpers import (CONTROLS, FIGURES, NEIGH, TABLES, UNIT, common_support, load,
                     logit_ame, sample)

matplotlib.use("Agg")
t = load()
s = sample(t)
base_rate = s["camera"].mean()
print(f"Sample: {len(s):,} intersections, {int(s.camera.sum())} cameras "
      f"(base rate {base_rate:.1%}); clusters: {s.community_area.nunique()} community areas")

# ---------------------------------------------------------------- traffic
r = smf.logit("camera ~ traffic + both_arterial + C(legs)", s).fit(
    disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(s.community_area)[0]})
me = r.get_margeff(at="overall").summary_frame()
tr = me.loc["traffic"]
ba = me.loc["both_arterial"]
print(f"\nTRAFFIC: doubling traffic raises P(camera) by {100 * tr['dy/dx'] * np.log(2):.1f} pp "
      f"(95% CI {100 * tr['Conf. Int. Low'] * np.log(2):.1f} to {100 * tr['Cont. Int. Hi.'] * np.log(2):.1f}); "
      f"both streets major: +{100 * ba['dy/dx']:.1f} pp "
      f"(95% CI {100 * ba['Conf. Int. Low']:.1f} to {100 * ba['Cont. Int. Hi.']:.1f})")
print(f"  pseudo R2 of traffic + road type alone: {r.prsquared:.3f}")

# ---------------------------------------------------------------- M1 / M2
rows = []
for v, (lab, _) in NEIGH.items():
    m1 = logit_ame(s, v)
    m2 = logit_ame(s, v, CONTROLS)
    m2w = logit_ame(s, v, CONTROLS, cluster="ward_2003")
    rows.append({"variable": lab, "unit": UNIT[v],
                 "m1_ame_pp": m1["ame_pp"], "m1_lo": m1["lo"], "m1_hi": m1["hi"], "m1_p": m1["p"],
                 "m2_ame_pp": m2["ame_pp"], "m2_lo": m2["lo"], "m2_hi": m2["hi"], "m2_p": m2["p"],
                 "m2_odds_ratio": m2["odds_ratio"],
                 "m2_ward_lo": m2w["lo"], "m2_ward_hi": m2w["hi"], "m2_ward_p": m2w["p"],
                 "share_of_raw_gap_explained": 1 - m2["ame_pp"] / m1["ame_pp"],
                 "n": m2["n"], "cameras": m2["n_cam"]})
res = pd.DataFrame(rows)
res.to_csv(os.path.join(TABLES, "6c_logit.csv"), index=False)

print("\nAVERAGE MARGINAL EFFECTS on P(camera by 2011), percentage points")
print(f"  {'':<28} {'Model 1 (raw)':>24}   {'Model 2 (equal traffic)':>28}   ward-clustered p")
for _, x in res.iterrows():
    print(f"  {x.variable:<28} {x.m1_ame_pp:+5.2f} [{x.m1_lo:+5.2f},{x.m1_hi:+5.2f}] p={x.m1_p:.2f}"
          f"   {x.m2_ame_pp:+5.2f} [{x.m2_lo:+5.2f},{x.m2_hi:+5.2f}] p={x.m2_p:.2f}"
          f"   {x.m2_ward_p:.2f}   ({x.unit})")

# ---------------------------------------------------------------- timing
never = t["camera"] == 0
dated = (t["camera"] == 1) & t["go_live_year"].notna()
print(f"\nTIMING: {int(dated.sum())} dated camera sites "
      f"({int(((t.camera == 1) & t.go_live_year.isna()).sum())} undated dropped)")
trows = []
for wave, (a, b) in {"2004-06": (2004, 2006), "2007-11": (2007, 2011)}.items():
    tw = t[never | (dated & t.go_live_year.between(a, b))]
    sw, ctrl = common_support(sample(tw))
    for v, (lab, _) in NEIGH.items():
        m = logit_ame(sw, v, ctrl)
        trows.append({"model": f"wave {wave}", "variable": lab, **m})

# discrete-time hazard
base, ctrl = common_support(sample(t[never | dated]))
years = range(2004, 2012)
panel = []
for y in years:
    at_risk = base[(base.camera == 0) | (base.go_live_year >= y)].copy()
    at_risk["year"] = y
    at_risk["event"] = ((at_risk.camera == 1) & (at_risk.go_live_year == y)).astype(int)
    panel.append(at_risk)
panel = pd.concat(panel, ignore_index=True)
print(f"  hazard panel: {len(panel):,} intersection-years, {panel.event.sum()} events")
for v, (lab, _) in NEIGH.items():
    m = logit_ame(panel, v, ctrl + " + C(year)", outcome="event")
    trows.append({"model": "hazard 2004-11", "variable": lab, **m})
tim = pd.DataFrame(trows)
tim.to_csv(os.path.join(TABLES, "6c_timing.csv"), index=False)
print(tim.assign(est=tim.apply(lambda r: f"{r.ame_pp:+.2f} [{r.lo:+.2f},{r.hi:+.2f}] n_cam={r.n_cam}", axis=1))
      .pivot(index="variable", columns="model", values="est").to_string())
print("  (hazard AMEs are per year; compare its odds ratios:)")
print(tim[tim.model.str.startswith("hazard")][["variable", "odds_ratio", "p"]].round(3).to_string(index=False))

# ---------------------------------------------------------------- figure
INK, MUTED, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e8e7e3"
plt.rcParams.update({"font.size": 9, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": INK,
                     "figure.facecolor": SURFACE, "axes.facecolor": SURFACE})
fig, ax = plt.subplots(figsize=(7.5, 3.6))
y = np.arange(len(res))[::-1]
for off, (pre, color, lab) in zip((0.15, -0.15), (("m1", "#b5b4ae", "Model 1: raw gap"),
                                                  ("m2", "#2a78d6", "Model 2: at equal traffic & road type"))):
    ax.errorbar(res[f"{pre}_ame_pp"], y + off,
                xerr=[res[f"{pre}_ame_pp"] - res[f"{pre}_lo"], res[f"{pre}_hi"] - res[f"{pre}_ame_pp"]],
                fmt="o", color=color, ecolor=color, elinewidth=2, capsize=0, markersize=6, label=lab)
ax.axvline(0, color=MUTED, linewidth=0.8)
ax.set_yticks(y, [f"{v} ({u})" for v, u in zip(res.variable, res.unit)])
ax.set_xlabel("Change in probability of a camera by 2011 (percentage points), 95% CI")
ax.grid(axis="x", color=GRID, linewidth=0.6)
ax.set_axisbelow(True)
for sp in ("top", "right", "left"):
    ax.spines[sp].set_visible(False)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=8)
ax.set_title(f"Neighborhood and camera placement (base rate {base_rate:.1%}, n = {len(s):,})",
             loc="left", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(FIGURES, "6c_ame.png"), dpi=200, bbox_inches="tight")
