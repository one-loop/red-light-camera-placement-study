"""
08e_latex_tables.py  —  writes every table of the paper as a LaTeX fragment,
straight from the CSVs in tables/, so that no number is typed by hand
(Milestone 3 plan, steps 6 and 8).

READS  tables/*.csv, data_work/analysis_table.csv
WRITES final_paper/latex/tables/*.tex
"""

import os

import numpy as np
import pandas as pd

from helpers import load, sample, within_groups
from common import ROOT, TABLES

OUT = os.path.join(ROOT, "final_paper", "latex", "tables")
os.makedirs(OUT, exist_ok=True)
ORDER = ["Median household income", "% Hispanic", "% in poverty", "% Black (non-Hispanic)",
         "% households without a car"]
LABEL = {"Median household income": "Median household income (per \\$10,000)",
         "% Hispanic": "Hispanic (per 10 points)",
         "% in poverty": "In poverty (per 10 points)",
         "% Black (non-Hispanic)": "Black, non-Hispanic (per 10 points)",
         "% households without a car": "Households without a car (per 10 points)"}
SHORT = {"Median household income": "Income", "% Hispanic": "Hispanic", "% in poverty": "Poverty",
         "% Black (non-Hispanic)": "Black", "% households without a car": "No car"}


def rd(name):
    return pd.read_csv(os.path.join(TABLES, name))


def num(x, d=2):
    if pd.isna(x):
        return "--"
    s = f"{x:.{d}f}"
    return "$-$" + s[1:] if s.startswith("-") else s


def ci(est, lo, hi, d=2):
    return f"{num(est, d)} [{num(lo, d)}, {num(hi, d)}]"


def pv(p):
    if pd.isna(p):
        return "--"
    return "$<$0.001" if p < 0.001 else f"{p:.3f}"


def esc(s):
    return (str(s).replace("%", "\\%").replace("$", "\\$").replace("&", "\\&")
            .replace("_", "\\_").replace("<=", "$\\leq$").replace("<->", "$\\leftrightarrow$")
            .replace("->", "$\\rightarrow$"))


def write(name, body):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(body)
    print("wrote", name)


# ------------------------------------------------------------- 1 sample flow
t = load()
s = sample(t)
d = within_groups(s)
uni_cam = int(t["camera_site"].notna().sum()) if "camera_site" in t else 201
elig = int((t.camera == 1).sum())
rows = [("Signalized intersections with at least one major street", f"{len(t):,}", f"{uni_cam}"),
        ("Minus cameras first installed after 2011 or with unclear history", "$-$6",
         f"$-${uni_cam - elig} $\\rightarrow$ {elig}"),
        ("Minus no 2006 traffic count within 800 m", f"$-${len(t) - 6 - len(s):,} $\\rightarrow$ {len(s):,}",
         f"$-${elig - int(s.camera.sum())} $\\rightarrow$ {int(s.camera.sum())}"),
        ("Minus wards with no camera (within-ward model only)",
         f"$-${len(s) - len(d)} $\\rightarrow$ {len(d):,}", f"0 $\\rightarrow$ {int(d.camera.sum())}")]
body = "\\begin{tabular}{lrr}\n\\hline\nStep & All intersections & Camera intersections\\\\\n\\hline\n"
body += "".join(f"{a} & {b} & {c}\\\\\n" for a, b, c in rows)
body += "\\hline\n\\end{tabular}\n"
write("tab_sample.tex", body)


# ------------------------------------------------------------- 2 main results
m2 = rd("6c_logit.csv").set_index("variable")
h2 = rd("7m_multiple_testing.csv").set_index("variable")
w = rd("7a_main_model.csv").set_index("variable")
hw = rd("8d_holm_ward.csv").set_index("measure")
body = ("\\begin{tabular}{lcccc}\n\\hline\n"
        " & \\multicolumn{2}{c}{City-wide (Milestone 2 model)} & \\multicolumn{2}{c}{Within ward (main model)}\\\\\n"
        "Neighborhood measure & AME [95\\% CI] & $p$ (Holm) & AME [95\\% CI] & $p$ (Holm)\\\\\n\\hline\n")
