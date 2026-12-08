"""
08b_lanes.py  —  keep the Milestone 2 comparison, show its balance, and check
whether road width (lanes) changes the ward result (Milestone 3 plan, step 3).

A  BALANCE of the Milestone 2 strata (10 traffic bands x both-major), before
   and after, with camera-count weights (as in 06b). Standardised mean
   differences use the pooled SD of the unweighted groups.
B  MAIN LANE CHECK, ward fixed-effects model (helpers.main_ame):
     B1 the main sample (2,352 corners in 48 wards)
     B2 only corners where every major street has a lane value
     B3 the same corners with lane band (1-3 / 4-5 / 6+) added as a control
   B1 -> B2 is sample loss; B2 -> B3 is adjustment for lanes.
   The Milestone 2 strata gap is also shown on the full and lane-complete
   samples, with 1,000 community-area bootstrap draws (seed 1).
C  SECONDARY: exact match on 2003 ward x both-major x traffic tertile x lane
   band (<=5 / 6+). Rules frozen before any neighborhood gap was computed:
     - lane-complete corners only; traffic tertiles from the main sample
     - a camera is matched if its cell holds at least one no-camera corner
     - minimum acceptable matched share: 60% of all 184 cameras (110).
       Below that the match is reported as balance and losses only.
   Gap = camera minus no-camera mean within cell, camera-count weights;
   95% interval from 1,000 community-area bootstrap draws (seed 1).
D  COVERAGE CHECK: does having a lane value depend on the neighborhood?
   Ward model with lane completeness as the outcome, no-camera corners only.

READS  data_work/analysis_table.csv, data_work/road_features.csv
WRITES tables/8b_balance.csv, tables/8b_lane_check.csv, tables/8b_lane_match.csv
"""

import os

import numpy as np
import pandas as pd

from helpers import (CONTROLS, FE, NEIGH, TABLES, UNIT, cluster_bootstrap, load, main_ame,
                     sample, strata_gap, within_groups)
from common import WORK

ORDER = ["median_income", "pct_hispanic", "pct_poverty", "pct_black", "pct_no_car"]
MIN_SHARE = 0.60
REPS = 1000

t = load().merge(pd.read_csv(os.path.join(WORK, "road_features.csv")), on="intersection_id")
s = sample(t)
N_CAM = int(s.camera.sum())
s["leg3"], s["leg4"], s["leg5"] = [(s.legs == k).astype(int) for k in ("3", "4", "5+")]
s["lane_value"] = s.lanes_complete
s["lanes6"] = (s.lanes_max >= 6).astype(float).where(s.lanes_max.notna())
lc = s[s.lanes_complete == 1].copy()
print(f"Main sample {len(s):,} corners, {N_CAM} cameras; lane-complete {len(lc):,} corners, "
      f"{int(lc.camera.sum())} cameras ({lc.camera.sum() / N_CAM:.0%} of cameras, "
      f"{(lc.camera == 0).sum() / (s.camera == 0).sum():.0%} of no-camera corners)")


# ================================================================ A  balance
COVS = [("log_t06", "ln 2006 traffic (cars/day)"), ("both_arterial", "Both streets major"),
        ("leg3", "3 legs"), ("leg4", "4 legs"), ("leg5", "5+ legs"),
        ("lane_value", "Every major street has a lane value"),
        ("lanes_max", "Lanes, widest major street"), ("lanes6", "6+ lanes"),
        ("log_ramp_dist", "ln distance to ramp terminal (m)")]


def strata(d, n_bins=10):
    d = d.copy()
    d["bin"] = pd.qcut(d["traffic"], n_bins, labels=False, duplicates="drop")
    d["cell"] = d["bin"].astype(str) + "_" + d["both_arterial"].astype(str)
    return d


