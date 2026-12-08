"""
07m_hispanic_check.py  —  Mohamed's Milestone 3 checks: is the Hispanic gap
real, or an artefact of multiple testing / confounds / one wave?

Four tests, in the paper's units (percentage points of camera probability,
per 10 points of X):

  A. Distribution tests (no model).
     Two-sided Kolmogorov-Smirnov and Mann-Whitney-U on x_pct_hispanic and
     x_pct_no_car at camera vs no-camera corners, inside the main sample
     AND inside narrow traffic strata (so traffic can't drive the gap).

  B. Joint model: Hispanic + no-car in one logit (both m2 and ward FE).
     Does the Hispanic effect survive once we control for the no-car share
     the city would see from a crash perspective?

  C. Multiple-testing correction. 5 neighborhood measures were tested in
     the m2 model. We apply Bonferroni and Holm-Bonferroni to the raw
     p-values and report which stay significant at alpha=0.05.

  D. Wave difference. The 2007-11 wave shows Hispanic +0.51 pp, the
     2004-06 wave shows +0.17 pp (not sig). Are those two coefficients
     statistically different? Z-test on the two estimates with their SEs,
     and an interaction test (x_pct_hispanic x post-2006) on the pooled
     sample for a proper within-study comparison.

WRITES
  tables/7m_distribution_tests.csv
  tables/7m_joint_model.csv
  tables/7m_multiple_testing.csv
  tables/7m_wave_difference.csv
"""

import os
import warnings

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf

from helpers import (CONTROLS, FE, NEIGH, TABLES, ame_of, common_support,
                     fe_logit, load, logit_ame, main_ame, sample, within_groups)

warnings.filterwarnings("ignore")

t = load()
s = sample(t)
n, n_cam = len(s), int(s.camera.sum())
print(f"Sample: {n:,} intersections, {n_cam} cameras ({n_cam/n:.1%})")


# ============================================================================
# A. Distribution tests on Hispanic and no-car share
# ============================================================================
print("\n=== A. Distribution tests (KS, Mann-Whitney) ===")
rows = []

def dist_tests(sub, var, scope):
    cam = sub.loc[sub.camera == 1, f"x_{var}"].dropna().to_numpy()
    nc  = sub.loc[sub.camera == 0, f"x_{var}"].dropna().to_numpy()
    if len(cam) < 10 or len(nc) < 10:
        return None
    ks = stats.ks_2samp(cam, nc, alternative="two-sided")
    mw = stats.mannwhitneyu(cam, nc, alternative="two-sided")
    return {"scope": scope, "variable": NEIGH[var][0],
            "n_cam": len(cam), "n_nc": len(nc),
            "cam_mean_pp": float(cam.mean()), "nc_mean_pp": float(nc.mean()),
            "ks_stat": float(ks.statistic), "ks_p": float(ks.pvalue),
            "mw_u": float(mw.statistic), "mw_p": float(mw.pvalue)}

for v in ("pct_hispanic", "pct_no_car"):
    r = dist_tests(s, v, "full sample")
    if r: rows.append(r)

# narrow traffic strata: deciles of traffic x both-major
s2 = s.copy()
s2["tbin"] = pd.qcut(s2["traffic"], 10, labels=False, duplicates="drop")
s2["stratum"] = s2["tbin"].astype(str) + "_" + s2["both_arterial"].astype(str)
cam_strata = s2.loc[s2.camera == 1, "stratum"].unique()
s3 = s2[s2.stratum.isin(cam_strata)]
for v in ("pct_hispanic", "pct_no_car"):
    r = dist_tests(s3, v, "strata that hold cameras (traffic-matched)")
    if r: rows.append(r)

# both-major corridors only (where ~97% of cameras sit)
sb = s[s.both_arterial == 1]
for v in ("pct_hispanic", "pct_no_car"):
    r = dist_tests(sb, v, "both-major corridors only")
    if r: rows.append(r)

dist = pd.DataFrame(rows)
dist.to_csv(os.path.join(TABLES, "7m_distribution_tests.csv"), index=False)
print(dist[["scope", "variable", "n_cam", "n_nc",
            "cam_mean_pp", "nc_mean_pp", "ks_p", "mw_p"]].round(4).to_string(index=False))


# ============================================================================
# B. Joint model: Hispanic + no-car in one logit
# ============================================================================
print("\n=== B. Joint model (Hispanic AND no-car together) ===")
rows = []

