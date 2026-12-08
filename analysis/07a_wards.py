"""
07a_wards.py  —  RQ3: does the neighborhood still matter inside a ward?
(Milestone 3, feedback points 2.1 and 3; owner: Saad)

A  MAIN MODEL. Each corner is compared only with corners in the same 2003
   ward (ward fixed effects), errors clustered by ward: helpers.main_ame.
   Shown beside the Milestone 2 model (no ward effects), a between/within
   split of each measure (Mundlak), community-area fixed effects, a linear
   probability model and a conditional logit.
B  WHERE THE CAMERA CORNERS ARE. Observed minus expected cameras for every
   ward and community area, where "expected" uses traffic and road type
   only. Then the main estimates again, leaving out one community area or
   one ward at a time.
C  ALDERMAN ALIGNMENT. The share of divided council votes on which the
   ward's alderman sided with Mayor Daley (UIC council reports, 2003-07 and
   2007-11 terms, 2003 ward map). Does it predict cameras, and do the
   neighborhood gaps differ between more and less aligned wards?

READS   data_work/analysis_table.csv, data/Wards_20261029.csv (portal xt4z-bnwh),
        data/council_data/alderman_agreement_panel_2003_2017.csv
WRITES  tables/7a_main_model.csv, tables/7a_wards.csv, tables/7a_community_areas.csv,
        tables/7a_leave_one_out.csv, tables/7a_alignment.csv,
        figures/7a_main_model.png, figures/7a_map_wards.png,
        figures/7a_leave_one_out.png, figures/7a_alignment.png
"""

import os

import geopandas as gpd
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import patsy
import statsmodels.formula.api as smf
from shapely import wkt
from statsmodels.discrete.conditional_models import ConditionalLogit

from helpers import (CONTROLS, FE, FIGURES, NEIGH, TABLES, UNIT, ame_of, fe_logit, load,
                     logit_ame, main_ame, sample, within_groups)

matplotlib.use("Agg")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CRS = 26916

t = load()
s = sample(t)
d = within_groups(s)
# The two downtown wards (42: Loop and Near North; 2: Loop, Near West and Near
# South in 2003) hold 423 busy corners but 8 cameras. Every result is also
# shown without them.
DOWNTOWN = [42, 2]
nd = s[~s[FE].isin(DOWNTOWN)]
print(f"Sample: {len(s):,} corners, {int(s.camera.sum())} cameras, {s[FE].nunique()} wards. "
      f"Within-ward sample: {len(d):,} corners in {d[FE].nunique()} wards "
      f"({s[FE].nunique() - d[FE].nunique()} wards with no camera drop out, {len(s) - len(d)} corners)")


def ci(m):
    return f"{m['ame_pp']:+.2f} [{m['lo']:+.2f}, {m['hi']:+.2f}] p={m['p']:.3f}"


def mundlak(v):
    """Split x into the ward average and the corner's distance from it; fit
    both in one logit without ward effects. AMEs in pp per unit."""
    m = s.copy()
    m["x_between"] = m.groupby(FE)[f"x_{v}"].transform("mean")
    m["x_within"] = m[f"x_{v}"] - m["x_between"]
    r = smf.logit(f"camera ~ x_between + x_within + {CONTROLS}", m).fit(
        disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(m[FE])[0]})
    me = r.get_margeff(at="overall").summary_frame()
    out = {}
    for k in ("between", "within"):
        row = me.loc[f"x_{k}"]
        out.update({f"{k}_ame_pp": 100 * row["dy/dx"], f"{k}_lo": 100 * row["Conf. Int. Low"],
                    f"{k}_hi": 100 * row["Cont. Int. Hi."], f"{k}_p": row["Pr(>|z|)"]})
    return out


