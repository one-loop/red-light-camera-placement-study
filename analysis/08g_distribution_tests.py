"""
08g_distribution_tests.py  —  Milestone 2 feedback, point 1: test what the
distribution plots show, for all five neighborhood measures, before any model.

For each measure, camera corners against no-camera corners in the main sample:

  Raw comparison (what the distribution plots show)
    - means, and the standardized mean difference (SMD: difference over the
      pooled standard deviation; |SMD| > 0.1 is the usual flag for imbalance)
    - two-sided Kolmogorov-Smirnov and Mann-Whitney U tests, Holm-adjusted
      across the five measures. These treat corners as independent, which
      neighboring corners are not, so their p-values are optimistic.

  At equal traffic and road type
    - the same SMD inside the 20 Milestone 2 cells (traffic deciles x
      both-major), averaged with camera-count weights (helpers.strata_gap,
      divided by the raw pooled SD so both SMDs share one scale)
    - a 95% interval from 1,000 resamples of whole community areas (seed 1),
      which allows for corners in one area being alike.

Extends Mohamed's 07m (which tests % Hispanic and % without a car only).

WRITES  tables/8g_distribution_tests.csv
"""
import os

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from helpers import NEIGH, TABLES, cluster_bootstrap, load, sample, strata_gap

s = sample(load())
print(f"Sample: {len(s):,} corners, {int(s.camera.sum())} cameras")

rows = []
for v, (label, _) in NEIGH.items():
    x = f"x_{v}"
    cam = s.loc[s.camera == 1, x].dropna().to_numpy()
    nc = s.loc[s.camera == 0, x].dropna().to_numpy()
    sd = np.sqrt((cam.var(ddof=1) + nc.var(ddof=1)) / 2)
    ks = stats.ks_2samp(cam, nc)
    mw = stats.mannwhitneyu(cam, nc, alternative="two-sided")
    d = s.dropna(subset=[x])
    gap = strata_gap(d, v)["gap"]
    boot = cluster_bootstrap(d, lambda b: strata_gap(b, v)["gap"] / sd)
    rows.append({
        "variable": label, "n_cam": len(cam), "n_nc": len(nc),
        "cam_mean": cam.mean(), "nc_mean": nc.mean(), "pooled_sd": sd,
        "smd_raw": (cam.mean() - nc.mean()) / sd,
        "ks_D": ks.statistic, "ks_p": ks.pvalue,
        "mw_p": mw.pvalue,
        "smd_matched": gap / sd,
        "smd_matched_lo": np.percentile(boot, 2.5),
        "smd_matched_hi": np.percentile(boot, 97.5),
        "boot_draws": len(boot),
    })

out = pd.DataFrame(rows)
out["ks_p_holm"] = multipletests(out.ks_p, method="holm")[1]
out["mw_p_holm"] = multipletests(out.mw_p, method="holm")[1]
out.to_csv(os.path.join(TABLES, "8g_distribution_tests.csv"), index=False)

with pd.option_context("display.width", 200):
    print(out[["variable", "cam_mean", "nc_mean", "smd_raw", "ks_D", "ks_p_holm",
               "mw_p_holm", "smd_matched", "smd_matched_lo", "smd_matched_hi"]]
          .round(3).to_string(index=False))
