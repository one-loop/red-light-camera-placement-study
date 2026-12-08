"""
08a_ward_sensitivity.py  —  the five sensitivity checks quoted in the ward
Results draft, rerun with the main (ward fixed-effects) model and saved
(Milestone 3 plan, step 5).

Each row changes one choice of the main model and keeps everything else:
ward fixed effects, 4-df traffic spline, both-major indicator, leg count
(3 / 4 / 5+), errors clustered by 2003 ward, wards without both a camera and
a no-camera corner dropped. A control that no longer varies in the subset is
left out (both-major in the two-major-roads subset); nothing else changes.

  ACS 2005-09        neighborhood measures from ACS 2005-09, not Census 2000
  Half-mile          804.7 m circles instead of 402.3 m
  Strict roads       universe limited to trunk/primary/secondary streets
  Two major roads    corners where two major streets meet. OSM signals are
                     2026 data; a 2003-11 signal at such a corner is almost
                     certain, so this subset is least exposed to signals that
                     did not yet exist when cameras were placed.
  Count within 200 m 2006 traffic count no more than 200 m from the corner

WRITES tables/8a_ward_sensitivity.csv
"""

import os

import pandas as pd

from helpers import CONTROLS, NEIGH, TABLES, UNIT, load, main_ame, sample, within_groups

t = load()
VARIANTS = [
    ("Main: Census 2000, 1/4 mile, all major corners", {}),
    ("ACS 2005-09 instead of Census 2000", {"vintage": "a09"}),
    ("Half-mile circles", {"radius": "h"}),
    ("Strict roads (trunk/primary/secondary)", {"strict": True}),
    ("Two major roads only", {"both_only": True}),
    ("2006 count within 200 m", {"max_dist": 200}),
]
ORDER = ["median_income", "pct_hispanic", "pct_poverty", "pct_black", "pct_no_car"]

rows = []
for label, kw in VARIANTS:
    s = sample(t, **kw)
    d = within_groups(s)
    ctrl = CONTROLS if d["both_arterial"].nunique() > 1 else "bs(traffic, df=4) + C(legs)"
    for v in ORDER:
        m = main_ame(s, v, controls=ctrl)
        rows.append({"variant": label, "variable": NEIGH[v][0], "unit": UNIT[v],
                     "ame_pp": m["ame_pp"], "lo": m["lo"], "hi": m["hi"], "p": m["p"],
                     "odds_ratio": m["odds_ratio"], "intersections": m["n"],
                     "cameras": m["n_cam"], "wards": m["n_groups"],
                     "sample_before_ward_filter": len(s), "cameras_before_ward_filter": int(s.camera.sum()),
                     "controls": ctrl, "settings": ", ".join(f"{k}={v}" for k, v in kw.items()) or "main"})
R = pd.DataFrame(rows)
R.to_csv(os.path.join(TABLES, "8a_ward_sensitivity.csv"), index=False)

print("WARD MODEL, ONE CHANGE AT A TIME (AME, pp per unit; 95% CI; ward clusters)")
for label, g in R.groupby("variant", sort=False):
    x = g.iloc[0]
    print(f"\n  {label}: {x.intersections:,} corners, {x.cameras} cameras, {x.wards} wards "
          f"(before ward filter {x.sample_before_ward_filter:,} / {x.cameras_before_ward_filter})")
    for _, r in g.iterrows():
        print(f"    {r.variable:<28} {r.ame_pp:+.2f} [{r.lo:+.2f}, {r.hi:+.2f}] p={r.p:.3f}")

# the draft's quoted values, for the record
DRAFT = {"ACS 2005-09 instead of Census 2000": -0.74, "Half-mile circles": -1.42,
         "Strict roads (trunk/primary/secondary)": -1.63, "Two major roads only": -2.00,
         "2006 count within 200 m": -0.18}
inc = R[R.variable == NEIGH["median_income"][0]].set_index("variant")["ame_pp"]
print("\n  income, draft vs rerun: " + "; ".join(
    f"{k.split(' (')[0]} {v:+.2f} vs {inc[k]:+.2f}" for k, v in DRAFT.items()))
print("\nWrote tables/8a_ward_sensitivity.csv")
