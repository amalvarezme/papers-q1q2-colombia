"""Extract Q1+Q2 journals per Scopus ASJC area and year from SCImago (SJR) rankings.

Input : data/raw/sjr/scimagojr_YYYY.csv (SCImago "Download data", one file per year)
Output: data/interim/sjr_q12.json
  {
    "years": [...],
    "areas": [...],
    "world_docs": {area: {year: total_docs}},     # Scopus documents in Q1/Q2 journals
    "journals":   {year: [[[issn, ...], [area, ...]], ...]}   # Q1/Q2 journals and their areas
  }

A journal counts for an area in a given year when at least one of its categories that
belongs to that area is ranked Q1 or Q2 in that year's SJR edition. Only sources of type
"journal" are used. Categories are mapped to areas using journals that list a single area.
"""
import collections
import csv
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "sjr")
OUT = os.path.join(ROOT, "data", "interim", "sjr_q12.json")
CAT_RE = re.compile(r"^(.*) \((Q[1-4])\)$")
# Categories that only appear in multi-area journals, mapped by their ASJC code.
MANUAL_CAT_AREA = {
    "Chemical Health and Safety": "Chemical Engineering",          # ASJC 1504
    "Pathophysiology": "Medicine",                                 # ASJC 2734
    "Medical Assisting and Transcription": "Health Professions",   # ASJC 3606
    "Medical Terminology": "Health Professions",                   # ASJC 3607
    "Respiratory Care": "Health Professions",                      # ASJC 3612
}


def read_year(path):
    year = int(re.search(r"(\d{4})", os.path.basename(path)).group(1))
    with open(path, encoding="utf-8-sig") as fh:
        rows = csv.reader(fh, delimiter=";")
        header = next(rows)
        idx = {name: i for i, name in enumerate(header)}
        docs_col = idx[f"Total Docs. ({year})"]
        out = []
        for row in rows:
            if row[idx["Type"]] != "journal":
                continue
            cats = []
            for part in row[idx["Categories"]].split(";"):
                m = CAT_RE.match(part.strip())
                if m:
                    cats.append((m.group(1), m.group(2)))
            out.append({
                "issns": [s.strip() for s in row[idx["Issn"]].split(",") if s.strip() and s.strip() != "-"],
                "docs": int(row[docs_col] or 0),
                "cats": cats,
                "areas": [a.strip() for a in row[header.index("Areas")].split(";") if a.strip()],
            })
    return year, out


def main():
    data = dict(read_year(p) for p in sorted(glob.glob(os.path.join(RAW, "scimagojr_*.csv"))))

    # Category -> area, learned from single-area journals in every edition.
    cat_area = collections.defaultdict(collections.Counter)
    for rows in data.values():
        for j in rows:
            if len(j["areas"]) == 1:
                for cat, _ in j["cats"]:
                    cat_area[cat][j["areas"][0]] += 1
    cat_area = {c: cnt.most_common(1)[0][0] for c, cnt in cat_area.items()}
    cat_area.update(MANUAL_CAT_AREA)

    world = collections.defaultdict(dict)
    journals = {}
    unmapped = collections.Counter()
    for year, rows in sorted(data.items()):
        totals = collections.Counter()
        jlist = []
        for j in rows:
            q12 = set()
            for cat, q in j["cats"]:
                area = cat_area.get(cat)
                if area is None:
                    unmapped[cat] += 1
                    continue
                if area in j["areas"] and q in ("Q1", "Q2"):
                    q12.add(area)
            if not q12:
                continue
            for area in q12:
                totals[area] += j["docs"]
            if j["issns"]:
                jlist.append([[i.upper() for i in j["issns"]], sorted(q12)])
        journals[year] = jlist
        for area, n in totals.items():
            world[area][year] = n

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        json.dump({
            "years": sorted(data),
            "areas": sorted(world),
            "world_docs": world,
            "journals": journals,
            "unmapped_categories": dict(unmapped.most_common()),
        }, fh)
    print(f"years={min(data)}-{max(data)} areas={len(world)} unmapped={len(unmapped)}")


if __name__ == "__main__":
    main()
