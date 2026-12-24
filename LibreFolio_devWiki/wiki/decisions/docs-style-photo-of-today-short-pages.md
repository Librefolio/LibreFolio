---
title: "The guide is a photo of today in short pages: the docs-style rules, and the developer manual rewritten with them"
category: decision
status: resolved
date: 2026-12-10
tags: [docs, mkdocs, docs-style, user-docs, admin-docs, developer-docs, skills, release-1.4, project-88]
related:
  - decisions/user-docs-plain-dev-manual-technical
  - concepts/docs-page-split-keeps-addresses
  - decisions/doc-translations-light-now-aphra-at-release-end
  - concepts/manual-audit-cheap-swarm-strong-fixers
  - decisions/docs-anchors-from-the-render
  - sources/project88-docs-style-site-weight-2026-12
---

# Decision: a photo of today, in short pages

## Context

On 08/10/2026 the developer had asked for plain user pages, with the technical detail moved to the developer manual
([[decisions/user-docs-plain-dev-manual-technical]]). Two months later, on 09/12/2026, the developer found the pages written since
«too long, too wordy, not split into chapters and sub-files», with sentences like «until 7 July it was like this, but
then…» inside them.

The measurement on 09/12/2026 showed how it happened. The pages were not born long: they **grew one appended line per
lot**. Between 12/10 and 09/12 the Transactions page grew +224 %, the transaction form +252 %, the admin Settings page
+307 %. Total length did not separate good pages from bad ones (a well-liked admin proxy page has 3 000 words, in tabs).
What separated them was:

- **density**: blocks of 24–30 words on average and 2–6 blocks over 60 words, against 38–53 words and 10–26 blocks;
- **subjects per file**: the good pages do one thing (one broker, one chart, one proxy); the bad ones four or five;
- **edge cases appended** as 200-word bullets (reset, undo, refusals, order of checks);
- **repetition** (the same sentence in two or three pages) and **history** («no longer», «from 1.3», «since lot …»).

The developer manual had the same disease, worse: 144 pages, about 596 000 words, 59 pages over 3 000 words; the
security page alone held 51 000 words and 263 lot codes.

## Decision

The rules live in one skill, `.claude/skills/docs-style/SKILL.md` (09/12/2026, extended 10/12/2026), which every
agent that writes a guide page reads. The `docs-writer` agent and `.claude/rules/mkdocs.md` point to it. The ideas:

1. **A photo of today.** The guide says what the app does now; how it was before goes in `CHANGELOG.md`. The only
   exception is data an older version left behind that the reader must act on: one collapsed admonition, present tense.
2. **No internal names.** Lot, lane, wave and workstream codes mean nothing to a reader and age at once, in the
   developer manual too. A decision stays as a rule in the present tense, without its date or lot.
3. **Budgets as a signal, not a goal**: user/admin page ~1 500 words, section ~400, block ≤ 60 words; developer page
   ~3 000, section ~800, block ≤ 80.
4. **Split by subjects, not by length** (developer, 10/12/2026). A long page about one subject is fine; a page with
   many subjects a reader looks for separately is split, because each sub-page gets its own address in the search. A
   screen and a command line are two subjects; a reference of commands is one sub-page per family. A subject without a
   heading is invisible to the search index.
5. **What the reader does first**, then what they see; rare cases in a collapsed admonition or a short «Limits» list.
6. **Leave out what the reader never notices**; it goes to the developer manual, or nowhere.
7. **One fact in one place**, linked elsewhere.
8. **An example with invented round numbers** for every non-obvious idea, never real figures.
9. **Admonition titles name the condition** («A sync overwrites rates you edited by hand»), not «Note».
10. **Images carry the idea** (10/12/2026). A page about a screen shows it, one shot per subject, never twice; the text
    says what the picture means, never what it shows; a split takes its shots along to the sub-pages.

**The models are pages the developer approved**, not invented examples: the installation page (one tab per OS,
numbered step headings, a comment per command line), the Tailscale exposure pages (levels from simplest to most
complete), the proxy page (common part, then one tab per proxy), the FX detail sub-pages (one subject and one shot each).

**Old pages are not all rewritten at once** (developer, 09/12/2026): a ranked list of pages to review stays in the
journal; the worst ones were split at once. **The developer manual, English only, was rewritten at once**: eight groups
of 60–90 k words, two waves of four sessions, one `docs-writer` per page. 144 pages became 471 files under
`mkdocs_src/docs/developer/`; zero blocks over 80 words; lot codes and chronicle removed; every inbound link rewritten
by repeatable relink scripts; each group also corrected the sentences that were false on the code (from ~20 to ~90 per
group).

## Options considered

- **Shorter pages by cutting content.** Refused: «no true information is lost»; text moves, shortens or merges where
  repeated, and only chronicle and internal names are removed.
- **One long page with a table of contents.** Refused: the search index lands on headings and pages, and a reader of
  one subject scrolls through four.
- **Keep the old rules in the MkDocs instructions.** The MkDocs mechanics moved into the skill, so the agents have one
  place to read. (The copy kept for Copilot was removed on 21/12/2026: [[decisions/agent-rules-have-one-home]].)

## Consequences

- Every edit checks the budget **before** appending a line: the rules hold for a one-line lot, not only for new pages.
- The user pages split on 09/12/2026 (PAC allocator, positions, asset create/edit, transactions, Danske Bank, Crédit
  Agricole) kept their addresses; see [[concepts/docs-page-split-keeps-addresses]].
- A split page has a translation debt: the IT/FR/ES copies are cut to the same folders and anchors with the old text,
  and Aphra rewrites them at the end of the release ([[decisions/doc-translations-light-now-aphra-at-release-end]]).
- The check before handing a page in is a grep the skill gives (`no longer|used to|earlier version|since 1.x|lot X`),
  plus strict build and `check-links`.

## Links

- Commits: `f7c5fa05c` (skill), `2b5740ae0`, `97002a3cf` (translation rules), `7bf0babd6`, `b807ad21c` (split by
  subjects, rule 10); developer manual `2a799b576` (security), `c1306f7ff` (patterns), `177782394` (components),
  `b07bdca83` (fx, tests, docs, api), `df7e9830d` (backend core), `cad1770e5` (transactions and assets); user pages
  `5c6a8678a`, `efa8b9801`, `890093b4a`, `5e2bbe791`, `4403eba4c`.
- Summary: [[sources/project88-docs-style-site-weight-2026-12]]

## Source files

| Role | Path |
|------|------|
| The rules | `.claude/skills/docs-style/SKILL.md` |
| Writer agent | `.claude/agents/docs-writer.md` |
| Path rule pointing to the skill | `.claude/rules/mkdocs.md` |
| A rewritten developer folder | `mkdocs_src/docs/developer/architecture/security/index.md` |
| Model of one subject per sub-page | the user guide's FX detail page, split into one sub-page per subject (index: `mkdocs_src/docs/user/index.en.md`) |
| Analysis and ranking | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/88_docsStyle/analisi-stile-guida-20261209.md` |
| Pages to review | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/88_docsStyle/pagine-da-rivedere-20261209.md` |
| Developer manual plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/88_docsStyle/piano-manuale-developer-20261209.md` |