# ================================================================ A  main model
rows = []
for v, (lab, _) in NEIGH.items():
    m2 = logit_ame(s, v, CONTROLS)                                   # Milestone 2
    m2w = main_ame(s, v, fe=None)                                    # same, ward clusters
    main = main_ame(s, v)                                            # ward FE (main)
    caf = main_ame(s, v, fe="community_area", cluster="community_area")
    lpm = smf.ols(f"camera ~ x_{v} + {CONTROLS} + C({FE})", d).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(d[FE])[0]})
    X = patsy.dmatrix(f"x_{v} + {CONTROLS}", d, return_type="dataframe").drop(columns="Intercept")
    cl = ConditionalLogit(d["camera"].values, X, groups=d[FE].values).fit(disp=0)
    lci = lpm.conf_int().loc[f"x_{v}"]
    m2n, mainn = main_ame(nd, v, fe=None), main_ame(nd, v)
    rows.append({
        "variable": lab, "unit": UNIT[v],
        "main_ame_pp": main["ame_pp"], "main_lo": main["lo"], "main_hi": main["hi"],
        "main_p": main["p"], "main_odds_ratio": main["odds_ratio"],
        "main_n": main["n"], "main_cameras": main["n_cam"], "main_wards": main["n_groups"],
        "m2_ame_pp": m2["ame_pp"], "m2_lo": m2["lo"], "m2_hi": m2["hi"], "m2_p": m2["p"],
        "m2_wardcl_lo": m2w["lo"], "m2_wardcl_hi": m2w["hi"], "m2_wardcl_p": m2w["p"],
        **mundlak(v),
        "ca_fe_ame_pp": caf["ame_pp"], "ca_fe_lo": caf["lo"], "ca_fe_hi": caf["hi"],
        "ca_fe_p": caf["p"], "ca_fe_n": caf["n"],
        "lpm_pp": 100 * lpm.params[f"x_{v}"], "lpm_lo": 100 * lci[0], "lpm_hi": 100 * lci[1],
        "lpm_p": lpm.pvalues[f"x_{v}"],
        "clogit_odds_ratio": float(np.exp(cl.params[f"x_{v}"])), "clogit_p": cl.pvalues[f"x_{v}"],
        "no_downtown_m2_ame_pp": m2n["ame_pp"], "no_downtown_m2_p": m2n["p"],
        "no_downtown_main_ame_pp": mainn["ame_pp"], "no_downtown_main_p": mainn["p"],
    })
A = pd.DataFrame(rows)
A.to_csv(os.path.join(TABLES, "7a_main_model.csv"), index=False)

print("\nA. MAIN MODEL: AME on P(camera by 2011), pp per unit")
print(f"  {'':<28} {'Milestone 2 (no ward FE)':<32} {'MAIN: ward FE, ward clusters':<32}"
      f" {'between wards':<16} {'within ward':<16} {'LPM p':>6} {'clogit p':>8}")
for _, x in A.iterrows():
    print(f"  {x.variable:<28} {x.m2_ame_pp:+.2f} [{x.m2_lo:+.2f},{x.m2_hi:+.2f}] p={x.m2_p:.3f}"
          f"     {x.main_ame_pp:+.2f} [{x.main_lo:+.2f},{x.main_hi:+.2f}] p={x.main_p:.3f}"
          f"     {x.between_ame_pp:+.2f} p={x.between_p:.3f}  {x.within_ame_pp:+.2f} p={x.within_p:.3f}"
          f"  {x.lpm_p:6.3f} {x.clogit_p:8.3f}")
print("  community-area FE instead: " + "; ".join(
    f"{x.variable} {x.ca_fe_ame_pp:+.2f} (p={x.ca_fe_p:.3f})" for _, x in A.iterrows()))
print(f"  without the downtown wards {DOWNTOWN} ({len(s) - len(nd)} corners, "
      f"{int(s.camera.sum() - nd.camera.sum())} cameras):")
