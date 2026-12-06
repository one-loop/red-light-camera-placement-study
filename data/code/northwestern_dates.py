"""
northwestern_dates.py  —  install dates for camera sites, including removed
                          ones, from the 2017 Northwestern study

WHY THIS FILE EXISTS
  The city's portal gives a go-live date only for cameras still running, so
  every removed site has no install year. The Northwestern University
  Transportation Center study (Mahmassani et al., "Chicago Red Light Camera
  Enforcement: Best Practices & Program Road Map", January 2017) lists, for
  the cameras it analysed, each camera's commissioning date ("Com. Date") and
  decommissioning date ("Decom. Date"): Tables 4.1.2 to 4.1.5, pp. 4-48 to
  4-52. That gives real install dates for many removed sites.

  The study only analysed cameras commissioned in 2008-2009 (it compares
  crashes in 2005-07 with 2010-12), so it does not cover every site.

HOW IT WORKS
  pdftotext -layout turns the PDF into text. Each table row starts with a
  camera code (CG-...). A few intersection names wrap onto the lines above
  and below the row; those are joined. Rows are collapsed to one line per
  intersection (earliest commissioning date), with the same match_key as
  camera_history.csv (lowercased, street names sorted).

  One three-way corner is named differently: the study's "Kimball and
  McCormick" and "Lincoln and McCormick" cameras are the corner CDOT lists
  as "Kimball & Lincoln".

TO RUN
      python3 northwestern_dates.py path/to/RLC-Report-Web.pdf
  Needs pdftotext (poppler: brew install poppler, or apt install poppler-utils).

WHAT IT WRITES
  nw_install_dates.csv (next to this file): match_key, nw_name, cameras,
  nw_com_date (earliest), nw_decom (decommissioning dates listed)
"""

import os
import re
import subprocess
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
pdf = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "sources", "RLC-Report-Web.pdf")
text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True,
                      check=True).stdout.split("\n")

ROW = re.compile(r"^(CG-\S+)\s+(.*?)\s{2,}(\S+)\s+(\d)\s+(\d{1,2}/\d{1,2}/\d{4})\s+"
                 r"(Still Active|\d{1,2}/\d{1,2}/\d{4})")
ALIAS = {"kimball & mccormick": "kimball & lincoln", "lincoln & mccormick": "kimball & lincoln"}

rows = []
for i, line in enumerate(text):
    m = ROW.match(line.strip())
    if not m:
        continue
    camera, name, approach, _, com, decom = m.groups()
    if " and " not in name:                      # name wrapped above and below the row
        name = f"{text[i - 1].strip()} {text[i + 1].strip()}".strip()
    rows.append({"camera": camera, "nw_name": name, "approach": approach,
                 "com": pd.to_datetime(com, format="%m/%d/%Y"), "decom": decom})
d = pd.DataFrame(rows)
assert len(d) == sum(line.strip().startswith("CG-") for line in text), "a camera row was not read"


def match_key(name):
    key = " & ".join(sorted(p.strip().lower() for p in re.split(r"\s+and\s+", name)))
    return ALIAS.get(key, key)


d["match_key"] = d["nw_name"].map(match_key)
out = (d.groupby("match_key")
         .agg(nw_name=("nw_name", "first"), cameras=("camera", "count"),
              nw_com_date=("com", "min"),
              nw_decom=("decom", lambda x: ", ".join(sorted(set(x)))))
         .reset_index())
out["nw_com_date"] = out["nw_com_date"].dt.date.astype(str)
out.to_csv(os.path.join(HERE, "nw_install_dates.csv"), index=False)
print(f"{len(d)} cameras at {len(out)} intersections, commissioned "
      f"{d.com.min():%m/%Y} to {d.com.max():%m/%Y} -> nw_install_dates.csv")
