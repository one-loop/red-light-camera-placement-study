"""
08f_traffic_contrasts.py  —  the traffic and road-type effects as finite
contrasts (reviewer finding 1).

06c_logit.py reports both as marginal slopes of the same model,
camera ~ ln traffic + both_arterial + C(legs) (community-area clusters):
  - "doubling traffic"  = slope on ln traffic x ln 2 (a linear approximation)
  - "both streets major" = slope on a 0/1 indicator, read as if continuous.
Here the same fitted model gives the average predicted change from actually
doubling every corner's traffic, and from switching every corner's indicator
from 0 to 1 (other variables at observed values). 95% intervals by the delta
method with the model's clustered covariance. 06c is unchanged; its slopes
are kept in this table for comparison.

WRITES tables/8f_traffic_contrasts.csv
"""

import os

import numpy as np
import pandas as pd
import patsy
import statsmodels.formula.api as smf
from scipy import stats

from helpers import TABLES, load, sample

t = load()
s = sample(t)
FORM = "camera ~ traffic + both_arterial + C(legs)"
r = smf.logit(FORM, s).fit(disp=0, cov_type="cluster",
                           cov_kwds={"groups": pd.factorize(s.community_area)[0]})
b, V = r.params.to_numpy(), r.cov_params().to_numpy()
rhs = FORM.split("~")[1]
di = patsy.dmatrix(rhs, s).design_info      # same terms and column order as the fit


def X(d):
    return np.asarray(patsy.build_design_matrices([di], d)[0])


def contrast(d0, d1):
    X0, X1 = X(d0), X(d1)
    p0, p1 = 1 / (1 + np.exp(-X0 @ b)), 1 / (1 + np.exp(-X1 @ b))
    est = (p1 - p0).mean()
    grad = (X1 * (p1 * (1 - p1))[:, None]).mean(0) - (X0 * (p0 * (1 - p0))[:, None]).mean(0)
    se = float(np.sqrt(grad @ V @ grad))
    z = stats.norm.ppf(0.975)
    return 100 * est, 100 * (est - z * se), 100 * (est + z * se), 2 * stats.norm.sf(abs(est / se))


rows = []
up = s.copy()
up["traffic"] = s["traffic"] + np.log(2)
e, lo, hi, p = contrast(s, up)
rows.append({"effect": "Doubling 2006 traffic", "type": "finite contrast (average predicted change)",
             "estimate_pp": e, "lo": lo, "hi": hi, "p": p})
a0, a1 = s.copy(), s.copy()
a0["both_arterial"], a1["both_arterial"] = 0, 1
e, lo, hi, p = contrast(a0, a1)
rows.append({"effect": "Both streets major (vs one)", "type": "finite contrast (average predicted change)",
             "estimate_pp": e, "lo": lo, "hi": hi, "p": p})
me = r.get_margeff(at="overall").summary_frame()
for name, term, k in (("Doubling 2006 traffic", "traffic", np.log(2)),
                      ("Both streets major (vs one)", "both_arterial", 1.0)):
    m = me.loc[term]
    rows.append({"effect": name, "type": "marginal slope (as in 06c)",
                 "estimate_pp": 100 * m["dy/dx"] * k, "lo": 100 * m["Conf. Int. Low"] * k,
                 "hi": 100 * m["Cont. Int. Hi."] * k, "p": m["Pr(>|z|)"]})
R = pd.DataFrame(rows)
R["n"], R["cameras"], R["pseudo_r2"] = int(r.nobs), int(s.camera.sum()), r.prsquared
R.to_csv(os.path.join(TABLES, "8f_traffic_contrasts.csv"), index=False)
print(R.round(3).to_string(index=False))