for _, x in A.iterrows():
    print(f"    {x.variable:<28} Milestone 2 model {x.no_downtown_m2_ame_pp:+.2f} (p={x.no_downtown_m2_p:.3f})"
          f"   main model {x.no_downtown_main_ame_pp:+.2f} (p={x.no_downtown_main_p:.3f})")


# ================================================================ B  where the corners are
base = smf.logit(f"camera ~ {CONTROLS}", s).fit(disp=0)
s["expected"] = base.predict(s)


def by_unit(key, name_col=None):
    agg = {"corners": ("camera", "size"), "cameras": ("camera", "sum"),
           "expected": ("expected", "sum")}
    agg.update({f"mean_{v}": (f"x_{v}", "mean") for v in NEIGH})
    g = s.groupby(key).agg(**agg)
    if name_col:
        g.insert(0, name_col, s.groupby(key)[name_col].first())
    g["excess"] = g["cameras"] - g["expected"]
    # back to natural units: shares in %, income in $ (x_ shares are fraction*10)
    for v, (_, scale) in NEIGH.items():
        g[f"mean_{v}"] = g[f"mean_{v}"] * (10 if scale == 10 else 1 / scale)
    return g.sort_values("excess", ascending=False)


W = by_unit(FE)
C = by_unit("community_area", "community")


def wcorr(g, v):
    """Correlation between a unit's excess cameras and its average measure,
    weighted by the number of corners."""
    w = g["corners"] / g["corners"].sum()
    x, y = g[f"mean_{v}"], g["excess"]
    mx, my = (w * x).sum(), (w * y).sum()
    return float((w * (x - mx) * (y - my)).sum() / np.sqrt((w * (x - mx) ** 2).sum() * (w * (y - my) ** 2).sum()))


print("\nB. WHERE THE CAMERA CORNERS ARE (expected = traffic and road type only)")
for name, g in (("wards", W), ("community areas", C)):
    top = g.head(10)
    print(f"  {name}: the 10 with the most excess cameras hold {int(top.cameras.sum())} of "
          f"{int(g.cameras.sum())} cameras ({top.cameras.sum() / g.cameras.sum():.0%}) and "
          f"{int(top.corners.sum())} of {int(g.corners.sum())} corners; "
          f"{int((g.cameras == 0).sum())} {name} have none")
    print("    corr(excess cameras, average measure), corner-weighted: " + ", ".join(
        f"{lab.split(' (')[0]} {wcorr(g, v):+.2f}" for v, (lab, _) in NEIGH.items()))
print("  top 8 wards by excess cameras:")
print(W.head(8)[["corners", "cameras", "expected", "excess", "mean_pct_hispanic",
                 "mean_pct_no_car", "mean_median_income"]].round(1).to_string())
print("  top 8 community areas by excess cameras:")
print(C.head(8)[["community", "corners", "cameras", "expected", "excess",
                 "mean_pct_hispanic", "mean_pct_no_car"]].round(1).to_string())

# leave one out: the two Milestone 2 findings in the model without ward
# effects (where they live), and the within-ward income gap in the main model
LOO_SPECS = [("No ward FE", "pct_hispanic", dict(fe=None)),
             ("No ward FE", "pct_no_car", dict(fe=None)),
             ("Ward FE (main)", "median_income", {}),
             ("Ward FE (main)", "pct_hispanic", {})]
loo = []
for model, v, kw in LOO_SPECS:
    full = main_ame(s, v, **kw)
    loo.append({"model": model, "variable": NEIGH[v][0], "dropped": "none", "unit": "",
                **{k: full[k] for k in ("ame_pp", "lo", "hi", "p", "n_cam")}})
    for col, kind in (("community_area", "community area"), (FE, "ward")):
        for u in sorted(s[col].unique()):
            m = main_ame(s[s[col] != u], v, **kw)
            name = s.loc[s.community_area == u, "community"].iloc[0] if col == "community_area" else f"Ward {int(u)}"
            loo.append({"model": model, "variable": NEIGH[v][0], "dropped": kind, "unit": name,
                        **{k: m[k] for k in ("ame_pp", "lo", "hi", "p", "n_cam")}})