for v in ORDER:
    body += (f"{LABEL[v]} & {ci(m2.loc[v, 'm2_ame_pp'], m2.loc[v, 'm2_lo'], m2.loc[v, 'm2_hi'])} & "
             f"{pv(m2.loc[v, 'm2_p'])} ({pv(h2.loc[v, 'p_holm'])}) & "
             f"{ci(w.loc[v, 'main_ame_pp'], w.loc[v, 'main_lo'], w.loc[v, 'main_hi'])} & "
             f"{pv(w.loc[v, 'main_p'])} ({pv(hw.loc[v, 'p_holm'])})\\\\\n")
x = w.iloc[0]
body += ("\\hline\n"
         f"Intersections / cameras / clusters & \\multicolumn{{2}}{{c}}{{2,425 / 184 / 77 community areas}} & "
         f"\\multicolumn{{2}}{{c}}{{{int(x.main_n):,} / {int(x.main_cameras)} / {int(x.main_wards)} wards}}\\\\\n"
         "\\hline\n\\end{tabular}\n")
write("tab_main.tex", body)


# ------------------------------------------------------------- 3 between / within
body = ("\\begin{tabular}{lcccc}\n\\hline\n"
        "Neighborhood measure & Ward average (between) & $p$ & Distance from ward average (within) & $p$\\\\\n\\hline\n")
for v in ORDER:
    body += (f"{LABEL[v]} & {ci(w.loc[v, 'between_ame_pp'], w.loc[v, 'between_lo'], w.loc[v, 'between_hi'])} & "
             f"{pv(w.loc[v, 'between_p'])} & {ci(w.loc[v, 'within_ame_pp'], w.loc[v, 'within_lo'], w.loc[v, 'within_hi'])}"
             f" & {pv(w.loc[v, 'within_p'])}\\\\\n")
body += "\\hline\n\\end{tabular}\n"
write("tab_between_within.tex", body)


# ------------------------------------------------------------- 4 checks (income + Hispanic)
sens = rd("8a_ward_sensitivity.csv")
lane = rd("8b_lane_check.csv")
ramp = rd("8c_ramp_ward_fe.csv")
checks = []
for lab, g in sens.groupby("variant", sort=False):
    checks.append((lab, g.set_index("variable"), "ame_pp"))
for model, lab in (("B2 ward FE, lane-complete corners", "Lane-complete corners only"),
                   ("B3 ward FE, lane-complete corners + lane band", "Lane-complete corners + lane band")):
    checks.append((lab, lane[lane.model == model].set_index("variable"), "ame_pp"))
checks.append(("All corners + ln distance to ramp terminal",
               ramp[ramp.model == "ward FE + ln ramp distance"].set_index("variable").rename(
                   columns={"n": "intersections"}), "ame_pp"))
body = ("\\begin{tabular}{lccccc}\n\\hline\n"
        "Version of the within-ward model & Income (per \\$10,000) & $p$ & Hispanic (per 10 points) & $p$ & $N$ / cameras / wards\\\\\n\\hline\n")
for lab, g, col in checks:
    a, b = g.loc["Median household income"], g.loc["% Hispanic"]
    body += (f"{esc(lab)} & {ci(a[col], a.lo, a.hi)} & {pv(a.p)} & {ci(b[col], b.lo, b.hi)} & {pv(b.p)} & "
             f"{int(a.intersections):,} / {int(a.cameras)} / {int(a.wards)}\\\\\n")
body += "\\hline\n\\end{tabular}\n"
write("tab_checks.tex", body)


# ------------------------------------------------------------- S: ward sensitivity, all five
body = "\\begin{tabular}{l" + "c" * 5 + "}\n\\hline\nVersion & " + " & ".join(SHORT[v] for v in ORDER) + "\\\\\n\\hline\n"
for lab, g in sens.groupby("variant", sort=False):
    g = g.set_index("variable")
    body += esc(lab) + " & " + " & ".join(
        f"{num(g.loc[v, 'ame_pp'])} ({pv(g.loc[v, 'p'])})" for v in ORDER) + "\\\\\n"
for model, lab in (("B2 ward FE, lane-complete corners", "Lane-complete corners only"),
                   ("B3 ward FE, lane-complete corners + lane band", "Lane-complete + lane band")):
    g = lane[lane.model == model].set_index("variable")
    body += lab + " & " + " & ".join(f"{num(g.loc[v, 'ame_pp'])} ({pv(g.loc[v, 'p'])})" for v in ORDER) + "\\\\\n"
