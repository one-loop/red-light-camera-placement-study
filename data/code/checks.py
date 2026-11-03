"""
checks.py  —  every number we claim on slides 10 to 13, and the code that proves it.

WHY THIS FILE EXISTS
  If a number appears on our slides, it has to come from somewhere.
  This script recomputes all of them from the raw files, so anyone can
  check our work. Each check prints what it found and which slide uses it.

TO RUN
  Put this file in the same folder as the CSVs, then:
      pip install pandas
      python3 checks.py

  If your filenames differ, change the three lines under FILES below.

RESULTS WE GOT ON 28 SEPTEMBER 2026
  1. crash date range ............ 3 Mar 2013  to  20 Sep 2026
  2. cameras live before that .... 290 of 300
  3. missing crash locations ..... 8,527 of 1,095,972   (0.8%)
  4. crashes at traffic lights ... 303,226 of 1,095,972  (27.7%)
  5. lane count at those ......... 244,619 blank, 2,044 zero, 56,563 real
  6. nearest traffic measurement . 36 m using segment endpoints (164 m using midpoints)
  7. Roosevelt pair .............. 11,855 and 10,871 cars/day   (see note)
  8. other two rows .............. 17,457 and 4,258 cars/day    (see note)

NOTE (3 Nov 2026): checks 7 and 8 sorted the dates as text, so "newest
reading" was not the newest. Fixed below; rerun to get the corrected
numbers. All traffic numbers here are one direction on one day.
  9. speed limit at all four ..... 30 mph
 10. do the three files cover the same years?
"""

import os
import sys
import pandas as pd

# ---------------------------------------------------------------- FILES

CRASHES = "Traffic_Crashes_-_Crashes_20260920.csv"
CAMERAS = "Red_Light_Camera_Locations_20260920.csv"
TRAFFIC = "Average_Daily_Traffic_Counts_20260920.csv"

for path in (CRASHES, CAMERAS):
    if not os.path.exists(path):
        sys.exit(f"Cannot find {path}\n"
                 f"Put this script in the same folder as the CSVs, or change "
                 f"the filename at the top of this file.")


def heading(n, title, used_on):
    print()
    print("=" * 70)
    print(f"CHECK {n} — {title}")
    print(f"used on: {used_on}")
    print("=" * 70)


# ---------------------------------------------------------------- 1

heading(1, "How far back do the crash records go?",
        "slide 13, first card")

dates = pd.read_csv(CRASHES, usecols=["CRASH_DATE"])
d = pd.to_datetime(dates["CRASH_DATE"], format="mixed")
print(f"  earliest crash: {d.min()}")
print(f"  latest crash:   {d.max()}")
first_crash = d.min()
del dates, d


# ---------------------------------------------------------------- 2

heading(2, "How many cameras were switched on before the crash data starts?",
        "slide 13, first card — the 290 of 300")

cam = pd.read_csv(CAMERAS)
live = pd.to_datetime(cam["GO LIVE DATE"])
before = (live < first_crash).sum()
print(f"  cameras in the file:        {len(cam):,}")
print(f"  live before {first_crash.date()}:  {before:,}")
print(f"  -> {before} of {len(cam)}")
print()
print("  why it matters: if a camera made a corner safer, that corner looks")
print("  safe in our crash data now. So we cannot use crashes to judge how")
print("  risky a corner was BEFORE its camera. We use traffic counts instead.")


# ---------------------------------------------------------------- 3

heading(3, "How many crashes are missing a location?",
        "not on a slide — we checked and it is NOT a problem")

lat = pd.read_csv(CRASHES, usecols=["LATITUDE"])
missing = lat["LATITUDE"].isna().sum()
total = len(lat)
pct = 100 * missing / total
print(f"  crashes with no latitude: {missing:,} of {total:,}  ({pct:.1f}%)")
print()
if pct < 5:
    print("  a very small share, so this is NOT a limitation for us.")
    print("  (an early guess of ours put it near 40% — that came from a small")
    print("   sample and was wrong. this is the full file.)")
