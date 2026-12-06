<!--
Draft: Supplementary Materials S1-S3, camera history and install dates
(Salem; feedback point 6)
Status: final draft, 6 Dec 2026.
Sources: data/camera_history.csv (README_camera_history.md),
data/code/northwestern_dates.py -> data/code/nw_install_dates.csv,
analysis/07e_removals.py section D -> tables/7e_install_dates.csv.
PDFs: data/sources/RLC-Report-Web.pdf (Northwestern 2017) and the 2013
Inspector General audit (https://capitolfax.com/RedLightCameraAuditFinal.pdf).
-->

## Supplementary Materials

As in Methods, we count intersections, not cameras.

### S1. Rebuilding the list of camera intersections

**Why we needed a full list.** To compare intersections that got cameras with intersections that did not, we need to know every intersection that ever had a camera.

**Why the city's list was not enough.** The City of Chicago's data portal lists only the intersections whose cameras are still running today: 149 intersections (City of Chicago 2026). But at its peak in 2011, the program covered 190 intersections (CDOT 2014). The intersections whose cameras were later removed are missing from the city's list. If we had used it as it is, these intersections would have been counted as never having had a camera, and real camera intersections would have ended up in our comparison group.

**How we rebuilt the list.** We used the annual reports of the Chicago Department of Transportation (CDOT) for 2014 to 2018 (CDOT 2014–2018). Each report lists every intersection where cameras issued tickets that year. We compared each year's list with the next year's list. If an intersection was on one list but not on the next, its cameras had been removed. This gave us **201 camera intersections**: 149 that still had cameras in 2018 and 52 that had lost them (Table S1).

**Table S1. Number of camera intersections over time**

| What happened | When | Camera intersections |
|---|---|---|
| Peak of the program | 2011 | 190 |
| Cameras removed for low crash counts | January 2014 | 174 (−16) |
| Cameras removed for low crash counts | March 2015 | 151 (−23) |
| Cameras moved under a new safety rule | 2017 | 143 (−8) |
| New intersections added | 2016–2018 | 149 (+6) |
| Cameras moved to other intersections | before 2014 | 5, listed separately |

**How we know the list is right.** We checked it against three independent sources:

1. **CDOT's own numbers.** CDOT's reports give the same totals as every row of Table S1. CDOT also states that between 2013 and 2016 it removed cameras from "39 intersections based on review of crash data" (CDOT 2017). This equals our two low-crash waves: 16 + 23 = 39.
2. **The Northwestern University study.** The city commissioned this study, which lists the removal date of every camera it analysed (Mahmassani et al. 2017, Tables 4.1.2–4.1.5). It covers 85 of our intersections, and at all 85 its dates agree with our list.
3. **The Inspector General audit.** The 2013 audit counts 197 camera intersections up to 2013 (Chicago OIG 2013). Our list has 195 for the same period, a difference of only two.

### S2. Installation years for removed intersections

**Why we need installation years.** Our timing analysis asks whether the city chose different neighborhoods in different periods. It splits camera intersections into two groups: those that got cameras **early (2004–2006)** and those that got them **late (2007–2011)**. To put an intersection in the right group, we need the year its cameras were installed.

**Why some years were missing.** The city's list gives an installation date only for intersections whose cameras are still running. So for the 52 removed intersections, the city gives no date. In Milestone 2 we left these intersections out of the timing analysis.

**How we found the years.** We filled the gap with two other sources (Table S2).

**Table S2. Where the installation years of the 52 removed intersections come from**

| Source | Intersections | What it tells us |
|---|---|---|
| Inspector General audit (Chicago OIG 2013) | 5 | Exact dates (2006–2008) for the 5 intersections whose cameras the city moved |
| Northwestern study (Mahmassani et al. 2017) | 27 | Exact dates for both cameras; all installed in 2008 or 2009 |
| Inspector General count (Chicago OIG 2013) | 20 | No exact year, but almost all installed in 2008 or later (explained below) |
| **Total** | **52** | |

**How we know the last 20 are late.** The Inspector General audit states that 67 intersections received cameras **before 2008**. We already know the installation year of 65 of them. That leaves room for at most 2 more early intersections. So among the 20 removed intersections without an exact year, at most 2 can be early, and the others must have been installed in 2008 or later.

**Result.** We reran the timing analysis with the removed intersections added back, each placed in its early or late group. The results for the late group barely changed. Within the same ward, $10,000 more in median income lowered the chance of a camera by 1.16 percentage points when the removed intersections were left out (109 camera intersections), by 1.21 points when the 27 with exact dates were added (134), and by 1.24 points when all of them were added (153). All three results are statistically significant (p < 0.02). Leaving the removed intersections out in Milestone 2 had therefore not biased the timing results. The early group is too small to say the same: it has only about 30 camera intersections, and its results shift even when two are added.

### S3. Limitations of the camera list

1. **Removals before 2014 could be missing.** Our reports start in 2014, so if cameras were removed earlier, we would not see it, apart from the 5 moved intersections the audit documents. This is unlikely, because the program kept growing until 2011.
2. **No exact year for 20 intersections.** For 20 removed intersections we know the period they were installed (2008–2011) but not the exact year.
3. **Locations of removed intersections are estimated.** The reports name the two streets at each intersection but give no map coordinates. We found each removed intersection's location using crash records that name both streets. To check this method, we applied it to the 149 intersections whose real coordinates the city publishes.

### References to add to the team list

- Chicago Department of Transportation (2014–2018). *Automated Enforcement Program Annual Reports*, 2014 to 2018. City of Chicago.
- City of Chicago (2026). *Red Light Camera Locations*. Chicago Data Portal. Accessed September 20, 2026.
- Chicago OIG (2013) and Mahmassani et al. (2017) are already in the list.