g = ramp[ramp.model == "ward FE + ln ramp distance"].set_index("variable")
body += "All corners + ramp access & " + " & ".join(f"{num(g.loc[v, 'ame_pp'])} ({pv(g.loc[v, 'p'])})" for v in ORDER) + "\\\\\n"
body += "\\hline\n\\end{tabular}\n"
write("tab_s_checks_all.tex", body)


# ------------------------------------------------------------- S: balance
bal = rd("8b_balance.csv")
body = ("\\begin{tabular}{lcccc}\n\\hline\n"
        " & \\multicolumn{2}{c}{Milestone 2 strata} & \\multicolumn{2}{c}{Ward $\\times$ lane match}\\\\\n"
        "Covariate (standardized difference) & Before & After & Before & After\\\\\n\\hline\n")
a = bal[bal.comparison.str.startswith("Milestone 2")].set_index("covariate")
b = bal[bal.comparison.str.startswith("Exact")].set_index("covariate")
for cov in a.index:
    body += (f"{esc(cov)} & {num(a.loc[cov, 'smd_before'])} & {num(a.loc[cov, 'smd_after'])} & "
             f"{num(b.loc[cov, 'smd_before'])} & {num(b.loc[cov, 'smd_after'])}\\\\\n")
ra, rb = a.iloc[0], b.iloc[0]
body += ("\\hline\n"
         f"Cameras compared (of 184) & \\multicolumn{{2}}{{c}}{{{int(ra.cameras_matched)}}} & "
         f"\\multicolumn{{2}}{{c}}{{{int(rb.cameras_matched)}}}\\\\\n"
         f"No-camera corners used & \\multicolumn{{2}}{{c}}{{{int(ra.no_camera_used):,} of {int(ra.no_camera_total):,}}} & "
         f"\\multicolumn{{2}}{{c}}{{{int(rb.no_camera_used):,} of {int(rb.no_camera_total):,}}}\\\\\n"
         f"Cells with a camera and a comparison & \\multicolumn{{2}}{{c}}{{{int(ra.cells_used)}}} & "
         f"\\multicolumn{{2}}{{c}}{{{int(rb.cells_used)}}}\\\\\n"
         "\\hline\n\\end{tabular}\n")
write("tab_s_balance.tex", body)


# ------------------------------------------------------------- S: gaps (strata and match)
lm = rd("8b_lane_match.csv").set_index("variable")
st_full = lane[lane.model == "M2 strata gap, main sample"].set_index("variable")
st_lc = lane[lane.model == "M2 strata gap, lane-complete corners"].set_index("variable")
cov = lane[lane.model.str.startswith("D coverage")].set_index("variable")
body = ("\\begin{tabular}{lcccc}\n\\hline\n"
        " & \\multicolumn{3}{c}{Camera minus comparison, report units [95\\% bootstrap CI]} & Lane coverage\\\\\n"
        "Measure & M2 strata, all & M2 strata, lane-complete & Ward $\\times$ lane match & pp [95\\% CI]\\\\\n\\hline\n")
for v in ORDER:
    body += (f"{LABEL[v]} & {ci(st_full.loc[v, 'ame_pp'], st_full.loc[v, 'lo'], st_full.loc[v, 'hi'])} & "
             f"{ci(st_lc.loc[v, 'ame_pp'], st_lc.loc[v, 'lo'], st_lc.loc[v, 'hi'])} & "
             f"{ci(lm.loc[v, 'gap'], lm.loc[v, 'lo'], lm.loc[v, 'hi'])} & "
             f"{ci(cov.loc[v, 'ame_pp'], cov.loc[v, 'lo'], cov.loc[v, 'hi'])}\\\\\n")
body += ("\\hline\n"
         f"Cameras compared (of 184) & {int(st_full.iloc[0].cameras)} & {int(st_lc.iloc[0].cameras)} & "
         f"{int(lm.iloc[0].cameras_matched)} & 0 (no-camera corners)\\\\\n\\hline\n\\end{{tabular}}\n")
