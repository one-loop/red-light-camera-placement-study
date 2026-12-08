"""
07e_removals.py  —  RQ2: among corners that got a camera, which lost it?
(Milestone 3, feedback point 7; owner: Salem)

In January 2014 and March 2015 CDOT removed 78 cameras from 39 intersections
"based on review of crash data" (CDOT 2017 and 2018 reports): the city's own
judgement that these sites had too few crashes to need a camera. If cameras
were over-placed at poorer corners, those cameras should be removed more
often. If poorer corners got cameras because they had more crashes, they
should be removed no more often than the rest.

OUTCOME   removed_lowcrash = 1 for the January 2014 and March 2015 waves (35 of
          the 39 sit in the main sample), 0 for cameras still active in 2018.
          The 2017 wave (moved under a different rule, the 2017 Northwestern
          study) and the 5 sites relocated before 2014 are left out.
          Check: removed_any = 1 for every removal (46 in the sample).

A  RAW GAPS. Removed minus kept means, standardized difference, Mann-Whitney.
B  MODELS, one neighborhood variable at a time, on the camera corners only:
   logit with the RQ1 controls, errors clustered by 2003 ward (main), and a
   linear probability model with ward fixed effects (check: many wards hold
   one or two camera corners). Holm correction for the five measures.
   Road types with no removal are dropped first (helpers.common_support):
   3 kept cameras sit where only one street is major and no removed one does,
   which a logit cannot fit. With 35 removals the traffic spline has 3 df.
C  POLITICS. Did cameras in wards whose alderman sided more often with Mayor
   Emanuel survive more often? Alignment is the 2011-15 term (UIC Report #7,
   2003-2015 ward map), the council in office for both removal waves. Checks:
   adding income, leaving out downtown, the March 2015 wave alone (a month
   before the mayoral runoff), and any removal.

D  INSTALL DATES (feedback point 6). The city's portal gives an install date
   only for cameras still running, so the timing models in 06c drop every
   removed site. Two documents give dates back:
     - Northwestern study (Mahmassani et al. 2017, Tables 4.1.2-4.1.5): the
       commissioning date of every camera it analysed, removed ones included
       (read by data/code/northwestern_dates.py). It dates 27 of the 47
       removed sites, both cameras at each. Its removal dates agree with our
       camera history at all 85 corners it lists.
     - 2013 Inspector General audit (Red-Light Camera Installation Audit,
       May 14, 2013): the initial installation dates of the 5 relocated sites
       (Sec. II.E), and "67 intersections where RLCs were installed prior to
       January 1, 2008" (Sec. IV, Q3) against "130 intersections after
       January 2008" (Sec. IV, Q1). We already date all but about 2 of the 67,
       so the 20 removed sites still undated are almost all from 2008-11.
   We rerun the wave models (06c spec and the main ward model): (1) removed
   sites dropped, as in Milestone 2; (2) real dates added, the rest dropped;
   (3) real dates, the rest in 2007-11, as the audit count implies; (4) real
   dates, the rest in 2004-06, a worst case the audit rules out. In that
   last case the ward model cannot be estimated for 2004-06 (its covariance
   is singular: too few early cameras per ward), so only the 06c spec is shown.

Logits use lbfgs: newton stalls on this small sample (the estimates agree),
and every fit is checked for convergence.

READS   data_work/analysis_table.csv, data_work/cameras.gpkg,
        data/council_data/alderman_agreement_panel_2003_2017.csv,
        data/code/nw_install_dates.csv
WRITES  tables/7e_removals_gaps.csv, tables/7e_removals_models.csv,
        tables/7e_removals_alignment.csv, tables/7e_install_dates.csv,
        tables/7e_paper_table_removals_steps.csv,
        tables/7e_paper_table_removals_neighborhoods.csv, figures/7e_removals.png
"""

import os

import geopandas as gpd
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import mannwhitneyu
from statsmodels.stats.multitest import multipletests

from helpers import (FE, FIGURES, NEIGH, TABLES, UNIT, WORK, common_support, load,
                     logit_ame, main_ame, sample)

matplotlib.use("Agg")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
LOWCRASH = ["January 2014 wave", "March 2015 wave"]
DOWNTOWN = [42, 2]