L = pd.DataFrame(loo)
L.to_csv(os.path.join(TABLES, "7a_leave_one_out.csv"), index=False)
print("\n  leave one out (range of the estimate; how many drops make p >= 0.05):")
for (model, var), g in L.groupby(["model", "variable"], sort=False):
    full = g[g.dropped == "none"].iloc[0]
    for kind, h in g[g.dropped != "none"].groupby("dropped"):
        lo, hi = h.loc[h.ame_pp.idxmin()], h.loc[h.ame_pp.idxmax()]
        flips = (f"{int((h.p >= 0.05).sum())}/{len(h)} lose p<0.05" if full.p < 0.05
                 else f"{int((h.p < 0.05).sum())}/{len(h)} reach p<0.05")
        print(f"    {model:<15} {var:<27} full {full.ame_pp:+.2f} (p={full.p:.3f}) | drop one "
              f"{kind:<14}: {lo.ame_pp:+.2f} ({lo.unit}) to {hi.ame_pp:+.2f} ({hi.unit}); {flips}")


# ================================================================ C  alderman alignment
panel = pd.read_csv(os.path.join(DATA, "council_data", "alderman_agreement_panel_2003_2017.csv"))
al = (panel[panel.council_term.isin(["2003-2007", "2007-2011"])]
      .pivot(index="ward", columns="council_term", values="pct_agree_mayor")
      .rename(columns={"2003-2007": "agree_2003_07", "2007-2011": "agree_2007_11"}))
al["agree_2003_11"] = al[["agree_2003_07", "agree_2007_11"]].mean(axis=1)
al.index.name = FE
W = W.join(al)
W.to_csv(os.path.join(TABLES, "7a_wards.csv"))
C.to_csv(os.path.join(TABLES, "7a_community_areas.csv"))

med = al["agree_2003_11"].median()
s = s.join(al, on=FE)
for c in ("agree_2003_07", "agree_2007_11", "agree_2003_11"):
    s[f"x_{c}"] = s[c] / 10                                          # per 10 points
s["x_align_c"] = s["x_agree_2003_11"] - s["x_agree_2003_11"].mean()

crow = []


def add(label, m, **extra):
    crow.append({"test": label, "estimate": m["ame_pp"], "lo": m["lo"], "hi": m["hi"],
                 "p": m["p"], "n": m["n"], "cameras": m["n_cam"], **extra})


# C1: does alignment predict cameras? (ward-level, so no ward FE here)
for c, lab in (("agree_2003_11", "2003-11 average"), ("agree_2003_07", "2003-07 term"),
               ("agree_2007_11", "2007-11 term")):
    r, dd = fe_logit(s, c, fe=None)
    add(f"Alignment ({lab}) -> camera, pp per 10 pts", ame_of(r, dd, c, fe=None), unit="pp per 10 pts")
r, dd = fe_logit(s, ["agree_2003_11", "pct_hispanic"], fe=None)
add("Alignment (2003-11), with % Hispanic in the model", ame_of(r, dd, "agree_2003_11", fe=None),
    unit="pp per 10 pts")
add("% Hispanic, with alignment in the model (no ward FE)", ame_of(r, dd, "pct_hispanic", fe=None),
    unit="pp per 10 pts")
r, dd = fe_logit(s, ["agree_2003_11", "pct_no_car"], fe=None)
add("% households without a car, with alignment in the model (no ward FE)",
    ame_of(r, dd, "pct_no_car", fe=None), unit="pp per 10 pts")
# is the alignment effect carried by a few independent (low-alignment) wards?
r, dd = fe_logit(s[s["agree_2003_11"] >= 75], "agree_2003_11", fe=None)
add("Alignment (2003-11), wards at 75% or more only", ame_of(r, dd, "agree_2003_11", fe=None),
    unit="pp per 10 pts")
