<!--
Draft: Introduction and literature review (Saad; feedback point M1.2)
Status: first full draft, 1 Dec 2026. About 1,900 words.
To do before submission:
  - Mohamed: edit together, then trim to fit the Science template.
  - Last paragraph of the Introduction states results; update it once the
    Results section settles (it follows tables/7a_main_model.csv today).
  - Citations are author-year here; Daniar converts them to the template's style.
Framing follows what we did, not the Milestone 1 plan: traffic is held equal
(no crash data before 2016 exist), census figures are area-weighted.
-->

# Introduction

A red light camera works automatically, but the decision about where to put
it does not. Between 2003 and 2011 Chicago built the largest red light camera
network in the United States, growing to 384 cameras at about 190
intersections. By 2015 the program had raised more than $500 million in fines.
The city has always said that it chose sites by crash history, above all by
the rate of right-angle crashes. In 2013 its own Inspector General could not
confirm that this rule had been followed.

Most research on traffic cameras begins after the camera is installed. It
asks whether crashes fall, who receives the tickets, and who struggles to pay
them. Those questions depend on an earlier one: which intersections received
a camera at all. A camera is two things at once. As a safety measure it is a
public good, and a neighborhood that is passed over loses protection. As a
source of fines it is a burden, and a neighborhood that receives more than
its share pays more. Either way, the siting decision determines who carries
the costs and who gets the benefits.

We ask whether neighborhood characteristics predicted which Chicago
intersections received a red light camera between 2003 and 2011, comparing
intersections that carried similar traffic on similar roads. We make three
choices that set this study apart from earlier work on the program.

First, we study the full placement record. The city publishes only the 149
intersections whose cameras still operate. Cameras at 52 more intersections
were switched off between 2014 and 2017. Read naively, the published file
codes all 52 as "never had a camera". We rebuilt the list of 201 intersections
that ever had a camera from five CDOT annual reports, and our count closes
exactly on the city's own total.

Second, we compare like with like. Our comparison pool is every signalized
intersection in Chicago where at least one street is a major road, 2,878 in
all. We hold traffic equal using the city's 2006 traffic counts, taken before
most cameras went in. We asked the Illinois Department of Transportation for
crash records from before the installations, but the oldest records it keeps
start in 2016. So we hold traffic exposure equal, not crash risk, and we say
throughout that crash history may explain part of what we find.

Third, we take ward politics seriously. The city says camera locations
depended on "community input and aldermanic support" as well as crash data.
Our main model compares each intersection only with others in the same ward.
We also link each ward to how often its alderman voted with the mayor.

[Results paragraph, to update with the final Results.] Traffic and road type
explain most of the placement: doubling a corner's traffic raises its chance
of a camera by about 8 percentage points, against a base rate of 7.6%. Across
wards, cameras went more often to wards with more Hispanic residents and more
car-owning households. Much of that pattern comes from downtown, where hundreds
of busy intersections received almost no cameras. Within a ward, the pattern is
different: at equal traffic, cameras went to the lower-income corners of the
ward. Wards whose aldermen voted more often with the mayor received more
cameras than their traffic predicts. We describe where the cameras went. We
cannot show why, because the crash records the city says it used do not
survive for those years.

# Literature review

## Do red light cameras make roads safer?

The safety case for red light cameras is real but conditional. A Campbell
systematic review found that effects vary widely across studies (Cohn et al.
2020). In a meta-analysis, Erke (2009) found smaller or no overall benefits in
the better-controlled studies, and identified regression to the mean as a
central problem: sites are often chosen right after a spike in crashes, so
crashes would have fallen anyway. Gallagher and Fisher (2020) used a natural
experiment in Houston, where a 2010 referendum switched off cameras at 66
intersections. Angle crashes rose by 26% after the shutdown, but other crashes
fell, and total crashes did not change. The lesson is that cameras trade one
kind of crash for another. They reduce the most dangerous kind, the
right-angle collision, and add rear-end collisions.

The trade is only worth making at intersections that are dangerous to begin
with. In a study of 254 Texas intersections, Ko et al. (2013) found benefits
where there were four or more red-light-running crashes a year, and harm where
there were fewer than two. The Federal Highway Administration's evaluation
across seven jurisdictions found the largest net benefits at busy
intersections with many angle crashes relative to rear-end crashes (Council
et al. 2005). Where enforcement is well targeted, the gains can be large: speed
cameras in New York City cut collisions by 30% and injuries by 16% within
seven months (Stagoff-Belfort et al. 2025). Taken together, these studies say
that whether a camera does good depends on where it is placed. A camera at a
low-crash intersection brings fines and rear-end crashes without much
benefit.

## What we know about Chicago's program

