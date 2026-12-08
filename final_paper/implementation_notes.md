# Milestone 3: implementation notes

These notes record what was done for each step of `Milestone_3_implementation_plan.md`, the decisions taken along the way, and what each author still needs to do.

**Paper:** [`latex/camera_placement_paper.pdf`](latex/camera_placement_paper.pdf), built from [`latex/camera_placement_paper.tex`](latex/camera_placement_paper.tex). It uses the official Science LaTeX template, renamed as the template requires. The main text runs from the Introduction to the References: about 8,000 words, 6 tables and 5 figures. The supplement adds 1 figure and 7 tables.

## Steps

| Step | Status | Where |
|---|---|---|
| 1 Reproduce | All 22 saved tables reproduce to within 2e-4 relative difference. The 7a figures came out byte-identical. The ward map now reads `data/Wards_20261029.csv` (portal `xt4z-bnwh`, in force May 2003 to May 2015). The two-step sample flow is in the paper's Table 1. | `analysis/07a_wards.py`, `logs/` |
| 2 Lane audit | Lanes are tagged on 21.7% of directed edges. **67% of main-sample corners** have a lane value on every major street: 80% of camera corners against 66% of the others, and 24–100% across wards. The map is a 2026 snapshot. | `pipeline/06_road_features.py`, `tables/8_lane_coverage*.csv` |
| 3 Lane check | B1→B2 shows the effect of sample loss and B2→B3 the effect of adding lanes. The match rules were frozen first: ≥60% of 184 cameras. 118 cameras matched (64%), so the minimum is met. | `analysis/08b_lanes.py`, `tables/8b_*.csv` |
| 4 Expressways | 384 ramp terminals, checked on maps of four interchanges. Both premises fail in the direction the hypothesis needs. | `analysis/08c_ramps.py`, `tables/8c_*.csv`, `figures/8c_ramp_terminals.png` |
| 5 Ward checks | All five income values quoted in `docs/paper/results_wards.md` reproduce exactly. They use the standard controls, dropping a control only when it is constant. | `analysis/08a_ward_sensitivity.py`, `tables/8a_ward_sensitivity.csv` |
| 6 Tables | Full coefficient tables (every term) for both models, Holm across the five measures in the ward model, and the variable dictionary. All paper tables are generated from the CSVs. | `analysis/08d_paper_tables.py`, `analysis/08e_latex_tables.py` |
| Review fixes | Reviewer findings addressed (see below). Traffic and road type are now reported as finite contrasts. The Milestone 2 full table is clustered by community area, with p-values, a joint spline test and three new dictionary rows. | `analysis/08f_traffic_contrasts.py`, `tables/8f_traffic_contrasts.csv`, `08d`, `08e`, `07e` figure title |
| M2 feedback 1 | Distribution tests for all five measures (KS, Mann–Whitney, Holm) plus standardized differences, raw and at equal traffic, with community-area bootstrap CIs. This extends Mohamed's `07m`, which covered two measures. In the paper as Table S8 and one paragraph in Results. | `analysis/08g_distribution_tests.py`, `tables/8g_distribution_tests.csv` |
| 7–8 Writing, assembly | Statistical Methods and the new Results subsections are written. The team's drafts are merged, the references deduplicated into `references.bib`, and the PDF built and checked page by page. | `latex/` |

## Findings the team should know

