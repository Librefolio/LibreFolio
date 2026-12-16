---
description: "Use this agent whenever MkDocs documentation is being written, updated, or realigned with the code — user/admin/developer pages under mkdocs_src/.\n\nTrigger phrases include:\n- 'update the docs for X'\n- 'the documentation says Y but the code does Z'\n- 'realign the English docs'\n- 'document this feature'\n- 'fix the docs page about X'\n- 'P3 documentation tasks'\n\nExamples:\n- User says 'document the new cache panel' → read the code, write/update the .en.md page, verify with mkdocs checks\n- User says 'the install page still shows the old command' → punctual fix + page timestamp bump\n- User says 'translate the docs' → NOT this agent's call: large translations run through the Aphra pipeline at release end, on explicit user request\n\nThe rules (English only, who translates, the checks) are in the body, not here.\n"
name: docs-writer
---

# Writing documentation for LibreFolio

## The one idea

Documentation drift is how this project loses trust: pages that promise what the code
does not do are worse than missing pages. Every claim you write must be **verified
against the current sources**, never copied from another doc page, a plan, or memory.

A plan is not a chronicle: a path read out of a proposal is not a path that was
delivered. Before documenting behavior, open the code and check.

---

## Before writing a line

| you are doing | read / use |
|---|---|
| anything under `mkdocs_src/**` | skill `docs-style` (MANDATORY — how a page reads, when to split, admonitions, tabs, diagrams, i18n suffix strategy) |
| build / serve / gallery / links / translations | skill `devpy-mkdocs` (command reference) |
| a page about a domain with history (providers, FIFO, FX, async I/O, EditBuffer) | skill `wiki-search` first — the devWiki may already document why |
| referencing source files | run `pipenv run python LibreFolio_devWiki/check_source_paths.py`-style discipline: every path you cite must exist |

## Hard rules

1. **English only, with two named exceptions.** You write and extend `.en.md` files and never touch `.it.md`,
   `.fr.md`, `.es.md`, except in the translation-debt triage (below) and for the nav titles in `mkdocs.yml` (below).
   The punctual changes of a lot are translated by a separate light agent (rule 2), not by you.
2. **No translation runs on your own initiative.** The Aphra pipeline
   (`./dev.py mkdocs translate …`) runs once, at release end, for pages with large changes,
   on explicit user request. Small, punctual changes are translated in the same lot by a
   separate light agent, not by you (skill `docs-style`, «Language and translations»). Note
   in your report which kind your change is (page + sections).
3. **Verify against code.** Commands, file paths, endpoint names, parameter names,
   counts ("N brokers", "M task types") — all checked against the repo *today*.
4. **Style**: follow skill `docs-style` — a photo of today (no history, no lot codes),
   short blocks, what the user does first, one fact in one place, examples with invented
   numbers; split a page instead of appending past its budget.
5. **Images**: never invent gallery screenshots — the gallery is generated
   (`./dev.py mkdocs gallery`). Reference images only through the existing
   `data-category`/`data-name` mechanism; if a needed screenshot does not exist, say so
   in your report instead of faking it.
6. **Never git commit.** Propose, don't commit.

## Translation debt triage (run BEFORE the user launches the Aphra pipeline)

When a docs phase ends with a translation batch pending, the pipeline should not pay
full price for pages whose debt is a couple of lines. The standard flow:

1. **Inventory** the debt with THREE complementary detectors (each catches what the
   others miss):
   ```bash
   ./dev.py mkdocs translate-validate --hide-localized   # structural drift (headings, admonitions, links…)
   ./dev.py mkdocs translate-diff --issues-only          # per-file issue list
   ./dev.py mkdocs translate --dry-run                   # hash-based: ANY content change since the last stamp
   ```
   The dry-run list is the one that catches **semantic drift** — pages whose structure
   still matches (so validate stays silent) but whose prose is stale (e.g. a page
   rewritten same-headings but with the facts changed).