r, dd = fe_logit(s[~s[FE].isin(DOWNTOWN)], "agree_2003_11", fe=None)
add("Alignment (2003-11), without the downtown wards 42 and 2",
    ame_of(r, dd, "agree_2003_11", fe=None), unit="pp per 10 pts")
r, dd = fe_logit(s[~s[FE].isin(DOWNTOWN)], ["agree_2003_11", "pct_hispanic"], fe=None)
add("% Hispanic, with alignment, without the downtown wards",
    ame_of(r, dd, "pct_hispanic", fe=None), unit="pp per 10 pts")
s["x_align_rank"] = s[FE].map(al["agree_2003_11"].rank(pct=True)) * 10
r, dd = fe_logit(s, "align_rank", fe=None)
add("Alignment as a ward rank (per 10 percentile points)", ame_of(r, dd, "align_rank", fe=None),
    unit="pp per 10 percentiles")
wc = W.dropna(subset=["agree_2003_11"])
rho = np.corrcoef(wc["agree_2003_11"], wc["excess"])[0, 1]
rho_h = np.corrcoef(wc["agree_2003_11"], wc["mean_pct_hispanic"])[0, 1]
rho_c = np.corrcoef(wc["agree_2003_11"], wc["mean_pct_no_car"])[0, 1]

# C2: does a gap differ with alignment? interaction inside the ward-FE model
for v, (lab, _) in NEIGH.items():
    r, dd = fe_logit(s, v, extra=f"x_{v}:x_align_c")
    term = f"x_{v}:x_align_c"
    lo, hi = r.conf_int().loc[term]
    crow.append({"test": f"{lab} x alignment (ward FE), odds ratio per 10 pts",
                 "estimate": float(np.exp(r.params[term])), "lo": float(np.exp(lo)),
                 "hi": float(np.exp(hi)), "p": r.pvalues[term], "n": int(r.nobs),
                 "cameras": int(dd.camera.sum()), "unit": "ratio of odds ratios"})
    # C3: the main estimate within more and less aligned wards
    for grp, mask in (("more aligned", s["agree_2003_11"] > med), ("less aligned", s["agree_2003_11"] <= med)):
        add(f"{lab}, ward FE, {grp} wards", main_ame(s[mask], v), unit=UNIT[v])
Cal = pd.DataFrame(crow)
Cal.to_csv(os.path.join(TABLES, "7a_alignment.csv"), index=False)

print(f"\nC. ALDERMAN ALIGNMENT with the mayor (share of divided votes; median of the 2003-11 "
      f"average = {med:.1f}%, range {al.agree_2003_11.min():.0f}-{al.agree_2003_11.max():.0f}%)")
print(f"  ward-level correlation of alignment with excess cameras: {rho:+.2f}; with the ward's "
      f"% Hispanic: {rho_h:+.2f}; with % without a car: {rho_c:+.2f} (50 wards)")
print("  least aligned wards: " + ", ".join(
    f"{int(w)} ({a:.0f}%)" for w, a in al["agree_2003_11"].nsmallest(6).items()))
for _, x in Cal.iterrows():
    print(f"  {x.test:<62} {x.estimate:+.3f} [{x.lo:+.3f}, {x.hi:+.3f}] p={x.p:.3f}")


# ================================================================ figures
INK, MUTED, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e8e7e3"
GREY, BLUE, ORANGE = "#b5b4ae", "#2a78d6", "#eb6834"
plt.rcParams.update({"font.size": 9, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": INK,
                     "figure.facecolor": SURFACE, "axes.facecolor": SURFACE})


def tidy(ax):
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)


# A: Milestone 2 vs between vs within
fig, ax = plt.subplots(figsize=(7.8, 4.0))
y = np.arange(len(A))[::-1]
series = [("m2", GREY, "Milestone 2 model: no ward effects"),
          ("between", ORANGE, "Between wards: the ward's average"),
          ("main", BLUE, "Within ward: ward fixed effects (main model)")]
