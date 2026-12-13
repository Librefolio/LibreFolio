---
title: "Download statistics: a daily reading of the GHCR pages kept on a data branch, shown live on the docs home only when read and fresh"
category: decision
status: resolved
date: 2026-12-09
tags: [docs, mkdocs, home, ci, github-actions, ghcr, statistics, privacy, release-1.4]
related:
  - decisions/docs-home-badges-match-project-site
  - concepts/ci-release-pipeline
  - decisions/release-image-tags-latest-light
  - sources/project88-docs-style-site-weight-2026-12
---

# Decision: download numbers from the `stats` branch

## Context

The developer wanted to see how many times the Docker image is downloaded, over time, and to show it on the README and
on the documentation home. **GitHub has no API for the download count of a container package**: the numbers exist only
in the HTML of the public package pages, and GitHub keeps only the last 30 days of daily counts.

## Decision

**Collect (04/12/2026).** A workflow, `.github/workflows/download-stats.yml`, runs daily at 23:30 (Europe/Rome) and on
demand. `scripts/download_stats/ghcr_stats.py`, standard library only, reads anonymously:

- the package page (the total, and each of the last 30 days);
- the version pages (one cumulative counter per manifest digest, not per tag);
- each release image's page once (publication time, the digest of every platform);
- the star history from the public REST API.

It writes nothing unless the whole reading parsed and is consistent. `render.py` draws the SVG charts (per day, per
version, stars + downloads; light and dark; a compact variant for two charts side by side in the README). Everything
goes to **`stats`, an orphan branch that holds data only**, committed and pushed by the workflow, never forced: a
rejected push means someone else wrote the branch, and the next run catches up. Scheduled runs do nothing until the
repository variable `DOWNLOAD_STATS` is `true`. «A download» is what GitHub counts on a manifest: not an install; CI
jobs, update checkers and bots are in it. The developer chose GitHub's number as the download (04/12/2026).

**Show (09/12/2026).** `mkdocs_src/docs/javascripts/home-stats.js` fills the *Stay updated?* box of the home:

- downloads from `data/totals.csv` and `data/daily.csv` of the `stats` branch on `raw.githubusercontent.com` (~1 KB,
  CORS open), columns read **by name**; Watch and Star from `api.github.com`;
- «last 30 days» is the sum of the last 30 **closed** days (`complete=yes`): the open day is neither drawn nor summed;
- `fetch` with `credentials: 'omit'`, `referrerPolicy: 'no-referrer'`, a 6 s timeout, started only when the box comes
  within 600 px of the screen;
- **nothing is ever invented**: the strip starts `hidden` and is shown only with valid numbers. Offline, a blocked
  request, an HTTP error, a changed CSV, or a reading **older than 14 days** (the workflow stopped) leave the box as it
  was, with no numbers and no «0»;
- counters rise and 30 bars grow once, when half the box is on screen; `prefers-reduced-motion: reduce` shows the final
  values at once; numbers and dates use the page's language (`Intl`); the text lives in each language's `index.*.md`.

**Read everywhere** (developer, 09/12/2026): on the public site and inside a self-hosted instance alike. The `/mkdocs/`
path has no `connect-src` in its CSP, so the request works in-app; the trade-off is a request from the visitor's
browser to GitHub, which the in-app guide already made for Watch/Star and for missing gallery shots. The rejected
alternatives: read only on the public site, or bake the numbers into the build (they would age inside the Docker image
while looking current).

## Consequences

- The data updates daily without a docs deploy; the box itself reaches the public site with the next stable release
  (or a manual deploy from `main`).
- The style and script of the box, formerly copied into four home pages, are one script and one stylesheet.
- The first run back-fills the last 30 days GitHub still shows; nothing older can be recovered.
- `selftest.py` is not in `./dev.py test`; the workflow runs it before each reading.

## Links

- Commits: `da56be2a8` (workflow and scripts), `4af0cc39e`, `66cad8ecc` (charts), `3f6ff81ec` (live box on the home).

## Source files

| Role | Path |
|------|------|
| Daily workflow | `.github/workflows/download-stats.yml` |
| Reading of the GHCR pages | `scripts/download_stats/ghcr_stats.py` |
| Charts | `scripts/download_stats/render.py` |
| Self-test | `scripts/download_stats/selftest.py` |
| Home box script | `mkdocs_src/docs/javascripts/home-stats.js` |
| Home box styles | `mkdocs_src/docs/stylesheets/home-custom.css` |
| Home page (en) | `mkdocs_src/docs/index.en.md` |
