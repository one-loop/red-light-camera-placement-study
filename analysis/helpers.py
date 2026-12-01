"""
helpers.py  —  shared pieces of the analysis: the sample, the neighborhood
variables, the regression, and the traffic-strata comparison.
"""

import os
import sys
import warnings

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline"))
from common import FIGURES, TABLES, WORK  # noqa: E402

warnings.filterwarnings("ignore")

# Neighborhood variables, in the units we report: per 10 percentage points,
# and per $10,000 of median income (1999 dollars for Census 2000).
NEIGH = {
    "pct_poverty": ("% in poverty", 10),
    "median_income": ("Median household income", 1e-4),
    "pct_black": ("% Black (non-Hispanic)", 10),
    "pct_hispanic": ("% Hispanic", 10),
    "pct_no_car": ("% households without a car", 10),
}
UNIT = {"pct_poverty": "per 10 pp", "median_income": "per $10k", "pct_black": "per 10 pp",
        "pct_hispanic": "per 10 pp", "pct_no_car": "per 10 pp"}


def load():
    t = pd.read_csv(os.path.join(WORK, "analysis_table.csv"))
    t["legs"] = pd.cut(t["n_legs"], [0, 3, 4, 99], labels=["3", "4", "5+"]).astype(str)
    return t


def sample(t, traffic="log_t06", vintage="c00", radius="q", max_dist=None,
           strict=False, both_only=False):
    """Main sample: camera coded 0/1, traffic and neighborhood present.
    Adds columns x_<var> holding the neighborhood variable in report units."""
    s = t[t["camera"].notna() & t[traffic].notna()].copy()
    if max_dist is not None:
        s = s[s["t06_dist_m"] <= max_dist]
    if strict:
        s = s[s["strict_arterial"] == 1]
    if both_only:
        s = s[s["both_arterial"] == 1]
    s["traffic"] = s[traffic]
    for v, (_, scale) in NEIGH.items():
        s[f"x_{v}"] = s[f"{v}_{vintage}_{radius}"] * scale     # share*10 = units of 10 pp
    return s.dropna(subset=[f"x_{v}" for v in NEIGH])


CONTROLS = "bs(traffic, df=4) + both_arterial + C(legs)"


def logit_ame(s, var, controls=None, cluster="community_area", outcome="camera"):
    """Average marginal effect of x_<var> on P(camera), in percentage points,
    with standard errors clustered by `cluster`."""
    f = f"{outcome} ~ x_{var}" + (f" + {controls}" if controls else "")
    r = smf.logit(f, s).fit(disp=0, cov_type="cluster",
                            cov_kwds={"groups": pd.factorize(s[cluster])[0]})
    me = r.get_margeff(at="overall").summary_frame().loc[f"x_{var}"]
    return {"ame_pp": 100 * me["dy/dx"], "se_pp": 100 * me["Std. Err."],
            "lo": 100 * me["Conf. Int. Low"], "hi": 100 * me["Cont. Int. Hi."],
            "p": me["Pr(>|z|)"], "n": int(r.nobs), "n_cam": int(s[outcome].sum()),
            "odds_ratio": float(np.exp(r.params[f"x_{var}"]))}


# ---------------------------------------------------------------- main model
# From Milestone 3 on, the main model compares each corner only with other
# corners in the same 2003 ward (ward fixed effects) and clusters errors by
# ward, the political unit that had a say over camera sites. A ward with no
# camera says nothing about which of its corners got one, so it drops out
# (2 wards, 73 corners in the main sample).
#
#   r, d = fe_logit(s, ["pct_hispanic", "pct_no_car"])   # any x_ columns
#   ame_of(r, d, "pct_hispanic")                         # AME in pp
#   main_ame(s, "pct_hispanic")                          # one-variable shortcut
FE = "ward_2003"


def within_groups(s, fe=FE, outcome="camera"):
    """Keep the groups (wards) that hold both a camera and a no-camera corner."""
    g = s.groupby(fe)[outcome]
    return s[(g.transform("max") == 1) & (g.transform("min") == 0)]


