"""
08c_ramps.py  —  one expressway-access hypothesis (Milestone 3 plan, step 4).

HYPOTHESIS. If cameras favoured routes feeding the expressways, and wards
with a higher Hispanic share had better ramp access, then adjusting for ramp
access should shrink the between-ward Hispanic association.

ACCESS MEASURE (fixed before fitting; built in pipeline/06_road_features.py)
  x_ramp = ln(straight-line distance in metres from the corner to the nearest
  point where an expressway ramp (OSM motorway_link) meets a surface street),
  floored at 25 m. Lower = closer. Effects are reported per doubling of the
  distance (AME x ln 2). Sensitivity: a terminal within 400 m (0/1).
  This is mapped road access in 2026, not where drivers came from or went.

A  PREMISE 1: does access predict a camera at equal traffic and road type?
   Ward-clustered logit with and without ward fixed effects.
B  PREMISE 2: do higher-Hispanic wards have better access? Corner-weighted
   correlation across wards of mean Hispanic share and mean x_ramp, and the
   within-ward association at corner level.
C  TEST. Saad's between/within decomposition (07a: each measure split into
   its ward average and the corner's distance from it, controls, ward
   clusters), fitted on the same 2,425 corners with and without access split
   the same way (ward-average access + within-ward access). Change in each
   between-ward AME, with a 95% interval from 1,000 ward-cluster bootstrap
   draws (seed 1). All five measures; Hispanic share is the tested one.
D  The main ward fixed-effects model with access added (all five measures).

READS  data_work/analysis_table.csv, data_work/road_features.csv,
       data_work/ramp_terminals.gpkg, data_raw/chicago_drive.graphml (figure)
WRITES tables/8c_ramp_premises.csv, tables/8c_ramp_test.csv,
       tables/8c_ramp_ward_fe.csv, figures/8c_ramp_terminals.png
"""

import os

import geopandas as gpd
import matplotlib
import numpy as np
import osmnx as ox
import pandas as pd
import patsy
import statsmodels.api as sm

from helpers import (CONTROLS, FE, FIGURES, NEIGH, TABLES, UNIT, ame_of, fe_logit, load,
                     main_ame, sample)
from common import CRS, RAW, WORK

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ORDER = ["median_income", "pct_hispanic", "pct_poverty", "pct_black", "pct_no_car"]
LN2 = np.log(2)
REPS = 1000

t = load().merge(pd.read_csv(os.path.join(WORK, "road_features.csv")), on="intersection_id")
s = sample(t)
s["x_ramp"] = s["log_ramp_dist"]
s["x_ramp400"] = s["ramp_within_400"]
print(f"Sample: {len(s):,} corners, {int(s.camera.sum())} cameras; median distance to a ramp "
      f"terminal {s.ramp_dist_m.median():,.0f} m (cameras {s.loc[s.camera == 1, 'ramp_dist_m'].median():,.0f} m, "
      f"others {s.loc[s.camera == 0, 'ramp_dist_m'].median():,.0f} m)")


# ================================================================ A  premise 1
prem = []
for fe, lab in ((None, "no ward FE (ward clusters)"), (FE, "ward FE (ward clusters)")):
    m = main_ame(s, "ramp", fe=fe)
    prem.append({"premise": "1 access -> camera", "model": lab,
                 "measure": "ln distance to ramp terminal, per doubling",
                 "estimate": m["ame_pp"] * LN2, "lo": m["lo"] * LN2, "hi": m["hi"] * LN2,
                 "p": m["p"], "unit": "pp of P(camera)", "n": m["n"], "cameras": m["n_cam"]})
    m = main_ame(s, "ramp400", fe=fe)
    prem.append({"premise": "1 access -> camera", "model": lab,
                 "measure": "ramp terminal within 400 m (0/1)",
                 "estimate": m["ame_pp"], "lo": m["lo"], "hi": m["hi"], "p": m["p"],
                 "unit": "pp of P(camera)", "n": m["n"], "cameras": m["n_cam"]})


