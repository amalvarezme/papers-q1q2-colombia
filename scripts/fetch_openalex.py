"""Download measured article counts per journal ISSN from OpenAlex.

For each scope and period, counts works of type "article" grouped by the ISSN of their
primary location (the journal). Results are cached in data/raw/openalex/<scope>_<period>.json
so an interrupted run resumes without spending requests again.

Usage:
  python3 scripts/fetch_openalex.py co              # Colombia: 2000..2025 and Jan..PARTIAL_MONTH of 2025, 2026
  python3 scripts/fetch_openalex.py world-partial   # World: Jan..PARTIAL_MONTH of 2025 and 2026
Requires a free OpenAlex API key (cursor paging of group_by results needs one). It is read
from OPENALEX_API_KEY, then ~/.config/openalex/api_key (per user, shared by every session and
agent), then a git-ignored .env in the project root. See AGENTS.md.
"""
import calendar
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "raw", "openalex")
API = "https://api.openalex.org/works"
# Partial-year window compared across years: January 1 to the end of this month.
# Recent months are under-indexed for a few weeks; check monthly counts before moving it.
PARTIAL_MONTH = 11
PARTIAL_YEARS = (2025, 2026)
MIN_REMAINING = 20   # stop before exhausting the shared daily budget

SCOPES = {
    "co": "authorships.institutions.country_code:CO,",
    "world": "",
}


def user_key_file():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "openalex", "api_key")


def load_key():
    """Find the OpenAlex key, first match wins:
    1. OPENALEX_API_KEY environment variable;
    2. per-user file ~/.config/openalex/api_key (shared by every session and agent);
    3. OPENALEX_API_KEY=... line in the project's git-ignored .env."""
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if not key and os.path.exists(user_key_file()):
        key = open(user_key_file()).read().strip()
    env = os.path.join(ROOT, ".env")
    if not key and os.path.exists(env):
        for line in open(env):
            if line.startswith("OPENALEX_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"\'')
    if not key:
        raise SystemExit(
            "Missing OpenAlex API key. Get a free one at https://openalex.org/settings/api-key and save it with:\n"
            f"  mkdir -p {os.path.dirname(user_key_file())} && printf '%s' 'YOUR_KEY' > {user_key_file()} && chmod 600 {user_key_file()}"
        )
    return key


def partial_period(year):
    return f"{year}-M{PARTIAL_MONTH:02d}"          # e.g. 2026-M11 = Jan 1 .. Nov 30, 2026


def period_filter(period):
    m = re.fullmatch(r"(\d{4})-M(\d{2})", period)
    if m:
        y, month = int(m.group(1)), int(m.group(2))
        last = calendar.monthrange(y, month)[1]
        return f"from_publication_date:{y}-01-01,to_publication_date:{y}-{month:02d}-{last}"
    return f"publication_year:{period}"


def get(params):
    params = {**params, "api_key": load_key()}
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                remaining = int(resp.headers.get("X-RateLimit-Remaining", "999999"))
                return json.load(resp), remaining
        except urllib.error.HTTPError as err:
            if err.code == 429:
                raise SystemExit("OpenAlex daily budget exhausted (HTTP 429); rerun later.")
            if err.code >= 500 and attempt < 4:
                time.sleep(2 ** attempt)
                continue
            raise
        except urllib.error.URLError:
            if attempt < 4:
                time.sleep(2 ** attempt)
                continue
            raise


def fetch(scope, period):
    path = os.path.join(CACHE, f"{scope}_{period}.json")
    if os.path.exists(path):
        return
    flt = f"{SCOPES[scope]}type:article,primary_location.source.has_issn:true,{period_filter(period)}"
    counts, cursor, pages = {}, "*", 0
    while cursor:
        data, remaining = get({"filter": flt, "group_by": "primary_location.source.issn",
                               "per_page": 200, "cursor": cursor})
        for g in data["group_by"]:
            counts[g["key"]] = g["count"]
        cursor = data["meta"].get("next_cursor")
        pages += 1
        if remaining < MIN_REMAINING and cursor:
            raise SystemExit(f"Stopping {scope} {period}: only {remaining} requests left today.")
        time.sleep(0.15)
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "w") as fh:
        json.dump({"filter": flt, "fetched": time.strftime("%Y-%m-%d"), "counts": counts}, fh)
    print(f"{scope} {period}: {len(counts)} ISSNs, {pages} pages, {remaining} requests left")


def main():
    job = sys.argv[1] if len(sys.argv) > 1 else "co"
    if job == "co":
        periods = [str(y) for y in range(2000, 2026)] + [partial_period(y) for y in PARTIAL_YEARS]
        for p in periods:
            fetch("co", p)
    elif job == "world-partial":
        for p in (partial_period(y) for y in PARTIAL_YEARS):
            fetch("world", p)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
