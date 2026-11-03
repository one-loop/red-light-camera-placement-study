"""
checks_2006.py  —  proof for the 2006 traffic dataset

WHY THIS FILE EXISTS
  We swapped today's traffic counts for the city's 2006 study, because the
  2006 counts came before most cameras and were not produced by cameras.
  This script proves that swap works. Every number it prints can go on a
  slide or be said out loud in class.

TO RUN
  Put this file in the same folder as the two CSVs, then:
      python3 checks_2006.py

RESULTS WE GOT ON 29 SEPTEMBER 2026
  11. the file ................. 1,279 rows, 9 columns, counted Feb 2006 to Jun 2007
  12. camera coverage .......... all 300 matched, median 194 m, worst 892 m
                                 (nearest count on ANY street; the own-street
                                  version added on 3 Nov 2026 is lower)
  13. is comparison possible ... yes: 117 camera points and 735 control points
                                 overlap between 10,600 and 33,220 cars/day
  14. timing ................... 226 of 300 cameras went live AFTER the counts
"""

import math
import os
import sys
import pandas as pd

# ---------------------------------------------------------------- FILES

import glob as _glob
# newest download of the 2006 study in this folder, whatever its date stamp
_found = sorted(_glob.glob("Average_Daily_Traffic_Counts_-_2006_Study_-_Historical_*.csv"))
TRAFFIC = _found[-1] if _found else "Average_Daily_Traffic_Counts_-_2006_Study_-_Historical_20261102.csv"
CAMERAS = "Red_Light_Camera_Locations_20260920.csv"

for path in (TRAFFIC, CAMERAS):
    if not os.path.exists(path):
        sys.exit(f"Cannot find {path}\n"
                 f"Put this script in the same folder as the CSVs, or change "
                 f"the filename at the top of this file.")

# metres per degree, near Chicago's latitude
PER_LAT = 111320.0
PER_LON = 111320.0 * math.cos(math.radians(41.88))

NEAR = 250          # what we count as "at the same place"


def heading(n, title, used_on):
    print()
    print("=" * 70)
    print(f"CHECK {n} — {title}")
    print(f"used on: {used_on}")
    print("=" * 70)


# ---------------------------------------------------------------- load

t = pd.read_csv(TRAFFIC)
t.columns = [c.strip() for c in t.columns]

# the volume column is written with commas, like "17,300"
volume = pd.to_numeric(
    t["Total Passing Vehicle Volume"].astype(str).str.replace(",", ""),
    errors="coerce")

cam = pd.read_csv(CAMERAS)
cam.columns = [c.upper() for c in cam.columns]
live = pd.to_datetime(cam["GO LIVE DATE"])

camera_points = [(float(r.LATITUDE), float(r.LONGITUDE))
                 for r in cam.itertuples()]
count_points = list(zip(t["Latitude"].astype(float),
                        t["Longitude"].astype(float),
                        volume))


def metres(lat1, lon1, lat2, lon2):
    return math.hypot((lat1 - lat2) * PER_LAT, (lon1 - lon2) * PER_LON)


# ---------------------------------------------------------------- 11

heading(11, "What is actually in the 2006 file?",
        "slide 11 and 12 — the 1,279 rows and 9 columns")

print(f"  rows:    {len(t):,}")
print(f"  columns: {len(t.columns)}")
print()
counted = pd.to_datetime(t["Date of Count"], format="mixed")
print(f"  counted from {counted.min().date()} to {counted.max().date()}")
print(f"  by year: {counted.dt.year.value_counts().sort_index().to_dict()}")
print()
print(f"  cars per day: lowest {volume.min():,.0f}, "
      f"middle {volume.median():,.0f}, highest {volume.max():,.0f}")
print(f"  rows with no number: {volume.isna().sum()}")
print()
print("  note: this file has a real 'Date of Count' column, so we can prove")
print("  when each number was measured rather than trusting the file's title.")


# ---------------------------------------------------------------- 12

heading(12, "Does every camera have a 2006 count near it?",
        "slide 15 — 'locations we have to approximate'")

distances = []
for lat, lon in camera_points:
    distances.append(min(metres(lat, lon, a, b) for a, b, _ in count_points))
distances.sort()

print(f"  median distance: {distances[len(distances)//2]:,.0f} m")
for limit in (100, 150, 200, 250, 400, 500, 800, 1000):
    n = sum(1 for d in distances if d <= limit)
    print(f"  within {limit:>4} m: {n:>3} of 300   ({100*n/300:.0f}%)")