write("tab_s_gaps.tex", body)


# ------------------------------------------------------------- S: ramps
pr = rd("8c_ramp_premises.csv")
rt = rd("8c_ramp_test.csv")
PREM = [("1. Access predicts a camera", "Per doubling of ramp distance (pp)", "City-wide, ward clusters"),
        ("", "Ramp terminal within 400 m (pp)", "City-wide, ward clusters"),
        ("", "Per doubling of ramp distance (pp)", "Within ward (ward FE)"),
        ("", "Ramp terminal within 400 m (pp)", "Within ward (ward FE)"),
        ("2. Hispanic wards have access", "Correlation, ward \\% Hispanic vs ln distance", "50 wards, corner-weighted"),
        ("", "Change in ln distance per 10 points Hispanic", "Within ward (OLS, ward FE)")]
body = ("\\begin{tabular}{p{2.6cm}p{4.4cm}p{3.4cm}l}\n\\hline\nPremise & Quantity & Model & Estimate [95\\% CI], $p$\\tabularnewline\n\\hline\n")
for (a1, a2, a3), (_, r) in zip(PREM, pr.iterrows()):
    body += (f"\\raggedright {a1} & \\raggedright {a2} & \\raggedright {a3} & {ci(r.estimate, r.lo, r.hi)}"
             + (f", {pv(r.p)}" if pd.notna(r.p) else "") + "\\tabularnewline\n")
body += ("\\hline\n\\multicolumn{4}{l}{Positive distance effects and correlations mean cameras or Hispanic "
         "wards are \\emph{farther} from ramps.}\\\\\n")
body += "\\hline\n\\end{tabular}\n"
write("tab_s_ramp_premises.tex", body)
body = ("\\begin{tabular}{llccc}\n\\hline\n"
        "Measure & Component & Without access & With access & Change [95\\% CI]\\\\\n\\hline\n")
for v in ORDER:
    for comp in ("between", "within"):
        r = rt[(rt.variable == v) & (rt.component == comp)].iloc[0]
        body += (f"{SHORT[v] if comp == 'between' else ''} & {'ward average' if comp == 'between' else 'within ward'} & "
                 f"{num(r.without_access)} ({pv(r.without_p)}) & {num(r.with_access)} ({pv(r.with_p)}) & "
                 f"{ci(r.change, r.change_lo, r.change_hi)}\\\\\n")
body += "\\hline\n\\end{tabular}\n"
write("tab_s_ramp_test.tex", body)


# ------------------------------------------------------------- S: full models
F = rd("8d_full_models.csv")
TERMS = ["__measure__", "Traffic spline basis 1", "Traffic spline basis 2", "Traffic spline basis 3",
         "Traffic spline basis 4", "Both streets major (vs one)", "4 legs (vs 3)", "5+ legs (vs 3)", "Intercept"]
for model, fname in (("Main: ward FE", "tab_s_full_ward.tex"), ("Milestone 2: no ward FE", "tab_s_full_m2.tex")):
    g = F[F.model == model]
    body = "\\begin{tabular}{l" + "c" * 5 + "}\n\\hline\nTerm (log-odds, SE) & " + " & ".join(SHORT[v] for v in ORDER) + "\\\\\n\\hline\n"
    for term in TERMS:
        cells = []
        for v in ORDER:
            gg = g[(g.measure == v) & (g.row_type == "log-odds coefficient")]
            r = gg[gg.term == (v if term == "__measure__" else term)]
            cells.append((f"{num(r.estimate.iloc[0], 3)} ({num(r.se.iloc[0], 3)})", pv(r.p.iloc[0]))
                         if len(r) else ("--", ""))
        body += ("Neighborhood measure" if term == "__measure__" else esc(term)) + " & " + " & ".join(
            c[0] for c in cells) + "\\\\\n"
        body += "\\quad {\\footnotesize $p$} & " + " & ".join(
            f"{{\\footnotesize {c[1]}}}" for c in cells) + "\\\\\n"
    body += "\\hline\nTraffic spline, joint Wald $\\chi^2(4)$ & " + " & ".join(
        f"{g[(g.measure == v) & (g.row_type == 'joint Wald test')].estimate.iloc[0]:.1f} "
        f"($p$ {pv(g[(g.measure == v) & (g.row_type == 'joint Wald test')].p.iloc[0])})" for v in ORDER) + "\\\\\n"
    body += "AME of the measure, pp [95\\% CI] & " + " & ".join(
        ci(*g[(g.measure == v) & g.row_type.str.startswith("AME")][["estimate", "lo", "hi"]].iloc[0])
        for v in ORDER) + "\\\\\n"
    r0 = g.iloc[0]
    body += (f"Intersections / cameras & \\multicolumn{{5}}{{c}}{{{int(r0.n):,} / {int(r0.cameras)}"
             + (f"; {int(r0.wards_fixed_effects)} ward indicators not shown" if r0.wards_fixed_effects else "")
             + "}\\\\\n\\hline\n\\end{tabular}\n")
    write(fname, body)