def balance(d, cell="cell", label=""):
    rows = []
    cam, nc = d[d.camera == 1], d[d.camera == 0]
    w = cam.groupby(cell).size()
    ok = w.index.intersection(nc[cell].unique())
    for c, name in COVS:
        x1, x0 = cam[c].dropna(), nc[c].dropna()
        sd = np.sqrt((x1.var() + x0.var()) / 2)
        m1 = cam.groupby(cell)[c].mean().reindex(ok)
        m0 = nc.groupby(cell)[c].mean().reindex(ok)
        k = m1.notna() & m0.notna()
        ww = w.reindex(ok)[k]
        a1, a0 = (m1[k] * ww).sum() / ww.sum(), (m0[k] * ww).sum() / ww.sum()
        rows.append({"comparison": label, "covariate": name,
                     "camera_mean": x1.mean(), "no_camera_mean": x0.mean(),
                     "smd_before": (x1.mean() - x0.mean()) / sd,
                     "camera_mean_after": a1, "no_camera_mean_after": a0,
                     "smd_after": (a1 - a0) / sd,
                     "cameras_matched": int(w.reindex(ok).sum()), "cameras_total": len(cam),
                     "no_camera_used": int(nc[nc[cell].isin(ok)].shape[0]),
                     "no_camera_total": len(nc), "cells_used": len(ok)})
    return rows


ss = strata(s)
B = balance(ss, label="Milestone 2 strata: 10 traffic bands x both-major (main sample)")


# ================================================================ B  lane check
def ward_rows(d, label, extra=None):
    out = []
    for v in ORDER:
        m = main_ame(d, v, extra=extra) if extra else main_ame(d, v)
        out.append({"model": label, "variable": NEIGH[v][0], "unit": UNIT[v],
                    "ame_pp": m["ame_pp"], "lo": m["lo"], "hi": m["hi"], "p": m["p"],
                    "intersections": m["n"], "cameras": m["n_cam"], "wards": m["n_groups"]})
    return out


def boot_ci(d, fn):
    b = cluster_bootstrap(d, fn, reps=REPS)
    return np.percentile(b, [2.5, 97.5]), len(b)


rowsB = []
rowsB += ward_rows(s, "B1 ward FE, main sample")
rowsB += ward_rows(lc, "B2 ward FE, lane-complete corners")
rowsB += ward_rows(lc, "B3 ward FE, lane-complete corners + lane band", extra="C(lane_band3)")
for d, lab in ((s, "M2 strata gap, main sample"), (lc, "M2 strata gap, lane-complete corners")):
    for v in ORDER:
        g = strata_gap(d, v)
        (lo, hi), nb = boot_ci(d, lambda b, v=v: strata_gap(b, v)["gap"])
        dd = within_groups(d)
        rowsB.append({"model": lab, "variable": NEIGH[v][0],
                      "unit": "difference in report units (10 pp; $10k)",
                      "ame_pp": g["gap"], "lo": lo, "hi": hi, "p": np.nan,
                      "intersections": len(d), "cameras": g["cams_used"], "wards": np.nan,
                      "traffic_gap_after": g["traffic_gap"], "bootstrap_draws": nb})
# D  is lane coverage itself related to the neighborhood? Same ward model, with
#    "every major street has a lane value" as the outcome (no-camera corners,
#    so the camera decision cannot drive it). A gap here means the lane-
#    complete subsample is selected on that measure.
for v in ORDER:
    m = main_ame(s[s.camera == 0], v, outcome="lanes_complete")
    rowsB.append({"model": "D coverage: P(lane-complete), no-camera corners, ward FE",
                  "variable": NEIGH[v][0], "unit": UNIT[v], "ame_pp": m["ame_pp"], "lo": m["lo"],
                  "hi": m["hi"], "p": m["p"], "intersections": m["n"], "cameras": 0,
                  "wards": m["n_groups"]})
LB = pd.DataFrame(rowsB)
LB.to_csv(os.path.join(TABLES, "8b_lane_check.csv"), index=False)


# ================================================================ C  ward x lanes match
cut = s["traffic"].quantile([1 / 3, 2 / 3]).to_numpy()


