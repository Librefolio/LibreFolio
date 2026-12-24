---
title: "Projects 84 and 88, F-3 and the download statistics — documentation and its style in release 1.4"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/88_docsStyle/
tags: [docs, mkdocs, docs-style, i18n, aphra, docker, webp, emoji, fonts, statistics, release-1.4, project-84, project-88]
related:
  - decisions/docs-style-photo-of-today-short-pages
  - concepts/docs-page-split-keeps-addresses
  - decisions/docs-site-html-one-menu-per-language
  - problems/hreflang-alternates-left-the-site-folder
  - decisions/lf-emoji-self-hosted-subset
  - decisions/default-avatars-webp-in-image
  - decisions/docs-home-download-stats-from-stats-branch
  - concepts/manual-audit-cheap-swarm-strong-fixers
  - decisions/doc-translations-light-now-aphra-at-release-end
---

# Source: documentation and its style in 1.4

## Summary

Release 1.4 reworked the documentation on three fronts. **Weight** (project 84, 24/11/2026): the Docker image and the
built site were measured; the default avatars became WebP in the image, and the site's HTML went from 387 MB to about
55 MB through three build hooks. **Truth** (task F-3, 04/12 and 09–10/12/2026): every manual page was checked against
the code by a swarm of light agents and fixed by stronger ones, some 450 statements in all. **Style** (project 88,
09–10/12/2026): the developer found the recent pages too long and full of history; the rules became the `docs-style`
skill, the worst user pages were split, and the English-only developer manual was rewritten from 144 pages into 471
short files. Alongside: a self-hosted emoji font shared by the app and the guide, and a daily reading of the GHCR
download counters shown on the docs home. Project 60 (11/11/2026) was a smaller lane of developer-page fixes and
gallery shots, plus the admin backup quick start.

## Key Takeaways

- The guide is a photo of today: no history, no internal codes, short blocks, one subject per page, images that carry
  the idea — [[decisions/docs-style-photo-of-today-short-pages]].
- A split keeps every address: `foo.md` → `foo/index.md`, stub sections for moved anchors, explicit anchors where an
  English-only page is read in another language — [[concepts/docs-page-split-keeps-addresses]].
- 83 % of the site's HTML was the menu repeated in every page; the menu is now one file per language put back by a
  small script, the developer manual is built once with redirects, and the indentation is gone —
  [[decisions/docs-site-html-one-menu-per-language]]; the hreflang defect found there —
  [[problems/hreflang-alternates-left-the-site-folder]].
- One self-hosted Noto subset with only the emoji the sources write; the `unicode-range` keeps digits, `#`, `*`, ©®™ and
  arrows out — [[decisions/lf-emoji-self-hosted-subset]].
- Avatars: WebP through two Docker stages; resizing by an «8K ×2» rule saves almost nothing —
  [[decisions/default-avatars-webp-in-image]].
- Download numbers: no GitHub API, so a daily scrape onto an orphan `stats` branch; the home shows them only when read
  and fresh — [[decisions/docs-home-download-stats-from-stats-branch]].
- The audit method: a cheap swarm finds with a code line, stronger agents fix from the code —
  [[concepts/manual-audit-cheap-swarm-strong-fixers]].
- Translations: small changes ported at once, large ones in one Aphra run at the end, workers = jobs in flight —
  [[decisions/doc-translations-light-now-aphra-at-release-end]].

## Not delivered or still open at 10/12/2026

- The Aphra run itself: prepared, waiting for the developer.
- The ranked list of older user/admin pages to review with the skill (charts, asset profile, dashboard, rebalancer…).
- F-3 residues that are questions about the code, not the guide; still true on 10/12/2026, for example: a Maturity
  Settlement offered as a manual event type by the scheduled-investment editor; a PWA theme colour identical in light
  and dark (`frontend/src/app.html`); an asset metadata cache object no service writes (`backend/app/services/assets/core.py`).
  Others were settled after the audit (the PPO now asks for exponential averages).
- Still third-party in the guide at the end of 1.4: Material's Roboto from Google Fonts (gone in 1.5, `abc000bb6`) and
  Twemoji shortcode images from jsDelivr.
- The hosted-version guide removed on 05/11/2026 is archived in the journal (`archivio-guida-hosted/`) for a future
  cloud offering; it carries no 1.4 decision.

## Wiki Pages Updated

- [[decisions/docs-style-photo-of-today-short-pages]] — new.
- [[concepts/docs-page-split-keeps-addresses]] — new.
- [[decisions/docs-site-html-one-menu-per-language]] — new.
- [[problems/hreflang-alternates-left-the-site-folder]] — new.
- [[decisions/lf-emoji-self-hosted-subset]] — new.
- [[decisions/default-avatars-webp-in-image]] — new.
- [[decisions/docs-home-download-stats-from-stats-branch]] — new.
- [[concepts/manual-audit-cheap-swarm-strong-fixers]] — new.
- [[decisions/doc-translations-light-now-aphra-at-release-end]] — new.

## Source files

| Role | Path |
|------|------|
| Style analysis | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/88_docsStyle/analisi-stile-guida-20261209.md` |
| Pages to review | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/88_docsStyle/pagine-da-rivedere-20261209.md` |
| Developer manual plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/88_docsStyle/piano-manuale-developer-20261209.md` |
| Site HTML analysis | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/84_dockerWebp/analisi-HTML-sito.md` |
| Shared menu and English-only manual | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/84_dockerWebp/analisi-menu-condiviso-e-developer.md` |
| WebP analysis | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/84_dockerWebp/analisi-WEBP.md` |
| Project 60 plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/60_docsGallery/plan-phase02DocsGallery.prompt.md` |
| End-of-release tasks | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/ATTIVITA_FINE_RELEASE_1.4.md` |
| F-3 outcome | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/F3-esito-20261204.md` |
| Aphra models | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/TRADUZIONE-modelli-aphra-20261204.md` |
| Aphra run, prepared | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/APHRA-pronto-20261210.md` |
| Hosted guide archive | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/archivio-guida-hosted/README.md` |
| Style skill | `.claude/skills/docs-style/SKILL.md` |
| Changelog chapter | `CHANGELOG.md` |