t = load()
s = sample(t)
c = s[s.camera == 1].copy()
c["removed_any"] = c["removal_wave"].notna().astype(int)
c["removed_lowcrash"] = c["removal_wave"].isin(LOWCRASH).astype(int)
c["removed_mar2015"] = (c["removal_wave"] == "March 2015 wave").astype(int)
main = c[c["removal_wave"].isna() | c["removal_wave"].isin(LOWCRASH)]
mar = c[c["removal_wave"].isna() | (c["removal_wave"] == "March 2015 wave")]
print(f"Camera corners: {len(c)} in {c[FE].nunique()} wards. Main comparison: "
      f"{int(main.removed_lowcrash.sum())} removed for low crashes vs "
      f"{int((main.removed_lowcrash == 0).sum())} kept (base rate {main.removed_lowcrash.mean():.1%}). "
      f"All removals: {int(c.removed_any.sum())}.")


def ci(m):
    return f"{m['estimate']:+.2f} [{m['lo']:+.2f}, {m['hi']:+.2f}] p={m['p']:.3f}"


def removal_logit(d, outcome, xvars, var):
    """Logit of `outcome` on `xvars` and the controls, errors clustered by
    ward. Returns the average marginal effect of `var` in pp per unit."""
    d, controls = common_support(d, outcome)
    r = smf.logit(f"{outcome} ~ {' + '.join(xvars)} + {controls}", d).fit(
        disp=0, method="lbfgs", maxiter=20000, cov_type="cluster",
        cov_kwds={"groups": pd.factorize(d[FE])[0]})
    assert r.mle_retvals["converged"], f"logit did not converge: {outcome} ~ {xvars}"
    me = r.get_margeff(at="overall").summary_frame().loc[var]
    return {"estimate": 100 * me["dy/dx"], "lo": 100 * me["Conf. Int. Low"],
            "hi": 100 * me["Cont. Int. Hi."], "p": me["Pr(>|z|)"],
            "n": len(d), "removed": int(d[outcome].sum()), "wards": d[FE].nunique()}


def removal_lpm_fe(d, outcome, var):
    """Linear probability model with ward fixed effects, ward clusters."""
    d, controls = common_support(d, outcome)
    r = smf.ols(f"{outcome} ~ {var} + {controls} + C({FE})", d).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(d[FE])[0]})
    lo, hi = r.conf_int().loc[var]
    return {"estimate": 100 * r.params[var], "lo": 100 * lo, "hi": 100 * hi,
            "p": r.pvalues[var], "n": len(d), "removed": int(d[outcome].sum()),
            "wards": d[FE].nunique()}


# ================================================================ A  raw gaps
rows = []
for outcome, d in (("removed_lowcrash", main), ("removed_any", c)):
    for v, (lab, _) in list(NEIGH.items()) + [("traffic", ("Log traffic, 2006", 1))]:
        col = "traffic" if v == "traffic" else f"x_{v}"
        a, b = d.loc[d[outcome] == 1, col], d.loc[d[outcome] == 0, col]
        rows.append({"outcome": outcome, "variable": lab, "unit": UNIT.get(v, "log ADT"),
                     "mean_removed": a.mean(), "mean_kept": b.mean(), "gap": a.mean() - b.mean(),
                     "std_diff": (a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2),
                     "mannwhitney_p": mannwhitneyu(a, b).pvalue,
                     "removed": len(a), "kept": len(b)})
A = pd.DataFrame(rows)
A.to_csv(os.path.join(TABLES, "7e_removals_gaps.csv"), index=False)

print("\nA. RAW GAPS: cameras removed for low crashes minus cameras kept")
for _, x in A[A.outcome == "removed_lowcrash"].iterrows():
    print(f"  {x.variable:<28} removed {x.mean_removed:6.2f}  kept {x.mean_kept:6.2f}"
          f"  std diff {x.std_diff:+.2f}  Mann-Whitney p={x.mannwhitney_p:.3f}")


# ================================================================ B  models
rows = []
for outcome, d in (("removed_lowcrash", main), ("removed_any", c)):
    for v, (lab, _) in NEIGH.items():
        lg = removal_logit(d, outcome, [f"x_{v}"], f"x_{v}")
        fe = removal_lpm_fe(d, outcome, f"x_{v}")
        rows.append({"outcome": outcome, "variable": lab, "unit": UNIT[v],
                     **{f"logit_{k}": lg[k] for k in ("estimate", "lo", "hi", "p", "n", "removed")},
                     **{f"wardfe_{k}": fe[k] for k in ("estimate", "lo", "hi", "p")}})
