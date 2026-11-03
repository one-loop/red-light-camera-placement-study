# Did Chicago put red-light cameras in poorer or more minority neighborhoods?

**Study summary** · Results as of 3 November 2026 · Full method: [METHODOLOGY.md](METHODOLOGY.md)

## Question

Among Chicago intersections with **comparable traffic**, were the ones that got
a red-light camera (2003–2011) in poorer or more minority neighborhoods?

Busy roads get more cameras, and busy roads may run through particular
neighborhoods. So a raw comparison can mislead. We compare camera and
no-camera intersections **at the same traffic level**.

## Data

| What | Source | Used for |
|---|---|---|
| 2,878 signalized major-street intersections | OpenStreetMap (osmnx) | the comparison pool |
| 201 intersections that ever had a camera, 2003–2018 | CDOT Automated Enforcement reports 2014–2018 + City portal camera file | which corners got a camera, and when |
| 1,279 traffic counts, 2006–07 | City portal, 2006 traffic study | traffic (held equal) |
| Tract data: poverty, income, race/ethnicity, car ownership | Census 2000 (main), ACS 2005–09 (check) | neighborhood around each corner |

**Removed cameras are included.** The city's current camera file lists only
the 149 intersections with live cameras. The city switched off cameras at 52
more intersections in 2014–2017. A naive analysis would count those as
"never had a camera". We rebuilt the full list from CDOT's annual reports.

## Method in brief

1. **Universe:** every signalized intersection in Chicago where at least one
   street is a major road.
2. **Outcome:** `camera = 1` if the corner had a camera by 2011 (195 sites,
   including 52 later removed), else 0.
3. **Traffic:** the nearest 2006 count on the corner's own streets; the busier
   street is used.
4. **Neighborhood:** census figures for a ¼-mile circle around each corner,
   built from tract counts weighted by area.
5. **Comparison:**
   - camera rates within traffic bands;
   - neighborhood gaps within narrow traffic bands;
   - logistic regression with and without traffic;
   - 14 robustness versions.

**Main sample:** 2,425 intersections with a 2006 count, 184 of them with a
camera (7.6%).

## Results

**Traffic and road type drive placement.**
- Doubling traffic raises a corner's chance of a camera by about 8 percentage
  points.
- A corner where both streets are major adds about 20 points.
- 97% of camera corners are at two major streets, against 60% of other corners.

![Camera rate by traffic band](../figures/6a_camera_rate_by_traffic.png)

**At equal traffic, the neighborhood gaps are:**

| Neighborhood measure | Camera minus no-camera, same traffic (95% CI) | Change in camera chance, per 10 pts (95% CI) | Verdict |
|---|---|---|---|
| % in poverty | −0.2 pts (−3.1 to +2.3) | −0.08 pp (−1.22 to +1.07) | no difference |
| % Black | +0.8 pts (−8.1 to +8.6) | +0.06 pp (−0.30 to +0.41) | no difference |
| % Hispanic | **+7.2 pts (+1.0 to +12.9)** | **+0.56 pp (+0.12 to +1.01)** | more cameras |
| % households without a car | **−4.5 pts (−7.3 to −1.2)** | **−1.53 pp (−2.53 to −0.53)** | fewer cameras |
| Median household income | −$3,866 (−9,096 to +2,180) | −0.91 pp per $10k (−2.12 to +0.31) | not significant |

The base rate is 7.6%. So +0.56 pp per 10 points of Hispanic share means a
corner in a 60% Hispanic area is about 2.2 points (roughly 30%) more likely to
have a camera than an otherwise identical corner in a 20% Hispanic area.

![Effects with and without traffic](../figures/6c_ame.png)

**Every check points the same way.** The same direction holds when we:
- use only cameras installed in 2007–11;
- use ACS 2005–09 instead of Census 2000;
- use a ½-mile circle;
- use other traffic measures (sum of both streets, counts within 200 m, 2022–26 traffic);
- use stricter road filters;
- recode the removed or unclear sites;
- group uncertainty by ward;
- run year-by-year timing models.

The Hispanic interval just touches zero only with 2022–26 traffic.

## What this means

- **No evidence on poverty or race (Black):** we find no sign that cameras
  were placed disproportionately in poorer or Black neighborhoods once
  traffic is held equal.
- **Two real gaps:** at equal traffic, camera corners sit in neighborhoods that
  are **more Hispanic** and **more car-owning**.

## Limitations

- **Crash history is unobserved.** The city said it chose sites by
  right-angle crash history, and crash data only starts in 2013, after
  placement. The Hispanic and car-ownership gaps may reflect riskier roads
  (wide arterials on the Southwest and Northwest sides) rather than who lives
  there. **This is a description of placement, not proof of intent.**
- **Sparse 2006 counts:** the typical count is about 370 m from a camera on
  its own street. 11 camera sites have no count within 800 m and drop out of
  the main analysis.
- **Missing install years:** the 52 removed sites have none, so the timing
  models use the 142 dated sites.
- **Multiple tests:** we tested five neighborhood measures. The Hispanic
  result (p ≈ 0.01) should be read with that in mind.

## Files

- **Final dataset:** `data_work/analysis_table.csv`
- **Results tables:** `tables/`
- **Charts and maps:** `figures/`
- **Code:** `pipeline/` and `analysis/`
- **How to rerun:** [METHODOLOGY.md](METHODOLOGY.md) and `README_pipeline.md`