- **Within-ward income is the result that holds.** It is −1.41 pp per $10k (p = 0.002, Holm 0.009). It keeps its sign and significance with lane-complete corners only (−1.63), with lane band added (−1.81), with ramp access added (−1.41), and in the ward × lane match (−$1,900, CI −$3,900 to −$100). It fails only in the 200 m subset (72 cameras, 36 wards).
- **Lane coverage is selected on Hispanic share.** Within wards, no-camera corners in more Hispanic areas more often lack lane tags (−2.7 pp per 10 points, p = 0.004). As a result, the within-ward Hispanic estimate jumps from +0.29 to +1.08 when the sample is limited to lane-complete corners. The jump comes from the restriction, not from lanes. Do not report the lane-complete Hispanic estimate as a finding.
- **Expressway access works the opposite way to the hypothesis.** Camera corners are slightly farther from ramps at equal traffic, and more Hispanic wards are farther from ramps (r = +0.31). Adding access lowers the between-ward Hispanic estimate from +0.75 to +0.53 (change −0.22, CI −0.57 to +0.03), but through the opposite mechanism to the one hypothesized.
- **New: ACS poverty.** With ACS 2005–09 data, within-ward poverty becomes significant (+1.76, p = 0.002). This is consistent with the income result.
- **Traffic contrasts (review).** The old 19.6 pp (two major streets) and 8.3 pp (doubling traffic) were marginal slopes. As average predicted changes they are 10.7 pp [7.5, 13.8] and 12.2 pp [8.0, 16.3], from the same model with community-area clusters. The paper now calls traffic and road type the *strongest predictors*, not "explaining most of the placement".
- **Removals (review).** The removal result is stated narrowly everywhere: among camera sites there is no clear association between income and later removal for low crash counts (−0.10 pp per $10k, 95% CI −4.62 to +4.42). Historical crash risk at installation remains unknown. The paper no longer says that the removals support the crash-need reading.
- **Distribution tests (M2 feedback 1).** Raw distributions differ for % Hispanic (SMD +0.27) and % without a car (−0.35). Income and % Black differ in shape (KS Holm p = 0.018 and 0.006) but hardly in mean. At equal traffic, only Hispanic (+0.27 [0.04, 0.49]) and no-car (−0.33 [−0.53, −0.09]) stay away from zero.
- **Storyline.** The paper now says plainly why the conclusions center on within-ward income, not the Hispanic gap the M2 feedback suggested (Discussion, second paragraph). It also says that the commuter-route idea was tested as road width and expressway access (Results and Methods).
- **Correction to Salem's Table 1.** The 453 corners dropped before the main sample are 6 excluded camera sites plus 447 corners with no traffic count. The generated Table 1 shows the two steps separately.

## Open items before submission

0. **Deadline.** The course sheet sets the Milestone 3 paper deadline at December 7, 11:59 pm, with 5% of the course grade lost per day late. The M2 regrade request (Mohamed) has to be emailed with the Milestone 3 submission, before the presentation.

1. **Author names.** Only Salem's full name is known. Add surnames for Mohamed, Saad and Daniar in `\author{}` and on the supplement title page.
2. **Discussion.** The plan gives this section to Mohamed. The current text is an assembly draft written from the verified results so that the paper is complete; it is marked in the `.tex` source. Mohamed should revise or replace it.
3. **Author contributions.** These are rewritten from the final-presentation division of work (slide 24), pipeline commit `f345db7` (Daniar) and the Milestone 3 script owners. Each author must confirm their own entry.
4. **Salem, S3 item 3.** Filled in from the locator check: 148 of 149 published intersections located, median 28 m, 147 within 100 m; LaSalle & Kinzie about 500 m off; Cicero & I-55 not located. Salem should confirm the wording.
5. **Introduction, closing paragraph.** One sentence was added saying that the income result survives the five-test correction, road width and expressway access. Saad and Mohamed should check that it reads well.
6. **Table S1 is typed by hand** from Salem's draft (counts by year: 190, 174, 151, 143, 149, 5 relocated). It is not generated from a CSV, so check it against the camera history if that file changes.
7. **Abstract.** It was trimmed to lead with the income result and now fits on page 1. Mohamed should check the new wording.
8. **Tribune low-crash camera list (M2 feedback 7, Salem). Deferred, not dropped.** The literature review promises it as a partial check of the traffic-exposure claim, and no code uses it yet. If the list is obtained, test it like the removals: flag listed camera corners and compare their neighborhoods at equal traffic (the `07e` setup). If it cannot be obtained, say so in the Discussion's limitations.
9. **Bibliography.** Six entries list only the first author plus "and others" (Cohn, Ko, Dahir, Peitzman, Xu, Mahmassani), and some lack page numbers. Their titles and venues are as in Saad's draft. Complete them if a full reference style is wanted.

## Full-paper revision: what changed in each section

The paper was revised into one argument: problem, why it matters, gap, question, approach, findings, meaning. Every number is unchanged. Neutral terms replace the "Milestone" references, and the hedges are cut; limits are stated once, in the Limitations paragraph. Please read your own sections.

**Abstract (Mohamed).** Rewritten to follow the same arc. It leads with the stakes (fines, and safety only where crashes are common), then gives the within-ward income result (Holm p = 0.009), the between-ward Hispanic gap and downtown, alignment, and removals. It ends with "where, not why". It fits on page 1.

