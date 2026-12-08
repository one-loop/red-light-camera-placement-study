"""
08d_paper_tables.py  —  tables for the paper (Milestone 3 plan, step 6).

A  FULL MODELS. Every coefficient (log-odds, ward-clustered SE) of the main
   ward fixed-effects logit and of the Milestone 2 city-wide logit, one
   model per neighborhood measure: the measure, the four traffic-spline
   basis terms, both-major, and leg count. The 47 ward indicators are not
   listed. Average marginal effects are a separate row type ("AME").
B  HOLM. The paper's headline claim is about the five neighborhood measures
   in the main ward model, so the family is those five tests. Holm-
   Bonferroni adjusted p-values (Mohamed's 07m applies the same procedure to
   the Milestone 2 model).
C  VARIABLE DICTIONARY. Source, year, unit, coding, role and missing values
   in the 2,425-corner main sample.

WRITES tables/8d_full_models.csv, tables/8d_holm_ward.csv,
       tables/8d_variable_dictionary.csv
"""

import os

import numpy as np
import pandas as pd

from helpers import CONTROLS, FE, NEIGH, TABLES, UNIT, ame_of, fe_logit, load, sample
from common import WORK

ORDER = ["median_income", "pct_hispanic", "pct_poverty", "pct_black", "pct_no_car"]
TERM = {"bs(traffic, df=4)[0]": "Traffic spline basis 1", "bs(traffic, df=4)[1]": "Traffic spline basis 2",
        "bs(traffic, df=4)[2]": "Traffic spline basis 3", "bs(traffic, df=4)[3]": "Traffic spline basis 4",
        "both_arterial": "Both streets major (vs one)", "C(legs)[T.4]": "4 legs (vs 3)",
        "C(legs)[T.5+]": "5+ legs (vs 3)", "Intercept": "Intercept"}

t = load()
s = sample(t)

rows = []
for v in ORDER:
    # each model with its own clustering, as reported in the paper:
    # ward FE -> ward clusters; Milestone 2 -> community-area clusters
    for model, fe, cl in (("Main: ward FE", FE, FE),
                          ("Milestone 2: no ward FE", None, "community_area")):
        r, d = fe_logit(s, v, fe=fe, cluster=cl)
        ci = r.conf_int()
        for term in r.params.index:
            if term.startswith(f"C({FE})"):
                continue
            rows.append({"model": model, "measure": NEIGH[v][0], "row_type": "log-odds coefficient",
                         "term": NEIGH[v][0] if term == f"x_{v}" else TERM.get(term, term),
                         "unit": UNIT[v] if term == f"x_{v}" else "",
                         "estimate": r.params[term], "se": r.bse[term], "lo": ci.loc[term, 0],
                         "hi": ci.loc[term, 1], "p": r.pvalues[term], "n": int(r.nobs),
                         "cameras": int(d.camera.sum()),
                         "wards_fixed_effects": int(d[FE].nunique()) - 1 if fe else 0})
        m = ame_of(r, d, v, fe=fe)
        rows.append({"model": model, "measure": NEIGH[v][0], "row_type": "AME (pp of P(camera))",
                     "term": NEIGH[v][0], "unit": UNIT[v], "estimate": m["ame_pp"], "se": m["se_pp"],
                     "lo": m["lo"], "hi": m["hi"], "p": m["p"], "n": m["n"], "cameras": m["n_cam"],
                     "wards_fixed_effects": int(d[FE].nunique()) - 1 if fe else 0})
        # joint Wald test that the four traffic-spline terms are all zero
        spl = [x for x in r.params.index if x.startswith("bs(traffic")]
        R = np.zeros((len(spl), len(r.params)))
        for i, x in enumerate(spl):
            R[i, list(r.params.index).index(x)] = 1
        w = r.wald_test(R, scalar=True)
        rows.append({"model": model, "measure": NEIGH[v][0], "row_type": "joint Wald test",
                     "term": "Traffic spline, all four terms = 0", "unit": f"chi2({len(spl)})",
                     "estimate": float(w.statistic), "se": np.nan, "lo": np.nan, "hi": np.nan,
                     "p": float(w.pvalue), "n": int(r.nobs), "cameras": int(d.camera.sum()),
                     "wards_fixed_effects": int(d[FE].nunique()) - 1 if fe else 0})