# ================================================================ B  premise 2
wd = s.groupby(FE).agg(n=("camera", "size"), hisp=("x_pct_hispanic", "mean"), ramp=("x_ramp", "mean"))
w = wd.n / wd.n.sum()


def wcorr(a, b, w):
    ma, mb = (w * a).sum(), (w * b).sum()
    return float((w * (a - ma) * (b - mb)).sum() / np.sqrt((w * (a - ma) ** 2).sum() * (w * (b - mb) ** 2).sum()))


r_ward = wcorr(wd.hisp, wd.ramp, w)
rng = np.random.default_rng(1)
boot = []
for _ in range(REPS):
    k = rng.choice(len(wd), len(wd), replace=True)
    x = wd.iloc[k]
    boot.append(wcorr(x.hisp, x.ramp, x.n / x.n.sum()))
lo, hi = np.percentile(boot, [2.5, 97.5])
prem.append({"premise": "2 Hispanic share <-> access", "model": "across 50 wards, corner-weighted",
             "measure": "correlation of ward mean % Hispanic with ward mean ln ramp distance",
             "estimate": r_ward, "lo": lo, "hi": hi, "p": np.nan,
             "unit": "correlation (negative = Hispanic wards closer)", "n": len(wd), "cameras": np.nan})
o = sm.OLS(s["x_ramp"], sm.add_constant(pd.concat(
    [s["x_pct_hispanic"], pd.get_dummies(s[FE], prefix="w", drop_first=True, dtype=float)], axis=1))).fit(
    cov_type="cluster", cov_kwds={"groups": pd.factorize(s[FE])[0]})
ci = o.conf_int().loc["x_pct_hispanic"]
prem.append({"premise": "2 Hispanic share <-> access", "model": "within ward (OLS, ward FE, ward clusters)",
             "measure": "change in ln ramp distance per 10 pts Hispanic",
             "estimate": o.params["x_pct_hispanic"], "lo": ci[0], "hi": ci[1],
             "p": o.pvalues["x_pct_hispanic"], "unit": "ln metres (negative = closer)",
             "n": int(o.nobs), "cameras": np.nan})
P = pd.DataFrame(prem)
P.to_csv(os.path.join(TABLES, "8c_ramp_premises.csv"), index=False)


# ================================================================ C  test
C = patsy.dmatrix(CONTROLS, s, return_type="dataframe")          # intercept + controls
ward = s[FE].to_numpy()
s["ramp_b"] = s.groupby(FE)["x_ramp"].transform("mean")
s["ramp_w"] = s["x_ramp"] - s["ramp_b"]


def design(v, with_ramp):
    X = C.copy()
    b = s.groupby(FE)[f"x_{v}"].transform("mean")
    X["x_between"], X["x_within"] = b, s[f"x_{v}"] - b
    if with_ramp:
        X["ramp_between"], X["ramp_within"] = s["ramp_b"], s["ramp_w"]
    return X


def ame(y, X, cols):
    r = sm.Logit(y, X).fit(disp=0, method="newton", maxiter=100)
    p = r.predict(X)
    f = float(np.mean(p * (1 - p)))
    return {c: 100 * r.params[c] * f for c in cols}, r


y = s["camera"].to_numpy()
groups = {g: np.flatnonzero(ward == g) for g in np.unique(ward)}
keys = list(groups)
rng = np.random.default_rng(1)
picks = [rng.choice(keys, len(keys), replace=True) for _ in range(REPS)]
idx = [np.concatenate([groups[g] for g in pk]) for pk in picks]