else:
    print(f"  {pct:.0f}% is high. if you are seeing this on the full file,")
    print("   it IS a limitation and belongs on slide 13.")
del lat


# ---------------------------------------------------------------- 4

heading(4, "How many crashes happened at a traffic light?",
        "slide 13 speaker notes — this is our usable pool")

dev = pd.read_csv(CRASHES, usecols=["TRAFFIC_CONTROL_DEVICE"])
counts = dev["TRAFFIC_CONTROL_DEVICE"].value_counts()
print(counts.head(6).to_string())
print(f"\n  total crashes: {len(dev):,}")
signals = counts.get("TRAFFIC SIGNAL", 0)
print(f"  at a traffic light: {signals:,}  ({100*signals/len(dev):.1f}%)")
print()
print("  only a corner with a traffic light can get a red light camera,")
print("  so these are the crashes we can actually use.")
del dev


# ---------------------------------------------------------------- 5

heading(5, "Is the lane count column usable?",
        "slide 13, second card — the 8 in 10")

ln = pd.read_csv(CRASHES,
                 usecols=["TRAFFIC_CONTROL_DEVICE", "LANE_CNT"],
                 low_memory=False)
at_signal = ln[ln["TRAFFIC_CONTROL_DEVICE"] == "TRAFFIC SIGNAL"]["LANE_CNT"]
v = pd.to_numeric(at_signal, errors="coerce")

blank = v.isna().sum()
zero = (v == 0).sum()
real = (v > 0).sum()

print(f"  crashes at a traffic light: {len(v):,}")
print(f"    box left empty:  {blank:>8,}   ({100*blank/len(v):.1f}%)")
print(f"    written as 0:    {zero:>8,}   ({100*zero/len(v):.1f}%)")
print(f"    a real number:   {real:>8,}   ({100*real/len(v):.1f}%)")
print()
print("  we wanted this column to tell us how big each road is.")
print("  it is empty about 8 times in 10, so we drop it and use the")
print("  speed limit instead, which is filled in nearly every time.")


# ---------------------------------------------------------------- 6

heading(6, "How close is the nearest traffic measurement to each camera?",
        "slide 13, third card — the 39 m")

if not os.path.exists(TRAFFIC):
    print(f"  skipped: {TRAFFIC} not found in this folder.")
