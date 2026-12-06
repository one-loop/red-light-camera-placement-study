<!--
Draft: Results, removals (RQ2) (Salem; feedback point 7)
Status: final draft, 6 Dec 2026.
Every number comes from analysis/07e_removals.py:
  Table 3 -> tables/7e_paper_table_removals_steps.csv
  Table 4 -> tables/7e_paper_table_removals_neighborhoods.csv
  Fig. 4  -> figures/7e_removals.png
  Politics -> tables/7e_removals_alignment.csv
  Timing   -> section D of the script output
Table and figure numbers are placeholders; Daniar sets the final ones.
-->

## Results: which camera intersections lost their cameras?

**Where this fits.** Our main finding is that, within the same ward, intersections in lower-income neighborhoods were more likely to get a camera. There are two possible reasons:
- **Need:** these intersections had more crashes, so the city put cameras where they were needed; or
- **Unfair placement:** the city put cameras there even when they were not needed.

We cannot check this directly, because crash records from before the cameras went in no longer exist. But the city's removals give us a way to test it.

**What a removal tells us.** In 2014 and 2015, the city checked the crash records at every camera intersection. Where there were too few crashes, it took the cameras away (CDOT 2017). So every removal is the city saying: *"This intersection did not need a camera."* A study for the Chicago Tribune also identified camera intersections with few crashes before their cameras went in (Chicago Tribune 2014), but its list of intersections is no longer available online, so the removals are our only intersection-level check on crash need.

**The test.** If the city had put unneeded cameras in lower-income neighborhoods, those cameras would later have been removed more often. So we asked: **were removed cameras more often in lower-income neighborhoods?**

**Which intersections we used.** In total, 52 camera intersections lost their cameras, but not all of them because of low crash counts (Table 3).

**Table 3. From all removals to the intersections in this test**

| Step | Intersections |
|---|---|
| All camera intersections that lost their cameras | 52 |
| Minus: cameras moved in 2017 under a new safety rule | −8 |
| Minus: cameras moved to other intersections before 2014 | −5 |
| **Removed because of low crash counts** (16 in January 2014 + 23 in March 2015) | **39** |
| Minus: no traffic count nearby | −4 |
| **Used in this test** | **35** |

We compared these 35 intersections with the 138 camera intersections that kept their cameras. Quiet roads have fewer crashes, so they are more likely to lose a camera no matter which neighborhood they are in. To keep the comparison fair, we only compared intersections with the same amount of traffic and the same type of road.

**Finding.** Rich and poor neighborhoods lost their cameras at the same rate. Intersections that lost their cameras were in the same kinds of neighborhoods as those that kept them (Table 4, Fig. 4).

**Table 4. Were removed cameras in different neighborhoods?**

| Neighborhood measure | Around removed cameras | Around kept cameras | Did it make a difference? |
|---|---|---|---|
| Median household income | $38,700 | $38,900 | No (p = 0.97) |
| Share in poverty | 19% | 19% | No (p = 0.84) |
| Share Black | 41% | 35% | No (p = 0.85) |
| Share Hispanic | 24% | 28% | No (p = 0.91) |
| Share of households without a car | 28% | 27% | No (p = 0.77) |

*The last column compares intersections with the same traffic and road type. A p-value above 0.05 means the difference is small enough to be chance.*

Income made no difference to the chance of removal. Even between two intersections whose neighborhoods differed by $10,000 in income, the chance of removal changed by only 0.1 percentage points, while on average 20% of camera intersections were removed (p = 0.97). The other four measures showed no difference either (all p > 0.7). The result held when we compared intersections only within the same ward, and when we included all 46 removals in our sample.

**Fig. 4. Cameras removed for too few crashes were not in different neighborhoods.** Each row is one neighborhood measure. The dot shows how much that measure changed the chance that a camera was removed for low crash counts, comparing intersections with the same traffic and road type. The line around each dot shows the range the true value likely falls in. Blue: comparison across the whole city. Grey: comparison only within the same ward. Every line crosses zero, which means no measure made a clear difference.

**Politics.** We also checked whether cameras were more likely to stay in wards whose alderman usually voted with Mayor Emanuel, who led the city during both removals (Simpson et al. 2006–2017). They were not: these wards lost their cameras about as often as other wards (p = 0.38). The answer was the same without the downtown wards, and for the March 2015 removals alone, which happened one month before the mayoral election.

**Timing.** Most removed cameras had been installed during the city's fast expansion in 2008–2011 (Supplementary S2):
- Of the 67 intersections that got cameras **before 2008**, only about 3 in 100 later lost them for low crashes.
- Of the 130 intersections that got cameras **from 2008 onward**, about 28 in 100 did.

**What it means.** If the city had put unneeded cameras in lower-income neighborhoods, more of them would have been removed. That did not happen. This supports the idea that lower-income intersections got cameras because they needed them, for example because they had more crashes, and not because of unfair placement. One caution: 35 removals is a small number, so a small difference could still be hidden.
