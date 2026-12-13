---
title: "Guide translations: small changes ported at once by light agents, large ones by one Aphra run at the release end, with as many workers as jobs in flight"
category: decision
status: resolved
date: 2026-12-10
tags: [docs, i18n, translation, aphra, mkdocs, stamp, workflow, release-1.4]
related:
  - concepts/mkdocs-suffix-i18n
  - problems/stamps-hide-stale-translations
  - decisions/changelog-translated-by-heading-pieces
  - decisions/docs-style-photo-of-today-short-pages
  - concepts/manual-audit-cheap-swarm-strong-fixers
  - sources/project88-docs-style-site-weight-2026-12
---

# Decision: light now, Aphra once

## Context

The guide is written in English and translated to Italian, French and Spanish by the Aphra pipeline
(`./dev.py mkdocs translate`, [[concepts/mkdocs-suffix-i18n]]). During 1.4 two kinds of change met: many small edits
(a sentence, a link, a page split by moving existing text) and a few large rewrites (the split pages, new pages). Running
Aphra for each small edit wastes a pipeline run; leaving it for the end hides a debt, and a stamp without the port hides
it for good ([[problems/stamps-hide-stale-translations]]).

## Decision

- **Small, punctual changes** (developer, 09–10/12/2026): translated **at once, in the same lot**, by a light agent
  (Sonnet or Haiku) that edits the three translations directly, keeping headings, anchors, 4-space tab indentation and
  the empty line after each admonition; then `translate-stamp` if the page was in sync before, and `translate-validate`
  on the touched pages.
- **Large changes** (a rewrite, new text, a split with new prose): never stamped; IT, FR and ES come from **one Aphra
  run at the end of the release**, launched by the developer. Before it, the user and admin pages are audited against
  the code, so the run translates a text that is already right ([[concepts/manual-audit-cheap-swarm-strong-fixers]]).
- **The developer manual is never translated** (English only by design).
- **Workers = the jobs that can be in flight** (developer, 10/12/2026): pages × languages for pages (60 pages × 3 →
  `--workers 180`), the pieces the dry-run prints for the changelog. The calls are asynchronous and the time is lost in
  the provider's queue, not in local computing: with every job in flight the run lasts about as long as its slowest job.
  Measured on the cache's 318 real translations: median 215 s per 1 000 words per language, p90 590 s; one worker
  would take ~12 h for the 1.4 backlog.
- **A stamped page that is behind** is retranslated with `translate --force --file <page>.en.md`: the plan is built
  from the `--file` list, and `--force` only skips the MD5 comparison.
- **Model**: DeepSeek V4.1 Flash as writer and critic (the developer's choice). A cheaper writer with V4.1 Flash as
  critic is an untested idea, to try on three or four pages first. A «streaming» Aphra in one conversation per page was
  studied (04/12/2026) and **not adopted**: the cost is in the output tokens, which do not change; the batch queue would
  slow an agentic loop; a critic in the same conversation loses its independence.

## Consequences

- At 10/12/2026 the backlog for the run was 66 pages (~69 000 English words) × 3 languages plus the changelog's
  `Unreleased` chapter; 43 pages with small changes had been ported by light agents and stamped.
- Pages touched by a lot still in progress (linked charges) are translated only after it merges.
- A page whose anchors were restored by hand needs no Aphra run: a `sed` and a stamp.

## Links

- Commits: `2b5740ae0` (Aphra only for large changes), `97002a3cf` (checks for light translations), `f7c6e1014`
  (workers match jobs in flight).

## Source files

| Role | Path |
|------|------|
| Translation rules (writing side) | `.claude/skills/docs-style/SKILL.md` |
| Pipeline commands and workers rule | `.claude/skills/devpy-mkdocs/SKILL.md` |
| Writer agent | `.claude/agents/docs-writer.md` |
| Pipeline | `mkdocs_src/aphra-pipeline/translate_docs.py` |
| Validator | `mkdocs_src/aphra-pipeline/validate_translations.py` |
| Run preparation | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/APHRA-pronto-20261210.md` |
| Model study | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/TRADUZIONE-modelli-aphra-20261204.md` |