rowsC = []
for v in ORDER:
    X0, X1 = design(v, False), design(v, True)
    a0, r0 = ame(y, X0, ["x_between", "x_within"])
    a1, r1 = ame(y, X1, ["x_between", "x_within", "ramp_between", "ramp_within"])
    # ward-clustered SEs for the two fits (delta method on the AME scale)
    se = {}
    for tag, X, r in (("without", X0, r0), ("with", X1, r1)):
        rc = sm.Logit(y, X).fit(disp=0, method="newton", cov_type="cluster",
                                cov_kwds={"groups": pd.factorize(ward)[0]})
        me = rc.get_margeff(at="overall").summary_frame()
        se[tag] = me
    bd = []
    for ii in idx:
        try:
            b0, _ = ame(y[ii], X0.iloc[ii], ["x_between", "x_within"])
            b1, _ = ame(y[ii], X1.iloc[ii], ["x_between", "x_within"])
            bd.append([b1["x_between"] - b0["x_between"], b1["x_within"] - b0["x_within"]])
        except Exception:
            continue
    bd = np.array(bd)
    for comp in ("between", "within"):
        k = 0 if comp == "between" else 1
        m0, m1 = se["without"].loc[f"x_{comp}"], se["with"].loc[f"x_{comp}"]
        rowsC.append({"variable": NEIGH[v][0], "unit": UNIT[v], "component": comp,
                      "without_access": 100 * m0["dy/dx"], "without_lo": 100 * m0["Conf. Int. Low"],
                      "without_hi": 100 * m0["Cont. Int. Hi."], "without_p": m0["Pr(>|z|)"],
                      "with_access": 100 * m1["dy/dx"], "with_lo": 100 * m1["Conf. Int. Low"],
                      "with_hi": 100 * m1["Cont. Int. Hi."], "with_p": m1["Pr(>|z|)"],
                      "change": a1[f"x_{comp}"] - a0[f"x_{comp}"],
                      "change_lo": np.percentile(bd[:, k], 2.5), "change_hi": np.percentile(bd[:, k], 97.5),
                      "bootstrap_draws": len(bd), "n": len(s), "cameras": int(y.sum())})
    ra = se["with"]
    for comp in ("between", "within"):
        m = ra.loc[f"ramp_{comp}"]
        rowsC.append({"variable": f"Ramp access ({NEIGH[v][0]} model)", "unit": "per doubling of distance",
                      "component": comp, "with_access": 100 * m["dy/dx"] * LN2,
                      "with_lo": 100 * m["Conf. Int. Low"] * LN2, "with_hi": 100 * m["Cont. Int. Hi."] * LN2,
                      "with_p": m["Pr(>|z|)"], "n": len(s), "cameras": int(y.sum())})
T = pd.DataFrame(rowsC)
T.to_csv(os.path.join(TABLES, "8c_ramp_test.csv"), index=False)


# ================================================================ D  ward FE + access
rowsD = []
for v in ORDER:
    for lab, extra in (("ward FE", None), ("ward FE + ln ramp distance", "x_ramp")):
        r, d = fe_logit(s, v, extra=extra)
        m = ame_of(r, d, v)
        rowsD.append({"model": lab, "variable": NEIGH[v][0], "unit": UNIT[v], "ame_pp": m["ame_pp"],
                      "lo": m["lo"], "hi": m["hi"], "p": m["p"], "n": m["n"], "cameras": m["n_cam"],
                      "wards": m["n_groups"]})
D = pd.DataFrame(rowsD)
D.to_csv(os.path.join(TABLES, "8c_ramp_ward_fe.csv"), index=False)


# ================================================================ figure: terminal check
G = ox.load_graphml(os.path.join(RAW, "chicago_drive.graphml"))
e = ox.graph_to_gdfs(ox.project_graph(G, to_crs=f"EPSG:{CRS}"), nodes=False)
hw = e["highway"].astype(str)
mway = e[hw.str.contains("motorway") & ~hw.str.contains("link")]
mlink = e[hw.str.contains("motorway_link")]
surf = e[hw.str.contains("primary|secondary|tertiary") & ~hw.str.contains("motorway")]
term = gpd.read_file(os.path.join(WORK, "ramp_terminals.gpkg"))
uni = gpd.read_file(os.path.join(WORK, "universe.gpkg"))
AREAS = {"Kennedy Expwy., Addison to Belmont": (-87.7186, 41.9435),
         "Dan Ryan Expwy. near 63rd St.": (-87.6305, 41.7798),
         "Eisenhower Expwy. at Cicero Ave.": (-87.7454, 41.8740),
         "Stevenson Expwy. at Cicero Ave. (a camera site)": (-87.7436, 41.8095)}