print(f"  worst case:     {distances[-1]:,.0f} m")
print()
# The numbers above use the nearest count on ANY street. A count on a side
# street says nothing about the camera's road, so also measure the nearest
# count on the camera's OWN street (the street in its address).
import re as _re


def _base(name):
    n = str(name).upper().replace(".", "")
    n = _re.sub(r"^\d+\s+", "", n)                      # house number
    n = _re.sub(r"^(N|S|E|W)\s+", "", n)                 # direction
    n = _re.sub(r"\s+(AVE|AVENUE|ST|STREET|RD|ROAD|BLVD|DR|DRIVE|PKWY|HWY)$", "", n)
    return " ".join(n.split())


t_base = t["Street"].map(_base)
own = []
for r in cam.itertuples():
    same = t_base == _base(r.INTERSECTION)
    if same.any():
        own.append(min(metres(r.LATITUDE, r.LONGITUDE, a, b)
                       for a, b in zip(t.loc[same, "Latitude"], t.loc[same, "Longitude"])))
    else:
        own.append(float("inf"))
own.sort()
print()
print("  same check, but only counts on the camera's OWN street:")
print(f"  median distance: {own[len(own)//2]:,.0f} m")
for limit in (200, 400, 800):
    n = sum(1 for d in own if d <= limit)
    print(f"  within {limit:>4} m: {n:>3} of 300   ({100*n/300:.0f}%)")
print(f"  no count on that street at all: {sum(1 for d in own if d == float('inf'))}")
print()
print("  every camera finds a count. With today's counts the median was 36 m,")
print("  so this is less precise. That is the price of using data from the")
print("  right time period, and we say so on the limitations slide.")


# ---------------------------------------------------------------- 13

heading(13, "Is the comparison actually possible?",
        "slide 14 and 16 — the whole design rests on this")

# Split the count points into two groups: those at a camera, and those not.
# The second group is where our comparison intersections will come from.
at_camera, no_camera = [], []
for lat, lon, v in count_points:
    nearest = min(metres(lat, lon, a, b) for a, b in camera_points)
    (at_camera if nearest <= NEAR else no_camera).append(v)

a = pd.Series(at_camera).dropna()
b = pd.Series(no_camera).dropna()

print(f"  count points within {NEAR} m of a camera : {len(a):>5}")
print(f"  count points further away (controls)  : {len(b):>5}")
print()
print("                          at a camera      no camera")
for label, q in (("10th percentile", .10), ("25th percentile", .25),
                 ("median", .50), ("75th percentile", .75),
                 ("90th percentile", .90)):
    print(f"  {label:<20} {a.quantile(q):>10,.0f} {b.quantile(q):>14,.0f}")
print()
print("  FIRST FINDING: camera locations are busier. That is our confounder,")
print("  and this is the proof it is real, not something we invented.")
print()

low = max(a.quantile(.10), b.quantile(.10))
high = min(a.quantile(.90), b.quantile(.90))
in_a = ((a >= low) & (a <= high)).sum()
in_b = ((b >= low) & (b <= high)).sum()

print(f"  OVERLAP BAND: {low:,.0f} to {high:,.0f} cars per day")
print(f"     camera locations in it : {in_a:>4} of {len(a)}")
print(f"     control locations in it: {in_b:>4} of {len(b)}")
print()
print("  SECOND FINDING: the two groups overlap heavily. Inside that band we")
print("  can pair a camera location with control locations carrying the same")
print("  traffic. Without this overlap the project could not run at all.")


# ---------------------------------------------------------------- 14

heading(14, "Were the counts taken before the cameras?",
        "slide 11 and 14 — why we switched to this file")

first_count, last_count = counted.min(), counted.max()
before = (live < first_count).sum()
after = (live > last_count).sum()

print(f"  counts run {first_count.date()} to {last_count.date()}")
print()
print(f"  cameras live BEFORE the counts started: {before:>3} of 300")
print(f"  cameras live AFTER the counts finished: {after:>3} of 300")
print(f"  cameras live during the count period:  {300-before-after:>3} of 300")
print()
print(f"  So for {after} cameras the traffic was measured while the")
print("  intersection still had no camera. That is what we want: the road as")
print("  the city saw it when deciding.")
print()
print(f"  For the other {before} cameras the camera already existed when the")
print("  cars were counted. Our robustness check that keeps only the 2007 to")
print("  2011 cameras removes all of those.")


# ----------------------------------------------------------------

print()
print("=" * 70)
print("DONE — every 2006 number we claim appears above.")
print("=" * 70)