B = pd.DataFrame(rows)
for m in ("logit", "wardfe"):
    B[f"{m}_p_holm"] = B.groupby("outcome")[f"{m}_p"].transform(
        lambda p: multipletests(p, method="holm")[1])
B.to_csv(os.path.join(TABLES, "7e_removals_models.csv"), index=False)

print("\nB. MODELS: change in P(removed), pp per unit, at equal traffic and road type")
for outcome in ("removed_lowcrash", "removed_any"):
    print(f"  {outcome}")
    print(f"    {'':<28} {'logit, ward clusters (main)':<34} {'Holm p':>6}   {'ward FE (LPM)':<34}")
    for _, x in B[B.outcome == outcome].iterrows():
        print(f"    {x.variable:<28} {x.logit_estimate:+.2f} [{x.logit_lo:+.2f},{x.logit_hi:+.2f}] "
              f"p={x.logit_p:.3f}   {x.logit_p_holm:6.3f}   {x.wardfe_estimate:+.2f} "
              f"[{x.wardfe_lo:+.2f},{x.wardfe_hi:+.2f}] p={x.wardfe_p:.3f}")


# ================================================================ C  politics
al = pd.read_csv(os.path.join(DATA, "council_data", "alderman_agreement_panel_2003_2017.csv"))
al = al.loc[al.council_term == "2011-2015", ["ward", "pct_agree_mayor"]]
al = al.rename(columns={"ward": FE, "pct_agree_mayor": "agree_2011_15"})


def with_alignment(d):
    d = d.merge(al, on=FE, how="left")
    assert d["agree_2011_15"].notna().all(), "a camera ward has no alignment score"
    d["x_agree"] = d["agree_2011_15"] / 10                 # per 10 points of agreement
    return d


crow = []


def add(label, m):
    crow.append({"test": label, **m, "unit": "pp per 10 pts"})


add("Alignment (2011-15) -> removed for low crashes",
    removal_logit(with_alignment(main), "removed_lowcrash", ["x_agree"], "x_agree"))
add("Alignment (2011-15), with median income in the model",
    removal_logit(with_alignment(main), "removed_lowcrash", ["x_agree", "x_median_income"], "x_agree"))
add("Alignment (2011-15), without the downtown wards 42 and 2",
    removal_logit(with_alignment(main[~main[FE].isin(DOWNTOWN)]), "removed_lowcrash",
                  ["x_agree"], "x_agree"))
add("Alignment (2011-15) -> March 2015 wave only",
    removal_logit(with_alignment(mar), "removed_mar2015", ["x_agree"], "x_agree"))
add("Alignment (2011-15) -> any removal",
    removal_logit(with_alignment(c), "removed_any", ["x_agree"], "x_agree"))
C = pd.DataFrame(crow)
C.to_csv(os.path.join(TABLES, "7e_removals_alignment.csv"), index=False)

print(f"\nC. ALDERMAN ALIGNMENT with Mayor Emanuel, 2011-15 (median {al.agree_2011_15.median():.0f}%, "
      f"range {al.agree_2011_15.min():.0f}% to {al.agree_2011_15.max():.0f}%)")
for _, x in C.iterrows():
    print(f"  {x.test:<58} {ci(x)}  ({x.removed} removed, {x.wards} wards)")


# ================================================================ D  install dates
IG_RELOCATED = {                     # IG audit 2013, Sec. II.E: initial installation date
    "fullerton|kedzie": 2006,        # 2/1/2006, moved to Laramie & Madison
    "roosevelt|state": 2006,         # 2/28/2006, moved to Kostner & Division
    "kingsbury|ontario": 2007,       # 3/7/2007, moved to Belmont & Kedzie, California & Diversey
    "irving park|western": 2007,     # 10/31/2007, moved to Central & Addison
    "ashland|roosevelt": 2008,       # 1/27/2008, moved to Kedzie & 26th
}
IG_BEFORE_2008, IG_FROM_2008 = 67, 130
REMOVED = ["January 2014 wave", "March 2015 wave", "2017 wave"]

# Northwestern commissioning year for each removed site, joined on CDOT's name
nw = pd.read_csv(os.path.join(DATA, "code", "nw_install_dates.csv"))
nw["nw_year"] = pd.to_datetime(nw["nw_com_date"]).dt.year
ids = gpd.read_file(os.path.join(WORK, "cameras.gpkg"), ignore_geometry=True)
ids = ids.loc[ids.removed == 1, ["intersection_id", "match_key"]].merge(nw, on="match_key")
NW_YEAR = ids.set_index("intersection_id")["nw_year"]

