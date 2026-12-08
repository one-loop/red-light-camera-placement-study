# Chicago camera placement · Milestone 3 implementation plan

The team will carry its Milestone 2 traffic-based comparison through to a submission-ready Science-format PDF. Preserve the original estimates and methods as the baseline. Use the ward model already developed by Saad and a small set of targeted checks to answer the professor’s feedback.

## In scope

- Preserve the M2 traffic-decile × both-major-road stratification, camera-site weighting, citywide regression, and timing analysis. Add a balance table and assess whether a ward-and-lane match has enough comparable sites.

- Test the expressway-access hypothesis using the existing road network. Treat ramp proximity as a proxy for a possible commuter route.

- Reproduce the five sensitivity estimates quoted in the ward Results draft and save their full specifications and results.

- Prepare a variable dictionary and full regression tables, including the controls.

- Write statistical Methods alongside Salem’s Data section. Assemble the team’s sections in the Science template and verify the final PDF meets the 2,000-word minimum.

## Proposed implementation order

1. **Reproduce the published comparisons.** Run the existing M2 analyses and Saad’s ward model against the saved outputs. The ward plotting step currently requests a missing CSV. Point it to the boundary input already used by `pipeline/04_census.py`, verify ward codes and geometry, and run through map generation. Describe the known sample flow once: 201 historical sites, 195 eligible (four later installations and two unclear), and 184 with usable traffic. Of the 2,425 intersections in M2, 73 belong to two wards with no cameras. The within-ward model uses 2,352 intersections and all 184 camera sites. Retain traffic exposure and area-weighted Census measures throughout.

2. **Assess what the lane tags measure.** The November 2026 cached map has lane tags on 17,877 of 82,479 directed edges (21.7%). Estimate coverage on eligible major streets and at camera and comparison intersections by ward. Define a reproducible street-level lane summary, accounting for two-way totals, one-way carriageways, and duplicate directed edges. Preserve missing values. Document the time gap from the rollout and possible road redesigns.

3. **Keep the M2 matching result and add a lane check.** Start with the original 10 traffic bands crossed with both-major status. Show weighted before/after balance and counts. For the main lane check, run Saad’s ward model on the original sample, on lane-complete sites, and on those same sites with lane count added. This distinguishes sample loss from adjustment. As a secondary check, propose exact 2003 ward and both-major status, traffic tertiles and two lane bands with a cut point defined from road geometry before examining outcomes. Freeze the rule and a minimum matched share, with all 184 cameras as the denominator, before fitting. Report both lane completeness and matched retention. If support is poor, report the balance and losses and limit interpretation. Preserve M2 stratified weighting and its 1,000 whole-community-area bootstrap draws. Report income and Hispanic share first, followed by poverty, Black share and no-car share.

4. **Test one expressway-access hypothesis.** If cameras favored routes feeding expressways and wards with higher Hispanic share had better ramp access, adjusting for that access should reduce the estimated between-ward Hispanic association. Reuse the cached `motorway_link` tags and existing ramp identification; verify surface-street connection points and fix distance units before fitting. Check the two premises directly. Compare Saad’s existing within/between decomposition with and without ramp access on the same observations, separating ward-average access from within-ward distance. Report the change and its uncertainty. Show within-ward income alongside Hispanic share and put all five measures in the table. Interpret the results as associations with mapped road access; individual journeys and historical traffic purpose are unobserved.

5. **Reproduce all five quoted ward checks.** Add a reproducible sensitivity loop around the existing ward estimator, with its traffic and road controls and ward-clustered errors. Vary one choice at a time: ACS 2005–09, half-mile buffers, stricter road class, two major roads, and traffic counts within 200 m. Recheck eligible wards in each subset. Save one table with variant, measure, units, intersections, cameras, wards, estimate, interval and p-value. Put income and Hispanic share first and include all five measures. Compare with the draft, investigate discrepancies, and update the prose from the verified table. Highlight two major roads as the response to the historical-signal concern.

6. **Export paper tables and limit the number of headline tests.** Use the ward income result as the main placement finding. Identify the lane-adjusted ward comparison and the change in the between-ward Hispanic association as the leading checks for their respective questions. Label the other estimates as sensitivities. For joint claims across five measures, define the family in advance and reuse Mohamed’s Holm procedure where applicable. Include a dictionary with sources, dates, units, missingness and coding. Verify the ward layer’s effective dates from its source metadata and use one description throughout. Export coefficients, intervals and p-values for all substantive predictors and controls, including traffic spline terms, road class and leg count. Distinguish coefficients from marginal effects and explain terms that are constant in restricted samples.

7. **Finish the missing sections and credit all four authors.** Daniar writes statistical Methods and the new checks, using Salem’s Data and supplement. Saad and Mohamed tighten the existing Introduction and align its closing paragraph with verified results. Mohamed finishes the Abstract and Discussion. Merge and deduplicate references; obtain a factual contribution statement from each author, using Salem’s existing statement as the starting point for his entry. Confirm the handoffs against the actual manuscript.

8. **Assemble and inspect the final paper.** Combine the Abstract, Introduction and literature review, Results, Discussion, Methods, references, contributions, and supplement in the Science template. Check sample definitions, citations, figure and table references, legibility and page breaks. Verify the 2,000-word minimum on the assembled paper. Deliver the PDF and its editable source.

## Open questions

Before fitting the optional ward-and-lane match, choose its minimum acceptable share of the 184 cameras and document the lane-band cut point after the coverage audit. These choices govern interpretation of the secondary check. The original M2 comparison remains reportable regardless of matched retention.