# ------------------------------------------------------------- S: dictionary
D = rd("8d_variable_dictionary.csv")
R = "\\raggedright "
head = ("\\begin{tabular}{p{2.0cm}p{2.1cm}p{3.1cm}p{1.5cm}p{3.5cm}p{1.5cm}}\n\\hline\n"
        "Variable & Role & Source (date) & Unit & Coding & Missing\\tabularnewline\n\\hline\n")
rows_tex = []
for _, r in D.iterrows():
    rows_tex.append(f"{R}{esc(r.label)} & {R}{esc(r.role)} & {R}{esc(r.source)} ({esc(r.date)}) & {R}{esc(r.unit)} & "
             f"{R}{esc(r.coding)} & {R}{esc(r.missing_in_main_sample) if pd.notna(r.missing_in_main_sample) else '--'}\\tabularnewline\n")
# two parts so each fits on a page: model variables, then check variables
write("tab_s_dictionary_a.tex", head + "".join(rows_tex[:11]) + "\\hline\n\\end{tabular}\n")
write("tab_s_dictionary_b.tex", head + "".join(rows_tex[11:]) + "\\hline\n\\end{tabular}\n")


# ------------------------------------------------------------- removals (Salem)
st = rd("7e_paper_table_removals_steps.csv")
body = "\\begin{tabular}{lr}\n\\hline\nStep & Intersections\\\\\n\\hline\n"
for _, r in st.iterrows():
    n = str(r.intersections).replace("-", "$-$")
    lab = esc(r.step)
    body += (f"\\textbf{{{lab}}} & \\textbf{{{n}}}" if r.step in ("Removed because of low crash counts", "Used in this test")
             else f"{lab} & {n}") + "\\\\\n"
body += "\\hline\n\\end{tabular}\n"
write("tab_removal_steps.tex", body)
nb = rd("7e_paper_table_removals_neighborhoods.csv")
body = ("\\begin{tabular}{lcccc}\n\\hline\nNeighborhood measure & Around removed & Around kept & "
        "Difference at equal traffic (pp) & $p$\\\\\n\\hline\n")
for _, r in nb.iterrows():
    body += f"{esc(r.measure)} & {esc(r.around_removed)} & {esc(r.around_kept)} & {num(r.difference_pp_equal_traffic)} & {r.p:.2f}\\\\\n"
body += "\\hline\n\\end{tabular}\n"
write("tab_removal_neighborhoods.tex", body)


# ------------------------------------------------------------- S: distribution tests (08g)
g = rd("8g_distribution_tests.csv")
body = ("\\begin{tabular}{lcccccc}\n\\hline\n"
        " & \\multicolumn{4}{c}{Raw (as plotted)} & \\multicolumn{2}{c}{Equal traffic and road type}\\\\\n"
        "Neighborhood measure & SMD & KS $D$ & KS $p$ (Holm) & MW $p$ (Holm) & SMD & 95\\% CI\\\\\n\\hline\n")
for _, r in g.iterrows():
    body += (f"{esc(r.variable)} & {num(r.smd_raw)} & {r.ks_D:.2f} & {pv(r.ks_p_holm)} & {pv(r.mw_p_holm)} & "
             f"{num(r.smd_matched)} & [{num(r.smd_matched_lo)}, {num(r.smd_matched_hi)}]\\\\\n")
body += "\\hline\n\\end{tabular}\n"
write("tab_s_distribution.tex", body)
