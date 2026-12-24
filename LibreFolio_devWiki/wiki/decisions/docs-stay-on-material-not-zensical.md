---
title: "The guide stays on Material for MkDocs: Zensical would drop our languages and hooks today"
category: decision
status: resolved
date: 2026-12-16
tags: [docs, mkdocs, material, zensical, i18n, hooks, tooling, release-1.5]
related:
  - concepts/mkdocs-suffix-i18n
  - decisions/guide-logos-three-addresses
  - decisions/fr-typography-at-build-time
  - sources/release-1-5-demo-tools-method
---

# Decision: no migration of the documentation tool in 1.5

## Context

Material for MkDocs is in maintenance: its author now writes Zensical, a new tool that reads the same `mkdocs.yml` and
draws the same look. Material receives critical fixes until 5 May 2027. The question was whether to move now.

## What the study found (Zensical 0.1.6, beta, December 2026)

- It does **not run hooks**, the small Python programs our build calls (nine at the time, more since): app colours,
  shared menu, French typography, per-language search, links between languages…
- It **ignores unknown plugins in silence**, the one that builds the four languages included. A build would succeed and
  publish an English-only guide.
- Both are on its roadmap, without a date.

## Decision

**Stay.** Migrating now is 15–20 days of work, mostly replacements for the two missing parts, to throw away when they
arrive; after that the estimate is 5–8 days. Nothing forces the date: the guide is a static site built with pinned
versions, so it keeps working after the last fix.

At the start of each release, half a day to ask again: can it run our build steps, and does it build several languages?

No trial build was made: the findings are from its documentation and sources.

## Source files

| Role | Path |
|------|------|
| Configuration: plugins, languages, hooks | `mkdocs.yml` |
| The hooks | `mkdocs_src/hooks/shared_nav.py`, `mkdocs_src/hooks/fr_typography.py`, `mkdocs_src/hooks/search_language_split.py`, `mkdocs_src/hooks/guide_logos.py` |
| Study | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/09_zensical/STUDIO-ZENSICAL-1.5.md` |