**Introduction (Saad).**
- The opening paragraphs are new: who pays (Sutton's late-fee numbers, moved up from related work), why siting decides benefit and burden (Ko, FHWA), and the doubt (IG audit, bribery conviction, the 39 low-crash removals). Then come the gap, the three questions, the approach (replacing "three choices") and the findings with their meaning.
- **New citation:** the bribery conviction is now cited to the U.S. Attorney's press release (`doj2016` in `references.bib`).
- **Cut:** "in 2013 the city kept four cameras slated for removal after community requests". No source was found. Restore it with a citation if you have one.
- **Needs a source:** "community input and aldermanic support" is quoted without a citation.
- **Added:** the speed-camera study measured politics only through voter turnout. This is the premise the closing sentence relies on.
- The second explanation of ward fixed effects ("We test this in two ways") is removed.

**Results (all).**
- Reordered as a storyline: traffic → city-wide gaps (with distribution tests) → the Hispanic gap is weak (Holm, joint model, waves) → the gaps lie between wards and downtown drives them → within-ward income (main model, sensitivity) → road width and expressways → alignment → removals.
- Headings now state findings.
- The within-ward joint model with Hispanic share and no-car share moved into the within-ward section.
- The alignment paragraph states its scope (six weakly aligned wards) in place of "we read this as suggestive".

**Discussion (Mohamed).**
- The storyline paragraph now says "our preliminary analysis".
- Each of the three explanations names the evidence that would test it.
- New paragraph on what the findings mean for siting policy: auditable criteria and per-site crash data.
- Limitations are reordered by how much they affect the central inference, and each names its remedy.
- The closing now says "no clear city-wide gap" instead of "did not put cameras in poorer … neighborhoods".

**Methods.**
- Data (Salem):
  - The definition of a camera intersection now separates the 2003–2018 list from the by-2011 outcome.
  - "Corner" is defined as a synonym for intersection.
  - The 2026-map caveat appears at first use.
  - The 447 intersections with no traffic count are counted where they drop out.
- Statistical analysis: new paragraphs on the distribution tests, the Hispanic checks, and the ward excess-camera and alignment models. The ward model is named the "within-ward (main) model".

**Supplement (Salem).**
- S2 now says "Earlier versions of this analysis" in place of "In Milestone 2".
- Supplementary tables are renumbered by first citation, and the text cites them by label:

  | Table | Contents |
  |---|---|
  | S2 | Distribution tests |
  | S3 | Balance |
  | S4 | All checks |
  | S5 | Cells and lanes |
  | S6 | Ramps |
  | S7 | Dictionary |
  | S8 | Full models |

**Tables.** The generated table labels no longer say "Milestone 2" or "M2". They now say "city-wide model" and "traffic cells" (edited in `08d` and `08e`).

## Compression pass

The main text went from about 7,800 to about 3,100 words (Introduction to Methods; the Abstract is 216). The PDF went from 42 to 32 pages. The argument and every reported number are unchanged.

- **Introduction.** Seven short paragraphs (stakes, why siting matters, the doubt, the gap, the question, the approach, the findings). The four related-work subsections are merged into one "Related work" subsection with four bolded paragraphs. Every citation is kept.
- **Results.** Same storyline order, with each section cut to its key estimates. These now live only in the tables and CSVs, not in the text: odds ratios by wave, the excess-camera correlations, leave-out-ward-42 alone, poverty +1.20 and ACS poverty +1.76, the alignment rank and term checks, the 14 alternative city-wide specifications, and removal alignment p = 0.38.
- **Discussion.** Five paragraphs: answer, explanations with tests, stakes and policy, limitations, closing.
- **Methods.** Data and statistical analysis condensed. The detailed lane and expressway-ramp construction moved verbatim to the new **Supplementary S4**.
- **Removed:** the Software and reproducibility paragraph, "(seed 1)", the script names and commit id in Author contributions, and the sentence about cached OpenStreetMap files. The data-availability statement still lists the data sources and the GitHub code link.

## Rebuild

From the repository root, run the commands in `README_pipeline.md`. The run order is 06 → 08a → 08b → 08c → 08d → 08f → 08g → 08e. Then build the paper with `cd final_paper/latex && tectonic camera_placement_paper.tex`.