def match_cells(d):
    d = d.copy()
    d["tert"] = np.digitize(d["traffic"], cut)
    d["mcell"] = (d[FE].astype(int).astype(str) + "_" + d["both_arterial"].astype(str) + "_" +
                  d["tert"].astype(str) + "_" + d["lane_band2"].astype(str))
    return d


mc = match_cells(lc)
cam_cells = mc.loc[mc.camera == 1, "mcell"]
ok_cells = set(cam_cells) & set(mc.loc[mc.camera == 0, "mcell"])
n_matched = int(cam_cells.isin(ok_cells).sum())
share = n_matched / N_CAM
print(f"\nC. Exact match ward x both-major x traffic tertile x lane band (<=5 / 6+)")
print(f"   traffic tertile cuts (cars/day): {np.exp(cut).round(0)}")
print(f"   cameras: {N_CAM} total -> {int(lc.camera.sum())} lane-complete -> {n_matched} in a cell "
      f"with a no-camera corner = {share:.0%} of 184 (minimum set at {MIN_SHARE:.0%})")
B += balance(mc, cell="mcell", label="Exact match: ward x both-major x traffic tertile x lane band")
BAL = pd.DataFrame(B)
BAL.to_csv(os.path.join(TABLES, "8b_balance.csv"), index=False)


def cell_gap(d, v):
    d = match_cells(d) if "mcell" not in d else d
    g = d.groupby(["mcell", "camera"])[f"x_{v}"].mean().unstack("camera").dropna()
    w = d[d.camera == 1].groupby("mcell").size().reindex(g.index)
    return float(((g[1.0] - g[0.0]) * w).sum() / w.sum())


rowsC = []
for v in ORDER:
    est = cell_gap(mc, v)
    b = cluster_bootstrap(lc, lambda x, v=v: cell_gap(x, v), reps=REPS)
    rowsC.append({"variable": NEIGH[v][0], "unit": "difference in report units (10 pp; $10k)",
                  "gap": est, "lo": np.percentile(b, 2.5), "hi": np.percentile(b, 97.5),
                  "bootstrap_draws": len(b), "cameras_matched": n_matched, "cameras_total": N_CAM,
                  "matched_share": share, "lane_complete_cameras": int(lc.camera.sum()),
                  "meets_minimum": share >= MIN_SHARE, "cells": len(ok_cells),
                  "no_camera_used": int(mc[(mc.camera == 0) & mc.mcell.isin(ok_cells)].shape[0])})
LC = pd.DataFrame(rowsC)
LC.to_csv(os.path.join(TABLES, "8b_lane_match.csv"), index=False)


# ================================================================ report
pd.set_option("display.width", 220)
print("\nA/C. BALANCE (standardised mean difference, camera minus no-camera)")
print(BAL[["comparison", "covariate", "smd_before", "smd_after", "cameras_matched",
           "no_camera_used", "cells_used"]].round(3).to_string(index=False))
print("\nB. LANE CHECK")
for m, g in LB.groupby("model", sort=False):
    x = g.iloc[0]
    print(f"  {m}: {x.intersections:,} corners, {x.cameras} cameras" +
          (f", {int(x.wards)} wards" if pd.notna(x.wards) else ""))
    for _, r in g.iterrows():
        p = f" p={r.p:.3f}" if pd.notna(r.p) else ""
        print(f"    {r.variable:<28} {r.ame_pp:+.2f} [{r.lo:+.2f}, {r.hi:+.2f}]{p}")
print("\nC. WARD x LANE MATCH (gap in report units, bootstrap 95% CI)")
for _, r in LC.iterrows():
    print(f"    {r.variable:<28} {r.gap:+.2f} [{r.lo:+.2f}, {r.hi:+.2f}]")
print(f"  matched {n_matched}/{N_CAM} cameras ({share:.0%}); minimum {MIN_SHARE:.0%} "
      f"-> {'met' if share >= MIN_SHARE else 'NOT met: interpret as balance and losses only'}")
print("\nWrote tables/8b_balance.csv, tables/8b_lane_check.csv, tables/8b_lane_match.csv")