# B1. m2-style: controls only, no ward FE. Cluster by community area.
r1 = smf.logit(f"camera ~ x_pct_hispanic + x_pct_no_car + {CONTROLS}", s).fit(
    disp=0, cov_type="cluster",
    cov_kwds={"groups": pd.factorize(s.community_area)[0]})
me1 = r1.get_margeff(at="overall").summary_frame()
for v in ("pct_hispanic", "pct_no_car"):
    k = f"x_{v}"
    rows.append({"model": "m2 (controls, CA cluster)",
                 "variable": NEIGH[v][0],
                 "ame_pp": 100 * me1.loc[k, "dy/dx"],
                 "se_pp":  100 * me1.loc[k, "Std. Err."],
                 "lo":     100 * me1.loc[k, "Conf. Int. Low"],
                 "hi":     100 * me1.loc[k, "Cont. Int. Hi."],
                 "p":      float(me1.loc[k, "Pr(>|z|)"]),
                 "n": int(r1.nobs), "n_cam": int(s.camera.sum())})

# B2. ward FE joint model
r2, d2 = fe_logit(s, ["pct_hispanic", "pct_no_car"])
for v in ("pct_hispanic", "pct_no_car"):
    m = ame_of(r2, d2, v)
    rows.append({"model": "ward FE (ward cluster)",
                 "variable": NEIGH[v][0],
                 "ame_pp": m["ame_pp"], "se_pp": m["se_pp"],
                 "lo": m["lo"], "hi": m["hi"], "p": m["p"],
                 "n": m["n"], "n_cam": m["n_cam"]})

# B3. for context, print each one on its own (what the paper already has)
for v in ("pct_hispanic", "pct_no_car"):
    m = main_ame(s, v)
    rows.append({"model": "ward FE, one variable (reference)",
                 "variable": NEIGH[v][0],
                 "ame_pp": m["ame_pp"], "se_pp": m["se_pp"],
                 "lo": m["lo"], "hi": m["hi"], "p": m["p"],
                 "n": m["n"], "n_cam": m["n_cam"]})

joint = pd.DataFrame(rows)
joint.to_csv(os.path.join(TABLES, "7m_joint_model.csv"), index=False)
print(joint.round(3).to_string(index=False))


# ============================================================================
# C. Multiple-testing correction on the 5 m2 p-values
# ============================================================================
print("\n=== C. Multiple-testing correction (Bonferroni, Holm) over 5 measures ===")

m2_p = {}
for v in NEIGH:
    r = logit_ame(s, v, CONTROLS)
    m2_p[v] = r["p"]

pvals = np.array(list(m2_p.values()))
names = list(m2_p.keys())
k = len(pvals)

# Bonferroni
bonf = np.minimum(1.0, pvals * k)

# Holm-Bonferroni (step-down)
order = np.argsort(pvals)
holm_adj = np.empty(k, dtype=float)
running = 0.0
for rank, idx in enumerate(order):
    adj = pvals[idx] * (k - rank)
    running = max(running, min(1.0, adj))
    holm_adj[idx] = running

rows = []
for i, v in enumerate(names):
    rows.append({"variable": NEIGH[v][0], "p_raw": float(pvals[i]),
                 "p_bonferroni": float(bonf[i]), "sig_bonf_0.05": bool(bonf[i] < 0.05),
                 "p_holm": float(holm_adj[i]), "sig_holm_0.05": bool(holm_adj[i] < 0.05)})
mt = pd.DataFrame(rows).sort_values("p_raw")
mt.to_csv(os.path.join(TABLES, "7m_multiple_testing.csv"), index=False)
print(mt.round(4).to_string(index=False))


# ============================================================================
# D. Wave difference: is 2007-11 really different from 2004-06 for Hispanic?
# ============================================================================
print("\n=== D. Wave difference test ===")
never = t["camera"] == 0
dated = (t["camera"] == 1) & t["go_live_year"].notna()

