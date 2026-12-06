<!--
Draft: Methods, data part (Salem)
Status: final draft, 6 Dec 2026.
Covers feedback point M1.1: describes what we actually did (equal traffic,
not equal crash risk; area weighting, not population weighting).
Stops where the data is ready. The models are in Daniar's part of Methods.
Every number comes from the pipeline and analysis/helpers.py.
-->

## Methods: data

**Terms.** We count *intersections*, not cameras. An intersection usually has two cameras, one for each direction of traffic. A *camera intersection* is one that had at least one red light camera at any time between 2003 and 2018.

**Intersections.** To ask which intersections got cameras, we also need the ones that did not. Red light cameras can only be placed at traffic signals, and in Chicago almost all of them are on major streets. We therefore used OpenStreetMap to list every signalized intersection in Chicago where at least one street is a major road (OpenStreetMap contributors 2026). This gave 2,878 intersections.

**Which got a camera.** The city's published camera list shows only cameras that are running today, so it misses every intersection whose cameras were removed. Instead, we used our rebuilt list of 201 camera intersections (Supplementary S1) and marked an intersection as a camera intersection if it had a camera by 2011. Removed intersections count as camera intersections, because we study where the city chose to put cameras. We left out 6 intersections that first got cameras after 2011 or whose history is unclear.

**Traffic.** The city says it placed cameras where crashes were frequent, and busy intersections have more crashes. A camera at a busy intersection is therefore not a sign of unfair treatment. Crash records from before the cameras were installed are not available, so we used traffic instead and compared intersections with the **same traffic**. Our traffic data come from the city's 2006 traffic study (City of Chicago 2006), taken before most cameras went in. Each intersection was given the count on its busier street, within 800 meters. Not every intersection had a count nearby, which gives our main sample (Table 1).

**Table 1. From all intersections to the main sample**

| Step | All intersections | Camera intersections |
|---|---|---|
| Signalized intersections on major streets | 2,878 | 201 |
| Minus: cameras first installed after 2011, or unclear history | — | −6 → 195 |
| Minus: no 2006 traffic count within 800 meters | −453 → **2,425** | −11 → **184** |

Our main sample therefore has 2,425 intersections, of which 184 (7.6%) are camera intersections.

**Neighborhoods.** To see whether the people living around an intersection affected whether it got a camera, we used five measures from the 2000 Census, taken before most cameras went in (U.S. Census Bureau 2000): median household income, and the shares of people in poverty, Black residents, Hispanic residents, and households without a car. Census data come in areas called tracts, which do not line up with intersections. We therefore drew a quarter-mile circle around each intersection and counted each tract's residents in proportion to the **area** of the tract inside the circle. As checks, we repeated the analysis with half-mile circles and with the 2005–2009 American Community Survey.

**Wards and politics.** Aldermen may have influenced where cameras went, so we also compared intersections within the same ward. We placed each intersection in one of Chicago's 50 wards, using the boundaries in force from 2003 to 2015. For each ward, we measured how often its alderman voted with the mayor on divided City Council votes (Simpson et al. 2006–2017).

**Installation years.** Our timing analysis compares intersections that got cameras early with those that got them late, so it needs each intersection's installation year. For intersections whose cameras still run, we used the earliest installation date in the city's camera list (City of Chicago 2026). For removed intersections, we used the Northwestern University study and the Inspector General's audit (Supplementary S2).

### References to add to the team list

- City of Chicago (2006). *Average Daily Traffic Counts, 2006 Study*. Chicago Data Portal.
- City of Chicago (2026). *Red Light Camera Locations*. Chicago Data Portal. Accessed September 20, 2026.
- OpenStreetMap contributors (2026). *OpenStreetMap*. Retrieved via the OSMnx library.
- U.S. Census Bureau (2000). *Census 2000, Summary Files 1 and 3*, tract level.
