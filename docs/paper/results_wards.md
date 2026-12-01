<!--
Draft: Results subsection on wards and politics (Saad; RQ3, feedback points 2.1 and 3)
Every number comes from analysis/07a_wards.py (tables/7a_*.csv, figures/7a_*.png).
Status: first draft, 1 Dec 2026.
-->

## Within the same ward, cameras went to lower-income corners

Our main model compares each intersection only with other intersections in
the same 2003 ward (ward fixed effects). It holds traffic and road type equal
and clusters standard errors by ward. The two wards with no camera drop out,
because they cannot show which of their corners was chosen. That leaves 2,352
intersections, 184 of them with a camera, in 48 wards.

Within wards, the gaps that stood out in the city-wide comparison disappear,
and a different one appears (Fig. 7a_main_model; Table 7a_main_model):

- **Median household income.** At equal traffic, a corner whose surrounding
  quarter mile had $10,000 more in median income was 1.41 percentage points
  less likely to receive a camera (95% CI −2.30 to −0.52; p = 0.002), against a
  base rate of 7.6%. The result survives a Bonferroni correction for five
  measures (p × 5 = 0.01). A linear probability model (p < 0.001) and a
  conditional logit (p = 0.016) agree. So do comparisons within community
  areas instead of wards (−2.86; p = 0.002), ACS 2005–09 data instead of
  Census 2000 (−0.74; p = 0.041), half-mile circles (−1.42; p = 0.003), the
  stricter road filter (−1.63; p = 0.002) and corners where two major roads meet
  (−2.00; p = 0.004). It does not hold in the smaller sample of 756 corners
  whose traffic count lies within 200 m (−0.18; p = 0.83). Leaving out any one
  ward or any one community area never moves the estimate outside −1.56 to
  −1.26, and it stays significant in all 127 cases.
- **Share in poverty** points the same way (+1.20 per 10 points; p = 0.058).
- **Share Hispanic.** The Milestone 2 result, +0.56 percentage points per 10
  points, shrinks to +0.29 (95% CI −0.27 to +0.84; p = 0.31).
- **Share of households without a car.** The Milestone 2 result of −1.53
  reverses to +0.86 (p = 0.17).
- **Share Black** stays near zero (+0.49; p = 0.16).

Splitting each measure into its ward average and each corner's distance from
that average shows where each pattern sits. The Hispanic gap is a gap between
wards: +0.75 per 10 points for the ward's average (p = 0.019), against +0.11
within the ward (p = 0.70). The car-ownership gap also sits between wards
(−2.56; p < 0.001). The income gap sits within wards (−1.00 per $10,000;
p = 0.021), with no clear between-ward component (−0.85; p = 0.41).

## The city-wide gaps come from a few wards, and from downtown

To see which wards drive the between-ward gaps, we compared each ward's
cameras with the number its traffic and road types predict (Fig.
7a_map_wards; Table 7a_wards). The ten wards with the most excess cameras hold
60 of the 184 cameras (33%) but only 351 of the 2,425 corners (14%). Three of
them, wards 12, 30 and 31, are majority Hispanic and lie on the Northwest and
Southwest Sides. Across wards, excess cameras rise with Hispanic share
(correlation +0.34) and fall with the share of households without a car
(−0.41) and with median income (−0.49).

At the other end are the two downtown wards. Ward 42 (the Loop and Near North
Side) has 218 signalized corners on major roads and 2 cameras, against 22.6
expected from its traffic. Ward 2 has 205 corners and 6 cameras, against 17.5
expected. These 423 busy corners pull the city-wide comparison strongly,
because their neighborhoods have few Hispanic residents (about 6%) and many
households without a car (about 40%, against 32% across all corners). Without them, the Milestone 2
model gives +0.22 for share Hispanic (p = 0.32) and −0.81 for share without a
car (p = 0.081). The within-ward income gap holds without them (−1.27;
p = 0.020). Dropping single wards confirms this: leaving out ward 42 alone
moves the Hispanic estimate to +0.36, and 6 of the 50 single-ward drops take
it below significance. The car-ownership estimate stays significant in every
drop (Fig. 7a_leave_one_out).

## Wards aligned with the mayor received more cameras

We measured each alderman's alignment with Mayor Daley as the share of divided
council votes on which they sided with the mayor, averaged over the 2003–07
and 2007–11 terms (median 89.8%, range 55% to 96%). At equal traffic and road
type, intersections in more aligned wards were more likely to receive a
camera: +3.12 percentage points per 10 points of alignment (95% CI +1.36 to
+4.88; p = 0.001; errors clustered by ward). The result holds when alignment is
measured as a rank (p = 0.004) and in the 2007–11 term alone (p < 0.001), but
not in the 2003–07 term alone (p = 0.13). With alignment in the model, the
between-ward Hispanic gap falls to +0.25 (p = 0.22).

The alignment result leans on a few wards. The least aligned aldermen were
few: only six wards fall below 72%. The two downtown wards are among the less
aligned, and they also have far fewer cameras than their traffic predicts.
Without them, the alignment effect falls to +1.34 (95% CI +0.04 to +2.63;
p = 0.043). Restricted to wards at 75% alignment or more, it is +1.26
(p = 0.26). We read this as suggestive. Wards whose aldermen were more aligned
with the mayor tended to receive more cameras, but we cannot separate
alignment from other things that set those wards apart, downtown among them.

Alignment does not change the within-ward gaps. None of the five interactions
between alignment and a neighborhood measure is significant (all p > 0.3).
Where corners within a ward got cameras did not depend on how closely the
ward's alderman voted with the mayor (Fig. 7a_alignment).

## What this means for the storyline

- The Milestone 2 headline, that camera corners sit in more Hispanic and more
  car-owning neighborhoods, describes **which wards** received cameras. A
  large part of it is downtown receiving very few cameras for its traffic.
- Inside wards, the decision about **which corners** got a camera leaned
  toward lower-income corners. This is the result that survives the main
  model, the correction for five tests and most robustness checks.
- Ward politics may matter: more aligned wards received more cameras, but
  that evidence rests on a few wards.
- The limitation applies throughout: without crash records from before the
  installations, a poorer corner may also have been a more dangerous one.