F = pd.DataFrame(rows)
F.to_csv(os.path.join(TABLES, "8d_full_models.csv"), index=False)


# ---------------------------------------------------------------- B  Holm
ame = F[(F.row_type.str.startswith("AME")) & (F.model == "Main: ward FE")].copy()
order = ame["p"].sort_values().index
k = len(ame)
adj, run = {}, 0.0
for i, ix in enumerate(order):
    run = max(run, min(1.0, (k - i) * ame.loc[ix, "p"]))
    adj[ix] = run
ame["p_holm"] = pd.Series(adj)
ame["p_bonferroni"] = (ame["p"] * k).clip(upper=1)
ame["significant_holm_0.05"] = ame["p_holm"] < 0.05
H = ame[["measure", "unit", "estimate", "lo", "hi", "p", "p_holm", "p_bonferroni", "significant_holm_0.05"]]
H.to_csv(os.path.join(TABLES, "8d_holm_ward.csv"), index=False)


# ---------------------------------------------------------------- C  dictionary
rf = pd.read_csv(os.path.join(WORK, "road_features.csv"))
sm = s.merge(rf, on="intersection_id", how="left")
DICT = [
    ("camera", "Outcome", "Camera by 2011", "Team camera history from CDOT annual reports 2014-18 + Chicago Data Portal thvf-6diy (go-live dates)", "2003-2011", "0/1",
     "1 = had a red-light camera at any time 2003-2011, including the 52 later removed; 6 sites first equipped after 2011 or with unclear history are excluded (missing)"),
    ("log_t06", "Control", "2006 traffic", "Chicago Data Portal pfsx-4n4m, Average Daily Traffic Counts 2006 study", "2006", "ln(cars per day)",
     "Count on the busier street, nearest count on the same street within 800 m; enters as a 4-df B-spline"),
    ("both_arterial", "Control", "Both streets major", "OpenStreetMap (osmnx), cached 2026-11-03", "2026 map", "0/1",
     "1 = at least two street names of class trunk, primary, secondary or tertiary"),
    ("legs", "Control", "Intersection legs", "OpenStreetMap street_count after merging nodes within 15 m", "2026 map", "3 / 4 / 5+",
     "Categorical; 3 legs is the reference"),
    ("ward_2003", "Fixed effect / cluster", "2003 ward", "Chicago Data Portal xt4z-bnwh, Boundaries - Wards (2003-2015)", "in force May 2003 - May 2015", "50 wards",
     "Nearest ward polygon; wards without both a camera and a no-camera corner drop out of fixed-effects models (2 wards, 73 corners)"),
    ("community_area", "Cluster (city-wide) / check", "Community area", "Chicago Data Portal igwz-8jzy", "current", "77 areas",
     "Clustering unit for city-wide models and bootstrap"),
    ("x_median_income", "Neighborhood measure", "Median household income", "Census 2000 SF3, tracts", "1999 dollars", "per $10,000",
     "Household-weighted mean of tract medians within 402.3 m (1/4 mile), area-apportioned; tract medians <= 0 set missing"),
    ("x_pct_hispanic", "Neighborhood measure", "% Hispanic", "Census 2000 SF1, tracts", "2000", "per 10 percentage points",
     "Area-apportioned counts within 1/4 mile, then divided"),
    ("x_pct_poverty", "Neighborhood measure", "% in poverty", "Census 2000 SF3, tracts", "1999 income", "per 10 percentage points",
     "Area-apportioned counts within 1/4 mile, then divided"),
    ("x_pct_black", "Neighborhood measure", "% Black (non-Hispanic)", "Census 2000 SF1, tracts", "2000", "per 10 percentage points",
     "Area-apportioned counts within 1/4 mile, then divided"),
    ("x_pct_no_car", "Neighborhood measure", "% households without a car", "Census 2000 SF3, tracts", "2000", "per 10 percentage points",
     "Owner + renter households with no vehicle / all households, area-apportioned"),
    ("lanes_max", "Robustness control", "Lanes, widest major street", "OpenStreetMap lanes tag, cached 2026-11-03", "2026 map", "lanes (both directions)",
     "Largest cross-section among the major streets at the corner; divided roads sum both carriageways; missing if untagged. Bands 1-3 / 4-5 / 6+ (model) and <=5 / 6+ (matching)"),
    ("lanes_complete", "Sample flag", "Lane value on every major street", "as above", "2026 map", "0/1",
     "Defines the lane-complete subsample"),
    ("log_ramp_dist", "Mechanism check", "Distance to expressway ramp terminal", "OpenStreetMap motorway_link meeting a surface street, cached 2026-11-03", "2026 map", "ln metres",
     "Straight-line distance to the nearest terminal, floored at 25 m; effects per doubling"),
    ("t06_dist_m", "Sample flag", "Distance to 2006 count", "derived", "2006", "metres", "Used for the 200 m sensitivity check"),
    ("go_live_year", "Timing analysis", "Installation year", "Chicago Data Portal thvf-6diy (earliest go-live in the camera group); removed sites from the IG audit and Northwestern study (Supplementary S2)", "2004-2011", "year",
     "Waves 2004-06 and 2007-11; hazard model 2004-11. Known for dated camera sites only; missing = undated camera site"),
    ("removal_wave", "Removal analysis", "Removal outcome", "Team camera history from CDOT annual reports 2014-18", "2014-2017", "category",
     "January 2014 (16) and March 2015 (23) waves = removed for low crash counts; 2017 wave (8) and relocated before 2014 (5) are other removals; missing = never removed or no camera"),
    ("agree_2003_11", "Political analysis", "Aldermanic alignment with the mayor", "UIC City Council voting reports (Simpson et al.), team panel data/council_data", "2003-07 and 2007-11 terms", "% of divided votes (per 10 points)",
     "Ward-level mean of the two terms' share of divided roll calls on which the alderman sided with the mayor's floor leader; joined by 2003 ward"),
    ("strict_arterial", "Sample flag", "Strict-class street (trunk, primary or secondary)", "OpenStreetMap", "2026 map", "0/1", "Defines the strict-roads sensitivity check"),
]
miss_src = {"camera": "camera", "log_t06": "log_t06", "both_arterial": "both_arterial", "legs": "legs",
            "ward_2003": "ward_2003", "community_area": "community_area", "lanes_max": "lanes_max",
            "lanes_complete": "lanes_complete", "log_ramp_dist": "log_ramp_dist",
            "t06_dist_m": "t06_dist_m", "strict_arterial": "strict_arterial"}