def fe_logit(s, xvars, controls=CONTROLS, fe=FE, cluster=FE, outcome="camera", extra=None):
    """Logit of `outcome` on the x_ columns named in `xvars`, the controls,
    any `extra` formula terms and `fe` fixed effects (fe=None for none),
    with errors clustered by `cluster`. Returns (fitted result, data used)."""
    xvars = [xvars] if isinstance(xvars, str) else list(xvars)
    d = within_groups(s, fe, outcome) if fe else s
    terms = [f"x_{v}" for v in xvars] + [t for t in (controls, extra) if t]
    if fe:
        terms.append(f"C({fe})")
    r = smf.logit(f"{outcome} ~ " + " + ".join(terms), d).fit(
        disp=0, method="newton", maxiter=200, cov_type="cluster",
        cov_kwds={"groups": pd.factorize(d[cluster])[0]})
    return r, d


def ame_of(r, d, var, outcome="camera", fe=FE):
    """Average marginal effect of x_<var> from a fe_logit fit, in pp per unit.
    Not valid for a variable that also enters an interaction term."""
    me = r.get_margeff(at="overall").summary_frame().loc[f"x_{var}"]
    return {"ame_pp": 100 * me["dy/dx"], "se_pp": 100 * me["Std. Err."],
            "lo": 100 * me["Conf. Int. Low"], "hi": 100 * me["Cont. Int. Hi."],
            "p": me["Pr(>|z|)"], "n": int(r.nobs), "n_cam": int(d[outcome].sum()),
            "n_groups": int(d[fe].nunique()) if fe else np.nan,
            "odds_ratio": float(np.exp(r.params[f"x_{var}"]))}


def main_ame(s, var, **kw):
    """The paper's main estimate for one neighborhood variable: ward fixed
    effects, traffic spline, road type, errors clustered by ward."""
    r, d = fe_logit(s, var, **kw)
    return ame_of(r, d, var, outcome=kw.get("outcome", "camera"), fe=kw.get("fe", FE))


def strata_gap(s, var, n_bins=10):
    """Camera minus no-camera mean of x_<var> within traffic strata
    (deciles of traffic x both_arterial), averaged with camera-count weights.
    Also returns the leftover traffic gap (balance)."""
    s = s.copy()
    s["bin"] = pd.qcut(s["traffic"], n_bins, labels=False, duplicates="drop")
    s["stratum"] = s["bin"].astype(str) + "_" + s["both_arterial"].astype(str)
    g = s.groupby(["stratum", "camera"])[[f"x_{var}", "traffic"]].mean().unstack("camera")
    n_cam = s[s.camera == 1].groupby("stratum").size()
    g = g.dropna()
    w = n_cam.reindex(g.index).fillna(0)
    diff = (g[(f"x_{var}", 1.0)] - g[(f"x_{var}", 0.0)])
    tdiff = (g[("traffic", 1.0)] - g[("traffic", 0.0)])
    return {"gap": float((diff * w).sum() / w.sum()),
            "traffic_gap": float((tdiff * w).sum() / w.sum()),
            "cams_used": int(w.sum())}


def cluster_bootstrap(s, fn, reps=1000, cluster="community_area", seed=1):
    """Resample whole community areas with replacement; return the values of fn."""
    rng = np.random.default_rng(seed)
    groups = {k: v for k, v in s.groupby(cluster)}
    keys = list(groups)
    out = []
    for _ in range(reps):
        pick = rng.choice(keys, size=len(keys), replace=True)
        b = pd.concat([groups[k] for k in pick], ignore_index=True)
        if b["camera"].sum() < 20:
            continue
        out.append(fn(b))
    return np.array(out)


def common_support(s, outcome="camera"):
    """Keep only road types (both-major x legs) that have at least one camera,
    and the control terms that still vary. Small subsamples (the 2004-06 wave)
    otherwise have road types with zero cameras, which a logit cannot fit."""
    cell = s["both_arterial"].astype(str) + "_" + s["legs"]
    has = s.groupby(cell)[outcome].transform("max") > 0
    s = s[has]
    # with few cameras, the 4-df spline has empty stretches (no early camera
    # sits in the quietest 40%), so a 3-df spline is used below 50 cameras
    terms = ["bs(traffic, df=4)" if s[outcome].sum() >= 50 else "bs(traffic, df=3)"]
    if s["both_arterial"].nunique() > 1:
        terms.append("both_arterial")
    if s["legs"].nunique() > 1:
        terms.append("C(legs)")
    return s, " + ".join(terms)