for off, (pre, color, lab) in zip((0.22, 0.0, -0.22), series):
    est = A[f"{pre}_ame_pp"]
    ax.errorbar(est, y + off, xerr=[est - A[f"{pre}_lo"], A[f"{pre}_hi"] - est], fmt="o",
                color=color, ecolor=color, elinewidth=2, capsize=0, markersize=5, label=lab)
ax.axvline(0, color=MUTED, linewidth=0.8)
ax.set_yticks(y, [f"{v} ({u})" for v, u in zip(A.variable, A.unit)])
ax.set_xlabel("Change in probability of a camera by 2011 (percentage points), 95% CI, errors clustered by ward")
tidy(ax)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=3, fontsize=7.5)
ax.set_title("Neighborhood gaps between wards and within wards, at equal traffic and road type",
             loc="left", fontsize=10.5)
fig.tight_layout()
fig.savefig(os.path.join(FIGURES, "7a_main_model.png"), dpi=200, bbox_inches="tight")
plt.close(fig)

# B: ward maps
# same boundary file as pipeline/04_census.py: Chicago Data Portal xt4z-bnwh,
# "Boundaries - Wards (2003-2015)", in force May 2003 to May 2015
wards = pd.read_csv(os.path.join(DATA, "Wards_20261029.csv"))
wards = wards[pd.to_numeric(wards["WARD"], errors="coerce").notna()]     # drops "OUT" pieces
wards = gpd.GeoDataFrame(wards, geometry=wards["the_geom"].map(wkt.loads), crs=4326).to_crs(CRS)
wards = wards.dissolve(by="WARD").reset_index()
wards[FE] = wards["WARD"].astype(int)
wards = wards.merge(W.reset_index(), on=FE, how="left")
pts = gpd.GeoDataFrame(s, geometry=gpd.points_from_xy(s.lon, s.lat), crs=4326).to_crs(CRS)
cams = pts[pts.camera == 1]

fig, axes = plt.subplots(1, 2, figsize=(9.5, 6.6))
ax = axes[0]
wards.plot(column="mean_pct_hispanic", cmap="Blues", ax=ax, edgecolor="white", linewidth=0.5,
           legend=True, vmin=0, vmax=80,
           legend_kwds={"orientation": "horizontal", "shrink": 0.6, "pad": 0.01,
                        "label": "% Hispanic, average over the ward's corners (Census 2000)"})
cams.plot(ax=ax, color=ORANGE, markersize=7, edgecolor=INK, linewidth=0.3)
ax.set_title("Who lives in each ward\n(orange: the 184 camera corners)", loc="left", fontsize=10)
ax = axes[1]
# scale clipped at +-5 so the two downtown wards (-21, -11) do not wash out the rest
wards.plot(column="excess", cmap="RdBu_r", vmin=-5, vmax=5, ax=ax, edgecolor="white",
           linewidth=0.5, legend=True,
           legend_kwds={"orientation": "horizontal", "shrink": 0.6, "pad": 0.01, "extend": "both",
                        "label": "cameras minus cameras expected from traffic and road type"})
for _, w in wards[wards["excess"].abs() >= 2.5].iterrows():
    c = w.geometry.representative_point()
    ax.annotate(f"{w[FE]}\n{w['excess']:+.0f}", (c.x, c.y), ha="center", va="center",
                fontsize=6, color="white" if w["excess"] < -4 else INK)
ax.set_title("More or fewer cameras than traffic predicts\n(labels: ward and excess, where 2.5 or more)",
             loc="left", fontsize=10)
for ax in axes:
    ax.set_axis_off()
fig.tight_layout()
fig.savefig(os.path.join(FIGURES, "7a_map_wards.png"), dpi=200, bbox_inches="tight")
plt.close(fig)