Four earlier studies examined Chicago's red light cameras. Only one asked how
sites were chosen. The 2013 Inspector General audit tested CDOT's claim that it
installed cameras where angle-crash rates were highest. CDOT could not
substantiate that claim, and some camera intersections had no recent angle
crashes at all. Only 10 of 384 cameras had ever been moved. The audit found
no evidence that the program was run to maximize revenue. The official who
ran the program in those years was later convicted of taking bribes from the
camera vendor, which gave the network a reason to grow fast whatever the
siting rule said.

The next two studies measured safety. A 2014 analysis by the Texas A&M
Transportation Institute for the Chicago Tribune found that cameras cut injury
angle crashes by about 15% and raised injury rear-end crashes by about 22%.
About 40% of cameras sat at intersections where injury crashes were already
rare. A city-commissioned evaluation by Northwestern University found that
injury crashes fell by about 10% and angle and turning crashes by 19%, and it
led the city to move cameras away from six sites that issued many tickets
without reducing crashes (Mahmassani et al. 2017).

The fourth study, by Sutton and Tilahun (2022) at the University of Illinois
Chicago, asked who receives tickets and who pays. Tickets per household were
highest in majority-Black tracts, and households in low-income tracts paid late
fees on 46% of their tickets, against 17% in upper-income tracts. The number
of cameras near each tract, however, showed no racial pattern. That finding
can look like an answer to our question, but the design differs on three
points. It counted only the cameras still running in 2016 to 2019, after the
removals. It did not hold traffic or crash risk equal. And it measured
exposure around each tract, not the decision to equip one intersection rather
than another.

The closest precedent is a study of Chicago's speed cameras (Askari, Tilahun
and Levinson 2026). It compared the sites the city chose with eligible sites it
skipped, controlling for crash history and child population, and found that
those safety criteria were the strongest predictors. After them, cameras were
less likely in poorer areas, and race had no robust effect. But speed cameras
were sited under rules that red light cameras never had: a legal eligibility
standard near schools and parks, and a requirement to spread cameras across
six regions of the city. The red light program had neither, and its siting
rule could not be verified. If placement followed something other than the
stated rule, the red light program is where that should show up.

## Where cities put infrastructure, and for whom

Our question belongs to a wider literature on how cities distribute
infrastructure across neighborhoods. Its central idea is that a city can
distribute infrastructure unequally across neighborhoods even after need is
taken into account. Peitzman et al. (2026) found that areas with more residents
of color had fewer streetlights, and that the gap remained after controlling
for crash rates. We follow the same design: measure placement, measure the
underlying need, and ask whether neighborhood traits still predict placement
among places with similar need. Flanagan et al. (2016) found that bike lanes
followed gentrification. These studies treat infrastructure as a benefit and
find that it goes to advantaged places.

Other studies treat infrastructure as a burden and find the opposite. Dahir
et al. (2025) counted surveillance cameras in street imagery across ten US
cities and found them denser in neighborhoods with more residents of color.
Government fines concentrate in disadvantaged neighborhoods (Brazil et al.
2024) and push low-income drivers into debt (Mello 2025). In Chicago, camera
tickets fell disproportionately on majority-Black and majority-Hispanic ZIP
codes (ProPublica 2022). Xu et al. (2024) found that camera tickets followed
the mix of people driving on the road more closely than police stops did, but
gaps remained. Because a red light camera is both a safety measure and a
fine, the two strands predict opposite directions. That is why the question
cannot be settled from either one alone.

Two further points shape our design. First, timing matters. Mohai and Saha
(2015) and Pastor, Sadd and Hipp (2001) showed that disparities around
polluting facilities can arise because of who moves in after a facility is
built, not because of where it was built. We therefore measure neighborhoods
with the 2000 Census, before the first camera went in. Second, unequal outcomes
need not come from a decision anyone intended. Kontokosta and Hong (2021) found
that poorer New York neighborhoods filed fewer service complaints relative to
street conditions, so a system that responds to complaints serves them less.
A siting process that responds to "community input" can produce gaps in the
same way.

## Why ward politics may matter

Chicago is governed ward by ward, and its aldermen have long shaped what gets
built in their wards. The Inspector General found that the Aldermanic Menu
Program gives every ward the same $1.32 million a year for streets and
sidewalks, with no relationship to need (Chicago OIG 2017). Aldermen had no
formal vote on camera sites before 2015, but they had informal influence: in
2013 the city kept four cameras that had been slated for removal after
community requests. Across more than 9,000 US cities, fine revenue rises with a
city's Black population share, and the link weakens where Black members sit on
the council (Sances and You 2017). Racially segregated cities are more
politically divided and spend less on shared public goods (Trounstine 2016).
Together these studies suggest that placement could follow ward-level
bargaining power rather than a single city-wide rule.

