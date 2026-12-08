<!--
Draft: Hispanic gap checks, Abstract and Findings (Mohamed; Milestone 3)
Every number comes from analysis/07m_hispanic_check.py (tables/7m_*.csv)
or the team's tables 6c_logit.csv, 6c_timing.csv and 7a_main_model.csv.
-->

# Milestone 3: Is the Hispanic gap real?

Part of *Who Gets the Camera? Socioeconomic disparities in red light camera placement in Chicago* (CS-UH 2219E). Code: `analysis/07m_hispanic_check.py`. Outputs: `tables/7m_*.csv`.

## Abstract

Between 2003 and 2011 Chicago put red light cameras at about 190 intersections. The city says it chose them by crash history, but in 2013 its own Inspector General could not confirm that. A camera brings safety and it also brings fines, so where the cameras went decides which neighborhoods get each. We ask if the people living around an intersection predicted whether it got a camera, comparing intersections with the same traffic. We rebuilt the list of all 201 intersections that ever had a camera, including 52 the city later removed, and compared them with every other signalized intersection on a major street (2,425 intersections, 184 with a camera). Across the city, camera intersections sat in more Hispanic neighborhoods (+0.56 percentage points per 10 points of Hispanic share, p = 0.014). That gap does not hold up. It is not significant once we correct for testing five measures (Holm p = 0.054), and it shrinks to +0.29 (p = 0.31) when we compare intersections inside the same ward. It describes which wards got cameras, and a large part of it is the two downtown wards getting very few. Inside a ward the pattern is about income. An intersection whose neighborhood had $10,000 less in median income was 1.4 points more likely to get a camera (p = 0.002), against a base rate of 7.6%. Cameras the city later removed for low crash counts were not in poorer neighborhoods. We could not get crash records from before the cameras went in, so we can say where the cameras went but not why.

## Findings

**What we are checking.** In Milestone 2 we compared 2,425 intersections, 184 of them with a camera, holding traffic and road type equal. Camera intersections sat in more Hispanic neighborhoods: +0.56 percentage points in the chance of a camera for every 10 points of Hispanic share (95% CI +0.12 to +1.01; p = 0.014). The base rate is 7.6%, so an intersection in a 60% Hispanic area was about 2.2 points more likely to have a camera than the same intersection in a 20% Hispanic area. Before we build a story on that number, we ask three things. Does it survive the fact that we tested five measures? Does it hold inside a ward? Is it the same in both installation waves?

**1. We tested five measures, so one of them can look significant by chance.** We corrected the five Milestone 2 p-values with Bonferroni and with Holm, which is less strict.

| Measure | Raw p | Bonferroni p | Holm p | Still significant at 0.05? |
|---|---|---|---|---|
| Households without a car | 0.003 | 0.013 | 0.013 | Yes |
| Hispanic | 0.014 | 0.068 | 0.054 | No |
| Median household income | 0.142 | 0.712 | 0.427 | No |
| Black | 0.754 | 1.000 | 1.000 | No |
| In poverty | 0.897 | 1.000 | 1.000 | No |

The Hispanic gap does not pass either correction. It misses the Holm cutoff by a small margin (0.054 against 0.05), so this does not prove the gap is zero. It means the city-wide evidence is weaker than the raw p-value made it look. The car-ownership gap passes both.

**2. Inside the same ward, the gap is not there.** Our main model compares each intersection only with intersections in the same ward (2,352 intersections, 184 cameras, 48 wards). The Hispanic estimate falls from +0.56 to +0.29 (95% CI -0.27 to +0.84; p = 0.31). When we split Hispanic share into the ward's average and each intersection's distance from that average, the gap sits between wards (+0.75; p = 0.019) and not inside them (+0.11; p = 0.70). So the gap tells us which wards got cameras. It does not tell us that the city picked the more Hispanic corners inside a ward.

A large part of the between-ward gap is downtown. The two downtown wards (42 and 2) have 423 busy intersections and only 8 cameras, and few Hispanic residents live around them. Without those two wards the Milestone 2 estimate drops to +0.22 (p = 0.32).

One caution on how to read this. The within-ward interval runs from -0.27 to +0.84, so it still includes the Milestone 2 value of +0.56. We cannot say the within-ward gap is zero. We can say we found no evidence for it.

