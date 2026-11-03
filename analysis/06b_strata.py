"""
06b_strata.py  —  camera vs no-camera neighborhoods at the same traffic.

Intersections are put in strata: tenths of 2006 traffic x (both streets
major or not). Within each stratum we compare the average neighborhood of
camera and no-camera intersections, then average those gaps weighting each
stratum by its number of cameras ("for the typical camera site").

This replaces nearest-neighbour matching: with one matching variable it does
the same job, and unlike NN matching its bootstrap is valid.
95% intervals: 1,000 resamples of whole community areas.

WRITES  tables/6b_strata_gaps.csv
"""

import os

import numpy as np
import pandas as pd

from helpers import NEIGH, TABLES, cluster_bootstrap, load, sample, strata_gap

s = sample(load())
SCALE = {"pct_poverty": 10, "median_income": 1e4, "pct_black": 10,
         "pct_hispanic": 10, "pct_no_car": 10}       # back to pp / dollars

rows = []
for v, (lab, _) in NEIGH.items():
    est = strata_gap(s, v)
    raw = s.loc[s.camera == 1, f"x_{v}"].mean() - s.loc[s.camera == 0, f"x_{v}"].mean()
    boot = cluster_bootstrap(s, lambda b: strata_gap(b, v)["gap"])
    lo, hi = np.percentile(boot, [2.5, 97.5])
    k = SCALE[v]
    rows.append({"variable": lab, "raw_gap": raw * k, "gap_same_traffic": est["gap"] * k,
                 "ci_low": lo * k, "ci_high": hi * k,
                 "camera_mean": s.loc[s.camera == 1, f"x_{v}"].mean() * k,
                 "units": "dollars" if v == "median_income" else "percentage points",
                 "leftover_log_traffic_gap": est["traffic_gap"], "cameras_used": est["cams_used"],
                 "bootstrap_reps": len(boot)})
out = pd.DataFrame(rows)
out.to_csv(os.path.join(TABLES, "6b_strata_gaps.csv"), index=False)

sd = s["traffic"].std()
print(f"Sample: {len(s):,} intersections, {int(s.camera.sum())} cameras")
print(f"Balance: leftover traffic gap inside strata = {out.leftover_log_traffic_gap.iloc[0]:+.3f} log points "
      f"= {out.leftover_log_traffic_gap.iloc[0] / sd:+.3f} SD (target |x| < 0.1)")
print()
print("Camera minus no-camera neighborhood (camera-site average)")
fmt = lambda r, c: f"{r[c]:+,.0f}" if r.units == "dollars" else f"{r[c]:+.1f}"
for _, r in out.iterrows():
    print(f"  {r.variable:<28} raw {fmt(r, 'raw_gap'):>8}   same traffic {fmt(r, 'gap_same_traffic'):>8}"
          f"   95% CI [{fmt(r, 'ci_low')}, {fmt(r, 'ci_high')}]   ({r.units})")