We test this in two ways. Ward fixed effects compare intersections only within
the same ward, which separates the neighborhood around a corner from the ward
it sits in. And we link each ward to its alderman's alignment with the mayor,
measured by the University of Illinois Chicago City Council voting reports as
the share of divided roll-call votes on which the alderman sided with the
mayor's position.

## Our contribution

To our knowledge, this is the first study to test, at the level of the
individual intersection, whether neighborhood characteristics predicted which
Chicago intersections received a red light camera. It holds traffic exposure
equal, uses the program's full record of installations and removals, and
compares intersections within the same ward. We add a measure of aldermanic
alignment, which the speed camera study could only approach through voter
turnout.

## References (core, author-year; full list in the paper)

- Askari, S., Tilahun, N., & Levinson, D. (2026). Determinants of automated speed camera location choice. *Journal of Transport Geography*, 137, 104869.
- Brazil, N., Vang, B., & Abdelnur, H. (2024). Neighborhood inequality in government fines: Parking tickets in 16 US cities. *Cities*, 152, 105229.
- Chicago Office of Inspector General (2013). *Red-Light Camera Installation Audit*.
- Chicago Office of Inspector General (2017). *CDOT Aldermanic Menu Program Audit*.
- Chicago Tribune (2014). Study of Chicago's red light cameras by the Texas A&M Transportation Institute (D. Lord, S. Geedipally).
- Cohn, E. G., et al. (2020). Red light camera interventions for reducing traffic violations and crashes. *Campbell Systematic Reviews*, 16.
- Council, F. M., Persaud, B., Eccles, K., Lyon, C., & Griffith, M. S. (2005). *Safety Evaluation of Red-Light Cameras* (FHWA-HRT-05-048). Federal Highway Administration.
- Dahir, N., et al. (2025). Surveillance camera prevalence and racial diversity in ten US cities. *Nature Cities*, 2, 662–670.
- Erke, A. (2009). Red light for red-light cameras? A meta-analysis of the effects of red-light cameras on crashes. *Accident Analysis & Prevention*, 41, 897–905.
- Flanagan, E., Lachapelle, U., & El-Geneidy, A. (2016). Riding tandem: Does cycling infrastructure investment mirror gentrification and privilege? *Research in Transportation Economics*, 60.
- Gallagher, J., & Fisher, P. J. (2020). Criminal deterrence when there are offsetting risks: Traffic cameras, vehicular accidents, and public safety. *AEJ: Economic Policy*, 12(3), 202–237.
- Ko, M., et al. (2013). Effectiveness and site selection criteria for red light camera systems. *Transportation Research Record*, 2327, 53–60.
- Kontokosta, C., & Hong, B. (2021). Bias in smart city governance: How socio-spatial disparities in 311 complaint behavior impact the fairness of data-driven decisions. *Sustainable Cities and Society*, 64.
- Mahmassani, H. S., et al. (2017). *Chicago Red Light Camera Enforcement: Best Practices & Program Road Map*. Northwestern University Transportation Center.
- Mello, S. (2025). Fines and financial wellbeing. *Review of Economic Studies*, 92(5), 3340–3374.
- Mohai, P., & Saha, R. (2015). Which came first, people or pollution? *Environmental Research Letters*, 10.
- Pastor, M., Sadd, J., & Hipp, J. (2001). Which came first? Toxic facilities, minority move-in, and environmental justice. *Journal of Urban Affairs*, 23(1), 1–21.
- Peitzman, C., et al. (2026). Impact of streetlight placement on trends and disparities in crashes. *Journal of Urban Health*, 103.
- ProPublica (2022). Chicago's "race-neutral" traffic cameras ticket Black and Latino drivers the most.
- Sances, M. W., & You, H. Y. (2017). Who pays for government? Descriptive representation and exploitative revenue sources. *Journal of Politics*, 79(3), 1090–1094.
- Simpson, D., et al. (2006–2017). *Chicago City Council Voting Reports*. University of Illinois Chicago, Department of Political Science.
- Stagoff-Belfort, A., Ben-Menachem, J., & Beck, B. (2025). Can speed cameras make streets safer? Quasi-experimental evidence from New York City. *PNAS*, 122.
- Sutton, S., & Tilahun, N. (2022). *Red-Light and Speed Cameras: Analyzing the Equity and Efficacy of Chicago's Automated Camera Enforcement Program*. University of Illinois Chicago.
- Trounstine, J. (2016). Segregation and inequality in public goods. *American Journal of Political Science*, 60(3), 709–725.
- Xu, W., et al. (2024). The racial composition of road users, traffic citations, and police stops. *PNAS*, 121.