panel = pd.read_csv(os.path.join(os.path.dirname(WORK), "data", "council_data",
                                  "alderman_agreement_panel_2003_2017.csv"))
al = (panel[panel.council_term.isin(["2003-2007", "2007-2011"])]
      .groupby("ward")["pct_agree_mayor"].mean())
sm["agree_2003_11"] = sm[FE].map(al)
cams = sm[sm.camera == 1]
D = []
for var, role, label, src, date, unit, coding in DICT:
    col = miss_src.get(var, var)
    n_miss = int(sm[col].isna().sum()) if col in sm else np.nan
    if var == "lanes_max":
        n_miss = int(sm["lanes_max"].isna().sum())
    if var == "go_live_year":            # applies to camera sites only
        n_miss = f"{int(cams['go_live_year'].isna().sum())} of {len(cams)} cameras"
    if var == "removal_wave":            # applies to camera sites only
        n_miss = f"none ({int(cams['removal_wave'].notna().sum())} of {len(cams)} cameras removed)"
    D.append({"variable": var, "label": label, "role": role, "source": src, "date": date,
              "unit": unit, "coding": coding, "missing_in_main_sample": n_miss,
              "main_sample_n": len(sm)})
pd.DataFrame(D).to_csv(os.path.join(TABLES, "8d_variable_dictionary.csv"), index=False)

pd.set_option("display.width", 220)
print("A. Main ward FE model, every term (log-odds, ward-clustered SE):")
print(F[(F.model == "Main: ward FE")][["measure", "row_type", "term", "estimate", "se", "p"]]
      .round(3).to_string(index=False))
print("\nB. Holm across the five measures (main ward model):")
print(H.round(4).to_string(index=False))
print("\nC. dictionary rows:", len(D))
print("\nWrote tables/8d_full_models.csv, tables/8d_holm_ward.csv, tables/8d_variable_dictionary.csv")
