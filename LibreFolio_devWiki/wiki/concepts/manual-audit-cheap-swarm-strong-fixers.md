---
title: "Auditing the manual against the code: a cheap swarm finds, stronger agents fix by reading the code"
category: concept
date: 2026-12-10
tags: [docs, mkdocs, audit, agents, workflow, drift, release-1.4, f-3]
related:
  - problems/docs-claimed-what-the-code-did-not-do
  - decisions/docs-style-photo-of-today-short-pages
  - decisions/doc-translations-light-now-aphra-at-release-end
  - problems/stamps-hide-stale-translations
  - sources/project88-docs-style-site-weight-2026-12
---

# Concept: find cheap, fix strong

## Definition

A whole-manual check against today's code, split in two roles. **Finders**: many light agents (Sonnet or Haiku), one
page or one group of pages each, list the weak points — a statement no longer true, a missing behaviour, a path or name
that changed — **each with the code line that contradicts it**. **Fixers**: fewer, stronger agents (`docs-writer`)
correct the pages **by reading the current code**, not the finding and not the plans. A fixer may reject a finding, or
write what the code says when the proposed correction does not hold.

Why the split: finding is wide and shallow (every sentence of 380 pages), fixing is narrow and needs judgement (the
right wording, the right page, the style rules). A strict build and `check-links` prove that links exist, not that a
sentence is true ([[problems/docs-claimed-what-the-code-did-not-do]]); this is the check that does.

## How it ran in 1.4 (task F-3, asked by the developer on 01/12/2026)

- **04/12/2026, whole manual** on one frozen commit: 562 Sonnet agents over 383 pages; 204 pages were right, 179
  corrected (425 corrections, 5 rejected), 15 questions, 49 findings about other pages. A second pass (42 agents)
  handled those findings and corrected 21 more pages; the coordinator decided a last handful (including six code
  comments and the sine «Amplitude» tooltip in four languages). Merge `7e1ee18ad`.
- **09–10/12/2026, user and admin pages again** after the splits: 20 groups of 8–14 k words, 19 Sonnet + 1 Haiku
  finders, 68 findings, 4 `docs-writer` fixers (65 corrected, 1 rejected because the log text did exist). Merge
  `8e7096ec6`.
- **The developer manual** was checked by its own rewrite: each group of the short-pages rewrite corrected the false
  sentences it met ([[decisions/docs-style-photo-of-today-short-pages]]).

The changelog sums it up as «some 450 statements» corrected.

## Rules learned

- **Order with translation**: user and admin pages are audited **before** the translation run (one translates a text
  that is already right); the English-only developer manual can go in parallel.
- **A finding about the code is not a page fix.** When a page and the code disagree because the code looks wrong (a
  docstring that contradicts its own function, an event type offered but ignored, a control the backend supports and no
  UI sets), the page describes what the code does and the question goes to a residue list, decided on the code or by
  the developer. Fourteen such residues came out of the first pass.
- **Sampling hides findings**: one group first read as a sample was redone line by line (~330 statements, 0 findings);
  only a full read can say «clean».
- **A finder's evidence is a line number**, so the fixer can start from the code, and so a rejected finding is cheap.
- A companion check for translations: every stamped pair compared paragraph by paragraph against the English, so a
  stamp does not hide a missing paragraph ([[problems/stamps-hide-stale-translations]]); on 10/12/2026 it found one
  small gap in 579 stamped pairs.

## Where it applies

Any end-of-release documentation pass (`ATTIVITA_FINE_RELEASE_1.4.md`, F-3), and any large page set whose truth
drifted lot by lot. Findings and residues stay in the coordinator's notes and the journal, never in the guide.

## Source files

| Role | Path |
|------|------|
| Writer agent (fixers) | `.claude/agents/docs-writer.md` |
| Style rules the fixers follow | `.claude/skills/docs-style/SKILL.md` |
| Task definition | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/ATTIVITA_FINE_RELEASE_1.4.md` |
| Outcome and residues | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/F3-esito-20261204.md` |