cam = t[t.camera == 1]
rel = cam.removal_wave == "relocated elsewhere"
assert set(cam.loc[rel, "streets"]) == set(IG_RELOCATED), "relocated sites do not match the audit"
removed = cam[cam.go_live_year.isna() & cam.removal_wave.isin(REMOVED)]
nw_dated = removed.intersection_id.isin(NW_YEAR.index)
known_early = int((cam.go_live_year < 2008).sum()) + sum(y < 2008 for y in IG_RELOCATED.values())
early_left = IG_BEFORE_2008 - known_early
low_removed = int(cam.removal_wave.isin(LOWCRASH).sum())
yrs = NW_YEAR.reindex(removed.intersection_id[nw_dated])
print(f"\nD. INSTALL DATES: {int(cam.go_live_year.notna().sum())} sites dated from the portal, "
      f"{int(rel.sum())} relocated sites from the IG audit, {int(nw_dated.sum())} of {len(removed)} "
      f"removed sites from the Northwestern study (all {yrs.min()}-{yrs.max()}); "
      f"{int((~nw_dated).sum())} still undated")
print(f"  IG audit: {IG_BEFORE_2008} intersections installed before 2008, {known_early} already dated, "
      f"so at most about {early_left} of the {int((~nw_dated).sum())} undated sites are pre-2008")
print(f"  Removed for low crashes: at most {early_left} of {IG_BEFORE_2008} pre-2008 sites "
      f"({early_left / IG_BEFORE_2008:.0%}) against at least {low_removed - early_left} of "
      f"{IG_FROM_2008} sites installed from 2008 ({(low_removed - early_left) / IG_FROM_2008:.0%})")

SCENARIOS = ("dropped (06c, Milestone 2)", "real dates, rest dropped",
             "real dates, rest in 2007-11 (IG count)", "real dates, rest in 2004-06 (worst case)")


def dated_table(scenario):
    u = t.copy()
    if scenario == SCENARIOS[0]:
        return u
    r = u.removal_wave == "relocated elsewhere"
    u.loc[r, "go_live_year"] = u.loc[r, "streets"].map(IG_RELOCATED)
    n = u.intersection_id.isin(NW_YEAR.index) & (u.camera == 1) & u.go_live_year.isna()
    u.loc[n, "go_live_year"] = u.loc[n, "intersection_id"].map(NW_YEAR)
    rest = (u.camera == 1) & u.go_live_year.isna() & u.removal_wave.isin(REMOVED)
    if scenario == SCENARIOS[2]:
        u.loc[rest, "go_live_year"] = 2009
    if scenario == SCENARIOS[3]:
        u.loc[rest, "go_live_year"] = 2005
    return u


rows = []
for scenario in SCENARIOS:
    u = dated_table(scenario)
    dated = (u.camera == 1) & u.go_live_year.notna()
    for wave, (a, b) in {"2004-06": (2004, 2006), "2007-11": (2007, 2011)}.items():
        sw, ctrl = common_support(sample(u[(u.camera == 0) | (dated & u.go_live_year.between(a, b))]))
        for v, (lab, _) in NEIGH.items():
            m2 = logit_ame(sw, v, ctrl)                            # 06c spec
            mn = main_ame(sw, v, controls=ctrl)                    # main model: ward FE
            rows.append({"scenario": scenario, "wave": wave, "variable": lab, "unit": UNIT[v],
                         "cameras": int(sw.camera.sum()),
                         "m2_estimate": m2["ame_pp"], "m2_lo": m2["lo"], "m2_hi": m2["hi"], "m2_p": m2["p"],
                         "main_estimate": mn["ame_pp"], "main_lo": mn["lo"], "main_hi": mn["hi"],
                         "main_p": mn["p"], "main_wards": mn["n_groups"]})
D = pd.DataFrame(rows)
D.to_csv(os.path.join(TABLES, "7e_install_dates.csv"), index=False)

print("  Wave models, pp per unit: 06c spec (community-area clusters) | main model (ward FE)")
for (scenario, wave), g in D.groupby(["scenario", "wave"], sort=False):
    print(f"  {scenario:<42} {wave}  {g.cameras.iloc[0]:>3} cameras")
    for _, x in g[g.variable.isin(["Median household income", "% Hispanic"])].iterrows():
        mtxt = (f"{x.main_estimate:+.2f} p={x.main_p:.3f}" if pd.notna(x.main_p)
                else "not estimable (too few cameras per ward)")
        print(f"    {x.variable:<26} {x.m2_estimate:+.2f} p={x.m2_p:.3f}   |   {mtxt}")