INK, MUTED, SURFACE = "#0b0b0b", "#52514e", "#fcfcfb"
plt.rcParams.update({"font.size": 9, "text.color": INK, "figure.facecolor": SURFACE})
fig, axes = plt.subplots(2, 2, figsize=(9, 9.3))
for ax, (name, (lon, lat)) in zip(axes.flat, AREAS.items()):
    p = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs=4326).to_crs(CRS).iloc[0]
    x0, y0, x1, y1 = p.x - 1200, p.y - 1200, p.x + 1200, p.y + 1200
    surf.cx[x0:x1, y0:y1].plot(ax=ax, color="#c9c8c2", linewidth=0.9)
    mway.cx[x0:x1, y0:y1].plot(ax=ax, color="#9b2c2c", linewidth=2.4)
    mlink.cx[x0:x1, y0:y1].plot(ax=ax, color="#eb6834", linewidth=1.3)
    uni.cx[x0:x1, y0:y1].plot(ax=ax, color="#2a78d6", markersize=16, zorder=3)
    term.cx[x0:x1, y0:y1].plot(ax=ax, color=INK, marker="x", markersize=45, linewidth=1.4, zorder=4)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_title(name, loc="left", fontsize=9.5)
    ax.set_axis_off()
handles = [plt.Line2D([], [], color="#9b2c2c", lw=2.4, label="Expressway (OSM motorway)"),
           plt.Line2D([], [], color="#eb6834", lw=1.3, label="Ramp (motorway_link)"),
           plt.Line2D([], [], color="#c9c8c2", lw=0.9, label="Major surface street"),
           plt.Line2D([], [], color="#2a78d6", marker="o", lw=0, label="Signalized corner in the study"),
           plt.Line2D([], [], color=INK, marker="x", lw=0, label="Ramp terminal (ramp meets surface street)")]
fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=8.5)
fig.suptitle("Ramp terminals found in the 2026 OpenStreetMap network (each panel 2.4 km wide)",
             x=0.02, ha="left", fontsize=10.5)
fig.tight_layout(rect=(0, 0.07, 1, 0.97))
fig.savefig(os.path.join(FIGURES, "8c_ramp_terminals.png"), dpi=200, bbox_inches="tight")
plt.close(fig)


# ================================================================ report
pd.set_option("display.width", 220)
print("\nA/B. PREMISES")
for _, r in P.iterrows():
    p = f" p={r.p:.3f}" if pd.notna(r.p) else ""
    print(f"  [{r.premise}] {r.model:<42} {r.measure:<62} {r.estimate:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}]{p}")
print("\nC. BETWEEN/WITHIN DECOMPOSITION, without vs with ramp access (AME pp per unit)")
for _, r in T[T.change.notna()].iterrows():
    print(f"  {r.variable:<28} {r.component:<8} {r.without_access:+.2f} (p={r.without_p:.3f}) -> "
          f"{r.with_access:+.2f} (p={r.with_p:.3f})   change {r.change:+.2f} [{r.change_lo:+.2f}, {r.change_hi:+.2f}]")
print("  ramp access terms (Hispanic model): " + "; ".join(
    f"{r.component} {r.with_access:+.2f} [{r.with_lo:+.2f}, {r.with_hi:+.2f}] p={r.with_p:.3f}"
    for _, r in T[T.variable.str.startswith("Ramp access (% Hispanic")].iterrows()))
print("\nD. WARD FE with and without ln ramp distance")
for _, r in D.iterrows():
    print(f"  {r.model:<28} {r.variable:<28} {r.ame_pp:+.2f} [{r.lo:+.2f}, {r.hi:+.2f}] p={r.p:.3f}")
print("\nWrote tables/8c_ramp_*.csv, figures/8c_ramp_terminals.png")