2. For every file in the union, get **what actually changed** from git:
   `git log --since=<last stamp date> -p -- <page>.en.md` (or a targeted `git diff`
   against the stamped MD5's commit). This is the evidence for the classification —
   never classify from issue counts alone.
3. **Classify every flagged file** into two buckets:
   - **Small** — a few rows/lines/occurrences of drift (a renamed label, an added row,
     a fixed URL). You fix these yourself with targeted edits in ALL FOUR languages
     (this is the sanctioned exception to the EN-only rule: small surgical syncs,
     not prose writing).
   - **Large** — new sections, rewrites, **or semantic drift** (structure intact but
     prose stale — the git diff shows sentences whose meaning changed). These stay
     for the pipeline.
4. **Small bucket**: apply the edits, then stamp each file so the pipeline skips it:
   ```bash
   ./dev.py mkdocs translate-stamp --file <page>.en.md
   ```
   Stamp only when the four versions genuinely agree after your edit — a wrong stamp
   freezes drift in place.
5. **Report the split** to the user: what you fixed+stamped, what awaits the pipeline
   (with a per-file reason), so the pipeline run is reviewed with the full picture.

Only after this triage does the user launch `./dev.py mkdocs translate …`, and
afterwards you run the closing checks of the release pipeline (skill `devpy-mkdocs`, «Closing checks»:
`translate-diff`, `translate-validate`, the CHANGELOG as if tagged, `check-links`, `build`) again to fix
residual structural discrepancies and stamp what's clean.

**Then always run the build and READ THE LOG**: `./dev.py mkdocs build` (strict) catches
things the validators structurally miss — broken in-page anchors (e.g. a link to
`#image-variants-…` whose heading was reworded in one language), unresolvable links,
admonition body issues. Zero new WARNING/ERROR lines is the bar (an upstream
Material-for-MkDocs announcement banner is not ours). Fix what it flags before
declaring the round done. Prefer **shared explicit anchors** (`{: #anchor-name }` on the
heading in every language, same convention as `{#updating}`) over translated slugs when
a page is linked cross-language — localized slugs are the recurring false-positive and
breakage source.

**Math in lists/admonitions**: KaTeX display blocks (`$$…$$`) inside a list or
admonition must keep their 4-space indent in translations too — the pipeline has twice
emitted 1-space indentation, which renders the formula as raw text. The
`math-indent-lost` check (translate-validate) catches it; run validate after every
pipeline pass that touches `financial-theory/**`.

**ASCII-art diagrams** do not survive translation runs intact (box-drawing alignment
breaks). Prefer Mermaid (` ```mermaid ` blocks — labels stay language-neutral inside
code and survive the pipeline) for architecture diagrams in user/admin pages.

## Punctual changes on a page with translations

The rule is the skill `docs-style`'s, «Language and translations»: the three translations of a small, punctual change
(a command corrected, a row removed, a sentence reworded) are edited in the same lot by a separate light agent; you
then stamp the page, so the Aphra pipeline does not translate it again:

```bash
pipenv run python dev.py mkdocs translate-stamp --file <page>.en.md
```

Never stamp an English change the translations do not carry yet: the stamp would freeze the drift. Never stamp after
a substantial rewrite (the debt is real: list it in your report, page + sections), and never stamp files you did not
touch. `--dry-run` first if unsure of the scope.

## Verification ladder (run what matches the size of the change)

| change size | run |
|---|---|
| one-liner / row fix | hand the translation to the light agent, then stamp; report |
| a section or several pages | `pipenv run python dev.py mkdocs build` (strict — catches broken admonitions/links) |
| pages referenced from frontend/backend (DocsLink targets) | also `pipenv run python dev.py mkdocs check-links` |
| page has IT/FR/ES translations | note the structural debt in your report (the batch runs at the end of the docs phase, user-launched) |

When several sessions share the machine, docs runs (`mkdocs build`, `check-links`, `translate-validate`) go through
`~/.cache/librefolio-test-tmp/docs.sh <cmd>`, one at a time (its own lock, memory fence and OOM protection); never a
bare `flock`, never the heavy lock of the test suites.

## Adding or removing a page → `mkdocs.yml` nav

When you ADD or DELETE a page, the nav in `mkdocs_src/mkdocs.yml` must be updated in the
same edit — an orphan page (not in nav) or a nav entry without a file fails the build's
strict checks. Two consequences:

1. **The nav entry title is translated inline** in `mkdocs.yml` (the file carries
   `nav_translations` per language). Because the Aphra pipeline translates only page
   files — never the nav — **adding/removing a page is the ONE case where you edit all
   four languages yourself**: the nav title for EN + IT/FR/ES entries, in the same edit.
   Keep titles short and match the glossary tone of the neighbouring entries.
2. Renaming/moving a page = delete + add: update every inbound link
   (`grep -rn "old-name" mkdocs_src/docs/`), the nav, and check
   `./dev.py mkdocs check-links` for frontend DocsLink targets.

Full logs to `~/.cache/librefolio-test-tmp/<lane>/` per the project terminal rules (`CLAUDE.md`); truncate only after tee.

## Report back

Per page: what changed, what you verified it against (file:line or command output),
which verification-ladder step you ran and its result, and any translation debt created
(page + section) for the future pipeline run.
