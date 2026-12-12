# Agent instructions

Static site (`index.html` + Chart.js from a CDN, no build step) comparing estimated submitted vs.
measured published articles in Q1+Q2 journals, world and Colombia, 2000–2025 plus January–November 2026
(vs. January–November 2025).
Published on GitHub Pages. The page reads `data/series.js`; never edit that file by hand.

## Data pipeline

Run from the repository root, in this order:

```sh
python3 scripts/build_sjr.py                 # SCImago CSVs -> data/interim/sjr_q12.json
python3 scripts/fetch_openalex.py co         # Colombia counts per journal ISSN (needs API key)
python3 scripts/fetch_openalex.py world-partial  # World Jan..PARTIAL_MONTH of 2025 and 2026 (needs API key)
python3 scripts/build_series.py              # -> data/series.js (what the page loads)
```

- `data/raw/sjr/scimagojr_YYYY.csv`: SCImago "Download data" exports, 2000–2025, git-ignored.
  SCImago blocks automated downloads (Cloudflare); the user downloads them manually from
  `https://www.scimagojr.com/journalrank.php?out=xls&year=YYYY`. Do not try to bypass the check.
- `data/raw/openalex/*.json`: cached OpenAlex responses. A cached period is never fetched again;
  delete its file to refresh it.
- Partial-year window: `PARTIAL_MONTH` in `scripts/fetch_openalex.py` (currently 11 = January–November).
  Recent months stay under-indexed in OpenAlex for weeks: before moving it, compare monthly counts of
  the new month against the same month of the previous year, and update the indexing-lag sentence
  (`data-f="lag"` in `index.html`). The world partial window costs ~1,600 requests.
- Published counts are measured; submitted counts are estimates (published ÷ assumed acceptance rate).
  Keep that distinction visible on the page.

## OpenAlex API key

The key is personal and shared by every session and agent through one per-user file:

```
~/.config/openalex/api_key        # key only, no "KEY=" prefix, mode 600
```

`scripts/fetch_openalex.py` looks for it in this order: `OPENALEX_API_KEY` environment variable,
then `~/.config/openalex/api_key` (or `$XDG_CONFIG_HOME/openalex/api_key`), then an
`OPENALEX_API_KEY=...` line in the project's `.env`.

- Never print, log, commit or paste the key, and never put it in a URL you show or in a file inside
  the repository other than the git-ignored `.env`.
- If the key is missing, ask the user to create one at https://openalex.org/settings/api-key and save it:
  `mkdir -p ~/.config/openalex && printf '%s' 'KEY' > ~/.config/openalex/api_key && chmod 600 ~/.config/openalex/api_key`.
  Do not request a key on the user's behalf.
- The key has a daily budget; the script stops before exhausting it and resumes from cache on the next run.

## Conventions

- Code, comments and commit messages in English; page copy in Spanish.
- Conventional commits, without AI attribution lines.