rows = []
coef = {}
for wave, (a, b) in {"2004-06": (2004, 2006), "2007-11": (2007, 2011)}.items():
    tw = t[never | (dated & t.go_live_year.between(a, b))]
    sw, ctrl = common_support(sample(tw))
    for v in ("pct_hispanic", "pct_no_car"):
        r = smf.logit(f"camera ~ x_{v} + {ctrl}", sw).fit(
            disp=0, cov_type="cluster",
            cov_kwds={"groups": pd.factorize(sw.community_area)[0]})
        b_coef = float(r.params[f"x_{v}"])
        b_se   = float(r.bse[f"x_{v}"])
        me = r.get_margeff(at="overall").summary_frame().loc[f"x_{v}"]
        rows.append({"test": "per-wave logit (controls)", "wave": wave,
                     "variable": NEIGH[v][0],
                     "log_odds_coef": b_coef, "log_odds_se": b_se,
                     "ame_pp": 100 * me["dy/dx"], "ame_p": float(me["Pr(>|z|)"]),
                     "n": int(r.nobs), "n_cam": int(sw.camera.sum())})
        coef[(wave, v)] = (b_coef, b_se)

# Z-test on the two log-odds coefficients (independent samples share only no-camera controls,
# so this is approximate; the interaction test below is the proper one).
for v in ("pct_hispanic", "pct_no_car"):
    b1, se1 = coef[("2004-06", v)]
    b2, se2 = coef[("2007-11", v)]
    z = (b2 - b1) / np.sqrt(se1**2 + se2**2)
    p = 2 * (1 - stats.norm.cdf(abs(z)))
    rows.append({"test": "Z on wave coefficients", "wave": "2007-11 minus 2004-06",
                 "variable": NEIGH[v][0], "log_odds_coef": b2 - b1,
                 "log_odds_se": float(np.sqrt(se1**2 + se2**2)),
                 "ame_pp": np.nan, "ame_p": float(p),
                 "n": np.nan, "n_cam": np.nan})

# Stacked interaction model. Each wave sample (that wave's cameras vs all
# never-camera corners) is stacked with a wave indicator; every term,
# controls included, gets its own slope per wave. The x:late coefficient is
# the difference in the log-odds slope between waves. Never-camera corners
# appear in both stacks, so errors are clustered by community area, which
# nests each corner and absorbs that duplication. (A model with one pooled
# "post" dummy is not identified: post = 1 would imply camera = 1.)
stacks = []
for late, (a, b) in enumerate([(2004, 2006), (2007, 2011)]):
    tw = t[never | (dated & t.go_live_year.between(a, b))]
    sw = sample(tw)
    sw["late"] = late
    stacks.append(sw)
st = pd.concat(stacks, ignore_index=True)
st, ctrl = common_support(st)
ctrl_x = " + ".join(f"({c}) * late" if not c.startswith("C(") else f"{c} * late"
                    for c in ctrl.split(" + "))
for v in ("pct_hispanic", "pct_no_car"):
    f = f"camera ~ x_{v} * late + {ctrl_x}"
    r = smf.logit(f, st).fit(disp=0, method="newton", maxiter=200, cov_type="cluster",
                             cov_kwds={"groups": pd.factorize(st.community_area)[0]})
    inter = f"x_{v}:late"
    rows.append({"test": "stacked interaction (x * late wave)", "wave": "2007-11 minus 2004-06",
                 "variable": NEIGH[v][0],
                 "log_odds_coef": float(r.params[inter]),
                 "log_odds_se":   float(r.bse[inter]),
                 "ame_pp": np.nan,
                 "ame_p": float(r.pvalues[inter]),
                 "n": int(r.nobs), "n_cam": int(st.camera.sum())})

# Direct comparison among camera corners only: were late-wave cameras in
# more Hispanic areas than early-wave cameras, at equal traffic and road type?
cams = sample(t[dated & t.go_live_year.between(2004, 2011)])
cams["late"] = cams.go_live_year.between(2007, 2011).astype(int)
cams, cctrl = common_support(cams, outcome="late")
for v in ("pct_hispanic", "pct_no_car"):
    r = smf.logit(f"late ~ x_{v} + {cctrl}", cams).fit(
        disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(cams.community_area)[0]})
    rows.append({"test": "cameras only: late vs early wave", "wave": "P(late | camera)",
                 "variable": NEIGH[v][0],
                 "log_odds_coef": float(r.params[f"x_{v}"]),
                 "log_odds_se":   float(r.bse[f"x_{v}"]),
                 "ame_pp": np.nan,
                 "ame_p": float(r.pvalues[f"x_{v}"]),
                 "n": int(r.nobs), "n_cam": int(len(cams))})

wd = pd.DataFrame(rows)
wd.to_csv(os.path.join(TABLES, "7m_wave_difference.csv"), index=False)
print(wd.round(4).to_string(index=False))

print("\nAll tables written to /tables/7m_*.csv")