# B: leave one out
fig, axes = plt.subplots(1, len(LOO_SPECS), figsize=(11, 3.2), sharey=False)
for ax, (model, v, _) in zip(axes, LOO_SPECS):
    g = L[(L.model == model) & (L.variable == NEIGH[v][0])]
    full = g[g.dropped == "none"].iloc[0]
    for k, (kind, color) in enumerate((("community area", BLUE), ("ward", ORANGE))):
        h = g[g.dropped == kind].sort_values("ame_pp")
        yy = np.linspace(k + 0.08, k + 0.92, len(h))
        sig = h.p < 0.05
        ax.scatter(h.ame_pp[sig], yy[sig.values], s=9, color=color)
        ax.scatter(h.ame_pp[~sig], yy[~sig.values], s=9, facecolors="none", edgecolors=color)
    ax.axvline(full.ame_pp, color=INK, linewidth=1)
    ax.axvline(0, color=MUTED, linewidth=0.6, linestyle=":")
    ax.set_yticks([0.5, 1.5], ["drop one\ncommunity area", "drop one\nward"])
    ax.set_title(f"{NEIGH[v][0]}\n{model}", loc="left", fontsize=8.5)
    ax.set_xlabel(f"AME, pp ({UNIT[v]})", fontsize=8)
    tidy(ax)
fig.suptitle("Leave one out: each dot drops one area (filled: p < 0.05; line: full sample)",
             x=0.01, ha="left", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(FIGURES, "7a_leave_one_out.png"), dpi=200, bbox_inches="tight")
plt.close(fig)

# C: alignment
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1, 1.25]})
ax = axes[0]
ax.scatter(wc["agree_2003_11"], wc["excess"], s=wc["corners"] / 3, color=BLUE, alpha=0.7)
for w in DOWNTOWN:
    ax.annotate(f"Ward {w} (downtown)", (wc.loc[w, "agree_2003_11"], wc.loc[w, "excess"]),
                xytext=(8, 0), textcoords="offset points", fontsize=7, color=MUTED, va="center")
ax.axhline(0, color=MUTED, linewidth=0.6)
ax.set_xlabel("% of divided council votes with the mayor, 2003-11 average")
ax.set_ylabel("cameras minus expected")
ax.set_title(f"Alignment and excess cameras, 50 wards (r = {rho:+.2f})", loc="left", fontsize=9.5)
ax.grid(color=GRID, linewidth=0.6)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
ax = axes[1]
sp_ = Cal[Cal.test.str.contains("aligned wards")].copy()
sp_["var"] = sp_.test.str.split(", ward FE").str[0]
sp_["grp"] = np.where(sp_.test.str.contains("more aligned"), "more aligned", "less aligned")
vars_ = list(dict.fromkeys(sp_["var"]))
yy = np.arange(len(vars_))[::-1]
for off, (grp, color) in zip((0.15, -0.15), (("more aligned", BLUE), ("less aligned", ORANGE))):
    h = sp_[sp_.grp == grp].set_index("var").loc[vars_]
    ax.errorbar(h.estimate, yy + off, xerr=[h.estimate - h.lo, h.hi - h.estimate], fmt="o",
                color=color, ecolor=color, elinewidth=2, capsize=0, markersize=5,
                label=f"{grp} wards (split at {med:.0f}%)")
ax.axvline(0, color=MUTED, linewidth=0.8)
ax.set_yticks(yy, [f"{v} ({UNIT[k]})" for v, k in zip(vars_, NEIGH)])
ax.set_xlabel("Within-ward AME, pp, 95% CI")
tidy(ax)
ax.legend(frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.4, -0.15), ncol=2)
ax.set_title("Within-ward gaps in more and less aligned wards", loc="left", fontsize=9.5)
fig.tight_layout()
fig.savefig(os.path.join(FIGURES, "7a_alignment.png"), dpi=200, bbox_inches="tight")
plt.close(fig)
print("\nWrote tables/7a_*.csv and figures/7a_*.png")