**3. The two waves look different, but they are not.** We ran the Milestone 2 model separately for cameras installed in 2004-06 and in 2007-11, each against intersections that never got a camera.

| Wave | Cameras | Hispanic effect per 10 points | 95% CI | p | Odds ratio |
|---|---|---|---|---|---|
| 2004-06 | 29 | +0.17 | -0.10 to +0.43 | 0.22 | 1.08 |
| 2007-11 | 109 | +0.51 | +0.14 to +0.87 | 0.007 | 1.13 |

The later wave is significant and the early one is not. That alone does not show the waves differ. The early wave has only 29 cameras, so its estimate is noisy, and its lower base rate makes the percentage-point effect look smaller. The odds ratios are close (1.08 and 1.13). We tested the difference directly in three ways, and none of them finds one:

- **One model for both waves**, letting the Hispanic effect differ by wave: the difference is +0.04 in log odds (SE 0.06; p = 0.46).
- **A simple Z-test** on the two wave estimates: p = 0.60.
- **Camera intersections only**, early against late, at equal traffic: late-wave cameras were not in more Hispanic areas (p = 0.41).

So the Hispanic gap is not a later-wave story. The waves only look different because the early wave is small.

**4. Two more checks.**

- **Distribution tests.** We compared the whole spread of Hispanic share at camera and non-camera intersections, not just the averages. In the raw data, camera intersections averaged 27% Hispanic, against 20% elsewhere. Kolmogorov-Smirnov (D = 0.19, p < 0.001) and Mann-Whitney (p = 0.002) both say the two distributions differ. This holds inside traffic bands (Mann-Whitney p = 0.003) and at corners where two major roads meet (p < 0.001). These tests do not compare within wards, and they treat every intersection as independent, even though neighboring intersections share a neighborhood. So they confirm the raw gap is there. They cannot tell us where it comes from.
- **Hispanic share and car ownership in one model.** Both gaps sit between wards and both lean on downtown, so they may partly be the same gap. With both in the Milestone 2 model, the Hispanic effect drops from +0.56 to +0.39 per 10 points (95% CI +0.01 to +0.78; p = 0.043), and car ownership stays at -1.34 (p = 0.007). So about a third of the Hispanic gap overlaps with car ownership. Inside wards, neither one is significant: Hispanic +0.36 (p = 0.20), no car +0.96 (p = 0.14).

**What this means.** The Hispanic gap from Milestone 2 is there in the raw data, but it is a pattern between wards, driven in large part by downtown getting few cameras for its traffic. It does not survive the correction for five tests, about a third of it overlaps with car ownership, it does not appear inside wards, and it does not differ between the early and late waves. We do not claim that the city placed cameras in Hispanic neighborhoods. The result that does survive the same correction is the income gap inside wards (p = 0.002; Bonferroni p = 0.01).

## Code and outputs

All results come from `analysis/07m_hispanic_check.py`, which reads `data_work/analysis_table.csv` and uses the shared functions in `analysis/helpers.py`. Before running it, we reproduced the team's main estimates from the same data: Hispanic +0.56 (p = 0.014) in the Milestone 2 model, and income -1.41 per $10,000 (p = 0.002) in the ward model. Both match `tables/6c_logit.csv` and `tables/7a_main_model.csv` exactly.

| Check | What it does | Output |
|---|---|---|
| A. Distribution tests | Two-sided Kolmogorov-Smirnov and Mann-Whitney tests on Hispanic share and car ownership at camera and non-camera intersections, in three samples: all intersections, traffic bands that hold a camera, and corners where two major roads meet | `tables/7m_distribution_tests.csv` |
| B. Joint model | Hispanic share and car ownership in one logit, in the Milestone 2 model (errors clustered by community area) and the ward model (errors clustered by ward) | `tables/7m_joint_model.csv` |
| C. Multiple testing | Bonferroni and Holm corrections on the five Milestone 2 p-values | `tables/7m_multiple_testing.csv` |
| D. Wave difference | Separate models for 2004-06 and 2007-11 installations, a Z-test on the two estimates, one stacked model that lets every term differ by wave, and a comparison of early and late camera intersections only | `tables/7m_wave_difference.csv` |

To run it from the repository root: `cd analysis && ../.venv/bin/python 07m_hispanic_check.py`. It takes about a minute, uses only libraries the repository already needs (pandas, numpy, scipy, statsmodels), and changes no other file.