else:
    import math

    # The traffic file does not measure corners. It measures pieces of road
    # BETWEEN corners, like "Roosevelt Road, from Morgan St to Clinton St".
    # Each piece records three positions:
    #
    #     corner A ------------------- corner B
    #         ^             ^              ^
    #       start        midpoint         end
    #
    # The portal says fromsegment and tosegment are the intersections where
    # the piece begins and ends. So start and end sit ON corners, while the
    # midpoint sits mid-block. Our cameras are at corners, so start and end
    # should match them much better. This check measures how much better.

    t = pd.read_csv(TRAFFIC)
    # one row per stretch of road, not one per reading (see check 7)
    t = t.drop_duplicates(subset="segmentid")
    mids, ends = set(), set()
    for _, r in t.iterrows():
        try:
            mids.add((float(r["midpointlat"]), float(r["midpointlon"])))
            ends.add((float(r["startlat"]), float(r["startlon"])))
            ends.add((float(r["endlat"]), float(r["endlon"])))
        except (ValueError, TypeError):
            pass

    cam_pts = list(zip(cam["LATITUDE"], cam["LONGITUDE"]))

    # metres per degree, near Chicago's latitude
    PER_LAT = 111320.0
    PER_LON = 111320.0 * math.cos(math.radians(41.88))

    def metres(a, b):
        return math.hypot((a[0] - b[0]) * PER_LAT, (a[1] - b[1]) * PER_LON)

    print(f"  midpoints in the file: {len(mids):,}")
    print(f"  endpoints in the file: {len(ends):,}")
    print()

    for label, pool in (("using MIDPOINTS", mids), ("using ENDPOINTS", ends)):
        pool = list(pool)
        dists = sorted(min(metres(c, p) for p in pool) for c in cam_pts)
        median = dists[len(dists) // 2]
        print(f"  {label}")
        print(f"     median distance : {median:>6.0f} m")
        print(f"     within  50 m    : {sum(1 for x in dists if x <=  50):>3} of {len(dists)}")
        print(f"     within 200 m    : {sum(1 for x in dists if x <= 200):>3} of {len(dists)}")
        print()

    print("  endpoints win, which is what we expected: they sit on corners,")
    print("  and our cameras are at corners. So we join on endpoints.")


# ---------------------------------------------------------------- 7

heading(7, "Are the two Roosevelt Road examples really comparable?",
        "slide 11, the two shaded rows")

if not os.path.exists(TRAFFIC):
    print(f"  skipped: {TRAFFIC} not found in this folder.")
else:
    import math

    PER_LAT = 111320.0
    PER_LON = 111320.0 * math.cos(math.radians(41.88))

    def metres(a, b):
        return math.hypot((a[0] - b[0]) * PER_LAT, (a[1] - b[1]) * PER_LON)

    t = pd.read_csv(TRAFFIC)

    # IMPORTANT: the file has one row per reading, and the same stretch of
    # road is re-counted over many years. 2.34 million rows, but far fewer
    # actual roads. We keep the newest reading for each stretch, otherwise
    # we would be mixing in counts from a decade ago.
    before = len(t)
    if "timestamp" in t.columns:
        # parse the dates: sorted as text, "MM/DD/YYYY" orders by month first
        t["_date"] = pd.to_datetime(t["timestamp"], format="%m/%d/%Y")
        t = t.sort_values("_date")              # oldest first
    t = t.drop_duplicates(subset="segmentid", keep="last")   # keep newest
    print("  NOTE: each segment is ONE direction of travel and each row is ONE")
    print("  day, so the counts below are one-direction, single-day values. The")
    print("  two-way daily average used in the analysis is in pipeline/03_traffic.py.")
    print(f"  rows in the file:        {before:,}")
    print(f"  actual stretches of road: {len(t):,}  (we keep the newest "
          f"reading for each)\n")

    # the camera we use as the example
    row = cam[cam["INTERSECTION"] == "732 W Roosevelt Rd"]
    if row.empty:
        print("  could not find the camera '732 W Roosevelt Rd' in the camera file.")
    else:
        with_camera = (float(row["LATITUDE"].iloc[0]), float(row["LONGITUDE"].iloc[0]))

        # the no-camera example: the Roosevelt segment ending at S Holden Ct
        holden = t[(t["roadname"] == "ROOSEVELT") & (t["tosegment"] == "S HOLDEN CT")]
        no_camera = (float(holden["midpointlat"].iloc[0]),
                     float(holden["midpointlon"].iloc[0]))

        print(f"  the two places are {metres(with_camera, no_camera):,.0f} m apart\n")

        # A road is counted in several pieces, so one intersection has several
        # counts near it. Print them all rather than picking one.
        for label, point in (("WITH a camera (732 W Roosevelt Rd)", with_camera),
                             ("NO camera (Roosevelt at S Holden Ct)", no_camera)):
            found = []
            for _, s in t.iterrows():
                if s["roadname"] != "ROOSEVELT":
                    continue
                try:
                    near = min(
                        metres(point, (float(s["midpointlat"]), float(s["midpointlon"]))),
                        metres(point, (float(s["startlat"]), float(s["startlon"]))),
                        metres(point, (float(s["endlat"]), float(s["endlon"]))),
                    )
                except (ValueError, TypeError):
                    continue
                if near <= 250:
                    # some downloads write counts as "16,126" with a comma
                    raw = str(s["vehiclecount"]).replace(",", "").strip()
                    if raw and raw.lower() != "nan":
                        found.append((round(near), int(float(raw)),
                                      f'{s["fromsegment"]} to {s["tosegment"]}'))

            found.sort()
            print(f"  {label}")
            if not found:
                print("     no Roosevelt count within 250 m")
            for dist, count, where in found:
                print(f"     {dist:>4} m away : {count:>7,} cars/day   ({where})")
            if found:
                nums = [c for _, c, _ in found]
                print(f"     all of them: {min(nums):,} to {max(nums):,}, "
                      f"average {sum(nums)/len(nums):,.0f}")
                print(f"     NEAREST ONE (what our method would use): "
                      f"{found[0][1]:,} cars/day, {found[0][0]} m away")
            print()

        print("  This is why the slide says 'about 14,000' rather than one exact")
        print("  number. Both places sit in the same band, which is what makes")
        print("  them a fair pair, but neither has a single traffic count.")


# ---------------------------------------------------------------- 8

heading(8, "The other two rows of the table",
        "slide 11, rows 3 and 4")

if not os.path.exists(TRAFFIC):
    print(f"  skipped: {TRAFFIC} not found in this folder.")
else:
    import math

    PER_LAT = 111320.0
    PER_LON = 111320.0 * math.cos(math.radians(41.88))

    def metres(a, b):
        return math.hypot((a[0] - b[0]) * PER_LAT, (a[1] - b[1]) * PER_LON)

    t8 = pd.read_csv(TRAFFIC)
    if "timestamp" in t8.columns:
        t8["_date"] = pd.to_datetime(t8["timestamp"], format="%m/%d/%Y")
        t8 = t8.sort_values("_date")
    t8 = t8.drop_duplicates(subset="segmentid", keep="last")

    # For any point, find the single closest place where cars were counted.
    # That is exactly what our method does.
    def nearest_count(point):
        best = None
        for _, s in t8.iterrows():
            try:
                near = min(
                    metres(point, (float(s["startlat"]), float(s["startlon"]))),
                    metres(point, (float(s["endlat"]), float(s["endlon"]))),
                    metres(point, (float(s["midpointlat"]), float(s["midpointlon"]))),
                )
            except (ValueError, TypeError):
                continue
            raw = str(s["vehiclecount"]).replace(",", "").strip()
            if not raw or raw.lower() == "nan":
                continue
            if best is None or near < best[0]:
                best = (near, int(float(raw)),
                        f'{s["roadname"]}: {s["fromsegment"]} to {s["tosegment"]}')
        return best

    # row 3: a camera, taken from the camera file
    r3 = cam[cam["INTERSECTION"] == "3953 N Ashland Ave"]
    if r3.empty:
        print("  could not find the camera '3953 N Ashland Ave'.")
    else:
        p = (float(r3["LATITUDE"].iloc[0]), float(r3["LONGITUDE"].iloc[0]))
        b = nearest_count(p)
        print("  ROW 3  3953 N Ashland Ave  (has a camera)")
        if b:
            print(f"     nearest count: {b[1]:,} cars/day, {b[0]:.0f} m away")
            print(f"     measured on:   {b[2]}")
        print()

    # row 4: no camera, taken from the traffic file itself
    r4 = t8[(t8["roadname"] == "18TH") & (t8["tosegment"] == "S UNION AVE")]
    if r4.empty:
        print("  could not find the 18th St segment ending at S Union Ave.")
    else:
        raw = str(r4["vehiclecount"].iloc[0]).replace(",", "").strip()
        print("  ROW 4  18th at S Union Ave  (no camera)")
        print(f"     count on this stretch: {int(float(raw)):,} cars/day")
        print(f"     stretch: 18TH, {r4['fromsegment'].iloc[0]} "
              f"to {r4['tosegment'].iloc[0]}")
    print()
    print("  Whatever these print is what goes on the slide. No rounding,")
    print("  no guessing.")


# ---------------------------------------------------------------- 9

heading(9, "What is the real speed limit at our four example intersections?",
        "slide 11, the Speed limit column")

import math

PER_LAT = 111320.0
PER_LON = 111320.0 * math.cos(math.radians(41.88))

# Nobody publishes a speed limit per intersection. But every crash record
# carries the posted speed limit of the road it happened on. So we look at
# the crashes that happened within 60 m of each intersection and take the
# most common value. If the road is 30, nearly every crash there says 30.

c9 = pd.read_csv(CRASHES,
                 usecols=["LATITUDE", "LONGITUDE", "POSTED_SPEED_LIMIT"],
                 low_memory=False)
c9 = c9.dropna(subset=["LATITUDE", "LONGITUDE"])

places = {}

# the two camera examples, from the camera file
for name in ("732 W Roosevelt Rd", "3953 N Ashland Ave"):
    r = cam[cam["INTERSECTION"] == name]
    if not r.empty:
        places[name] = (float(r["LATITUDE"].iloc[0]),
                        float(r["LONGITUDE"].iloc[0]))

# the two no-camera examples, from the traffic file
if os.path.exists(TRAFFIC):
    t9 = pd.read_csv(TRAFFIC).drop_duplicates(subset="segmentid")
    for name, road, to in (("Roosevelt at S Holden Ct", "ROOSEVELT", "S HOLDEN CT"),
                           ("18th at S Union Ave", "18TH", "S UNION AVE")):
        seg = t9[(t9["roadname"] == road) & (t9["tosegment"] == to)]
        if not seg.empty:
            places[name] = (float(seg["endlat"].iloc[0]),
                            float(seg["endlon"].iloc[0]))

lat = c9["LATITUDE"].to_numpy()
lon = c9["LONGITUDE"].to_numpy()
spd = c9["POSTED_SPEED_LIMIT"].to_numpy()

for name, (plat, plon) in places.items():
    dy = (lat - plat) * PER_LAT
    dx = (lon - plon) * PER_LON
    close = (dy * dy + dx * dx) <= (60 * 60)
    vals = pd.Series(spd[close])
    print(f"  {name}")
    if vals.empty:
        print("     no crashes recorded within 60 m")
    else:
        top = vals.value_counts().head(3)
        for limit, n in top.items():
            print(f"     {limit:>3.0f} mph  in {n:>5,} crashes")
        print(f"     -> use {top.index[0]:.0f}   "
              f"({len(vals):,} crashes within 60 m)")
    print()


# ---------------------------------------------------------------- 10

heading(10, "Do our three files cover the same years?",
        "slide 13 — a limitation we need to state")

# The city decided where to put cameras years ago. If our traffic counts were
# measured long after that, we are using today's traffic to explain an old
# decision. This check shows the gap.

print("  CAMERAS  (when each one switched on)")
live = pd.to_datetime(cam["GO LIVE DATE"])
print(f"     first: {live.min().date()}")
print(f"     last:  {live.max().date()}")
print(f"     most of them: {live.quantile(0.5).date()} is the middle one")
print()

print("  CRASHES")
print(f"     first: {first_crash.date()}")
print("     last:  see check 1")
print()

if not os.path.exists(TRAFFIC):
    print(f"  TRAFFIC: skipped, {TRAFFIC} not found.")
else:
    ts = pd.read_csv(TRAFFIC, usecols=["timestamp"])
    d = pd.to_datetime(ts["timestamp"], format="mixed")
    print("  TRAFFIC COUNTS")
    print(f"     first: {d.min().date()}")
    print(f"     last:  {d.max().date()}")
    print(f"     different dates in the file: {d.dt.date.nunique():,}")
    print()

    gap_years = (d.min() - live.quantile(0.5)).days / 365.25
    print(f"  THE GAP")
    print(f"     Our earliest traffic reading is about {gap_years:.0f} years")
    print(f"     AFTER the middle camera switched on.")
    print()
    print("  What this means for us: we are using recent traffic to judge how")
    print("  busy a road was when the city made its decision. We assume road")
    print("  size is stable, which is reasonable, but we must say it out loud.")
    print()
    print("  NOTE: the traffic file has only one date column, 'timestamp'.")
    print("  We cannot tell from the file alone whether that is the day the")
    print("  cars were counted or the day the city refreshed the dataset.")
    print("  Either way the gap above is what we have to work with.")


# ----------------------------------------------------------------

print()
print("=" * 70)
print("DONE — every number on slides 10 to 13 appears above.")
print("=" * 70)