# ================================================================ paper tables
# The two tables in the Results section, in the units the paper uses.
gpk = gpd.read_file(os.path.join(WORK, "cameras.gpkg"), ignore_geometry=True)
rem = gpk[gpk.removed == 1]
n_low = int(rem.removal_wave.isin(LOWCRASH).sum())
steps = pd.DataFrame([
    ("All camera intersections that lost their cameras", len(rem)),
    ("Minus: cameras moved in 2017 under a new safety rule", -int((rem.removal_wave == "2017 wave").sum())),
    ("Minus: cameras moved to other intersections before 2014",
     -int((rem.removal_wave == "relocated elsewhere").sum())),
    ("Removed because of low crash counts", n_low),
    ("Minus: no traffic count nearby", -(n_low - int(main.removed_lowcrash.sum()))),
    ("Used in this test", int(main.removed_lowcrash.sum())),
], columns=["step", "intersections"])
assert steps.intersections.iloc[0] + steps.intersections.iloc[1:3].sum() == n_low
steps.to_csv(os.path.join(TABLES, "7e_paper_table_removals_steps.csv"), index=False)

SHOW = {"pct_poverty": ("Share in poverty", "pct"), "median_income": ("Median household income", "usd"),
        "pct_black": ("Share Black", "pct"), "pct_hispanic": ("Share Hispanic", "pct"),
        "pct_no_car": ("Share of households without a car", "pct")}
rows = []
for v, (lab, kind) in SHOW.items():
    g = A[(A.outcome == "removed_lowcrash") & (A.variable == NEIGH[v][0])].iloc[0]
    m = B[(B.outcome == "removed_lowcrash") & (B.variable == NEIGH[v][0])].iloc[0]
    fmt = (lambda x: f"${x * 1e4:,.0f}") if kind == "usd" else (lambda x: f"{x * 10:.0f}%")
    rows.append({"measure": lab, "around_removed": fmt(g.mean_removed), "around_kept": fmt(g.mean_kept),
                 "difference_pp_equal_traffic": round(m.logit_estimate, 2), "p": round(m.logit_p, 2),
                 "made_a_difference": "Yes" if m.logit_p < 0.05 else "No"})
T4 = pd.DataFrame(rows)
T4.to_csv(os.path.join(TABLES, "7e_paper_table_removals_neighborhoods.csv"), index=False)
print("\nPAPER TABLES")
print(steps.to_string(index=False))
print(T4.to_string(index=False))


# ================================================================ figure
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


F = B[B.outcome == "removed_lowcrash"].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(7.8, 3.6))
y = np.arange(len(F))[::-1]
for off, (pre, color, lab) in zip((0.12, -0.12), (("logit", BLUE, "logit, ward clusters (main)"),
                                                   ("wardfe", GREY, "ward fixed effects (check)"))):
    est = F[f"{pre}_estimate"]
    ax.errorbar(est, y + off, xerr=[est - F[f"{pre}_lo"], F[f"{pre}_hi"] - est], fmt="o",
                color=color, ecolor=color, elinewidth=2, capsize=0, markersize=5, label=lab)
ax.axvline(0, color=MUTED, linewidth=0.8)
ax.set_yticks(y, [f"{v} ({u})" for v, u in zip(F.variable, F.unit)])
ax.set_xlabel("Change in probability a camera was removed for low crashes (percentage points), "
              "95% CI, errors clustered by ward", fontsize=8)
tidy(ax)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2, fontsize=7.5)
ax.set_title(f"Removal for too few crashes ({int(F.logit_removed[0])} of "
             f"{int(F.logit_n[0])} camera corners): no clear difference by neighborhood", loc="left", fontsize=10.5)
fig.tight_layout()
fig.savefig(os.path.join(FIGURES, "7e_removals.png"), dpi=200, bbox_inches="tight")
plt.close(fig)
print("\nWrote tables/7e_removals_gaps.csv, tables/7e_removals_models.csv, "
      "tables/7e_removals_alignment.csv, tables/7e_install_dates.csv, "
      "tables/7e_paper_table_removals_*.csv, figures/7e_removals.png")
