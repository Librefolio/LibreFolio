---
name: devpy-mkdocs
description: "Use this skill when the user needs to build, serve, or deploy MkDocs documentation, generate gallery screenshots, translate documentation, validate translations, or check cross-boundary links."
---

# MkDocs Documentation Commands

## Build & Serve

```bash
./dev.py mkdocs build                  # Build docs (strict mode, checks admonitions)
./dev.py mkdocs serve                  # Dev server on port 6042
./dev.py mkdocs clean                  # Remove build artifacts
./dev.py mkdocs deploy                 # PUBLISHES on the public site, at once (GitHub Pages)
./dev.py mkdocs check-links           # Validate cross-boundary links (frontend/backend → docs)
```

**`build` to check, `deploy` only to publish** (developer decision, 30/12/2026). To see whether the guide builds, or to try
it on this machine, use `build` (and `serve` to look at it). `deploy` asks nothing and replaces the public site: it is not a
check, no test runs it, and an agent runs it only when the developer asks for that publication.

A full build takes about 2 min and 550 MB. With several sessions on one machine, docs runs take their own lock through
`~/.cache/librefolio-test-tmp/docs.sh` (one at a time), not the heavy lock of the test suites; the gallery stays on the
heavy one, `~/.cache/librefolio-test-tmp/heavy.sh`. Never a bare `flock`.

## Gallery Screenshots

Generate automatic screenshots for documentation (light/dark × desktop/mobile × 4 languages). On the shared machine
the gallery runs under `heavy.sh` with `-w 3` at most: the default, 60 % of the CPUs, is for a machine of its own
(skill `testing-frontend`, «Shared machine»).

```bash
./dev.py mkdocs gallery -w 3                     # Full gallery generation; PNGs are then converted to WebP
./dev.py mkdocs gallery -l                       # List available test names
./dev.py mkdocs gallery -f "assets"              # Filter by name
./dev.py mkdocs gallery --desktop-only           # Only desktop viewport
./dev.py mkdocs gallery --mobile-only            # Only mobile viewport
./dev.py mkdocs gallery --no-populate            # Skip DB population (faster re-runs)
./dev.py mkdocs gallery --force                  # Kill zombie processes on test port
./dev.py mkdocs gallery --headed                 # Visible browser (debugging)
./dev.py mkdocs gallery --test-port 8099         # Custom port
```

### Dashboard fixture (privacy normalization)

The gallery's dashboard shots replay `frontend/e2e/dashboard-report.json` — a REAL user
capture. When a fresh capture lands (or before committing a new one), renormalize it:

```bash
./dev.py mkdocs normalize-dashboard-fixture            # rescale to 50K net worth
./dev.py mkdocs normalize-dashboard-fixture --dry-run  # preview, no write
```

The script (`scripts/normalize_dashboard_fixture.py`) scales every monetary figure by
the ratio to 50,000 (currency objects and money-named plain numbers), leaves percents /
quantities / ids / dates untouched, and **fails loudly** if its invariant checks break
(schema drift) — then update the script, same logic, until it passes.

### Gallery Pipeline
1. Populates test DB with deterministic data (`--with-static --with-reports`)
2. Ensures E2E test users exist
3. Builds what the test server serves (`dev.py server --test --build-only`: debug frontend and site when
   missing or stale, JS cache) in the foreground, with the environment Playwright gets (`LF_APP_VERSION`
   included, baked into the sidebar); a failed build stops the gallery before Playwright
4. Playwright's webServer starts the test server on the lane port (6041 by default); with the builds up to
   date it answers in seconds, inside `STARTUP_TIMEOUT_S`
5. Runs `gallery.spec.ts` via Playwright (desktop + mobile projects)
6. Screenshots saved to `mkdocs_src/docs/gallery/`

### On Failure
When tests fail, the output shows which tests failed and provides retry commands:
```
Failed tests:
  ✗ Files › static resources grid view - all languages and themes

💡 Retry failed tests with:
   ./dev.py mkdocs gallery --no-populate -f "static resources grid view"
```

### Keep the main checkout's gallery current (developer decision, 16/12/2026)

The gallery's PNG and WebP files are gitignored (`/mkdocs_src/docs/gallery/**/*.png|webp`): a merge never brings
them, and deleting a worktree loses them. So the good photos are copied by hand into the main checkout, and the local
gallery stays current without regenerating it from scratch.

- **After a gallery run in a worktree** (a lane, a train, a merge check), copy into the main checkout's
  `mkdocs_src/docs/gallery/` the PNG and WebP files of the shots that **passed**: never a red shot's file, never the
  whole folder blindly. Copy them once the code they show is in the main checkout's branch (after the merge, not
  before), and before the worktree is archived or deleted. Same relative paths; `rsync -a --include` of the passed
  sections, or `cp` file by file.
- **After a CI run** (`release.yml`: nightly on `dev`, manual or release), download the artifact and refresh the local
  copy, file by file:
    1. A CI photo is superseded **only by a newer photo on the machine**: a local file of the same path taken after
       the run (compare the file's time with the run's end). Commits to the frontend after the run do **not**
       supersede it: an older photo is better than none (developer decision, 16/12/2026). So: a CI photo replaces the local one when the local one is
       missing or older than the run; a newer local photo stays.
    2. `gh run download <run_id> -n playwright-screenshots -D <scratch dir>` (PNGs only), then copy over
       `mkdocs_src/docs/gallery/`, same relative paths, only the PNGs that rule 1 lets in (e.g. `rsync -a --update`
       after setting the downloaded files' time to the run's end).
    3. Write the WebP copies: `pipenv run python -c "from pathlib import Path; from scripts.gallery_webp import
       convert_gallery_webp as c; print(c(Path('mkdocs_src/docs/gallery')))"`. It converts only the PNGs whose WebP
       is missing or older.
    4. A failed CI gallery still uploads its PNGs: copy only the shots that passed (the run's log lists the failures).
- Note in the recap or the lane's note which run or worktree the local gallery came from.

## Public Demo

The app with recorded answers of the test backend's user «Demo», as a static site in `frontend/demo-site/`. The whole
`mkdocs gallery` makes it first (`--no-demo` leaves it out). On the shared machine it runs under `heavy.sh`, `-w 3` at
most. The parts live in `frontend/scripts/demo/parts.mjs`: a new page of the app needs one, or a test fails.

```bash
./dev.py mkdocs demo                             # List the parts and which are recorded; records nothing
./dev.py mkdocs demo all                         # Record every part, then make and visit the site
./dev.py mkdocs demo dashboard                   # One category (tools, dashboard, brokers, lists, assets, rates)
./dev.py mkdocs demo lists pages --currency EUR --no-populate   # One part, in the database there is
./dev.py mkdocs demo all --currency EUR          # What a nightly records: the euro, and the parts without a currency
./dev.py mkdocs demo all --missing --no-populate # Only the parts that failed or are not recorded today
node frontend/scripts/demo/make.mjs --serve      # Open the site made last
```

All the parts are recorded on one day, from one test database: a new database, or midnight, makes them old.

## Translation Pipeline

```bash
./dev.py mkdocs translate                        # Translate all docs (EN → IT, FR, ES)
./dev.py mkdocs translate --file "user/*.md"     # Only specific files
./dev.py mkdocs translate --lang it,fr           # Only specific languages
./dev.py mkdocs translate --dry-run              # Preview without writing
./dev.py mkdocs translate --force                # Force re-translate (ignore cache)

./dev.py mkdocs translate-stamp --file "user/.../page.en.md"   # Mark EN source as already translated (no LLM) — see below
./dev.py mkdocs translate-stamp --file "..." --lang it,fr      # Stamp only specific languages (default: all detected)
./dev.py mkdocs translate-stamp --file "..." --dry-run         # Preview stamp without touching the cache

./dev.py mkdocs translate-check                  # Verify Aphra pipeline setup
./dev.py mkdocs translate-validate               # Offline structural validation
./dev.py mkdocs translate-validate --lang it     # Validate single language
                                                 # also checks equivalence (page_equivalence.py): Mermaid skeleton, tabs, table shapes,
                                                 # variables / dev.py commands / paths, code that is not a comment, nested admonitions, {: #id } anchors
./dev.py mkdocs translate-diff                   # Structural diff EN vs translations
./dev.py mkdocs translate-diff --issues-only     # Only show problems
./dev.py mkdocs translate-inspect                # Inspect translation cache artifacts
./dev.py mkdocs translate-inspect --critique --file directa   # Filter artifacts (--analysis/--critique/--diff, --file, --lang)
```

### Workers: as many as the jobs that can run at once (developer decision, 10/12/2026)

Set `--workers` to the largest number of jobs the run can have in flight, never a small fixed number:

- **pages**: pages × languages (e.g. 60 pages into IT, FR, ES → `--workers 180`);
- **CHANGELOG**: its pieces, which the dry-run prints («52 piece(s)» → `--workers 52`).

Why: every job is an asynchronous call that waits on the provider's queue. A worker spends its time waiting, not
computing, so few workers only make the jobs queue behind each other locally. The run lasts about as long as its
slowest job, not the sum of the jobs. A 429 from the provider is handled by the runner (it waits 90 s and retries).

### Debt triage before translating (standard flow)

Before the user launches the pipeline, triage the debt so the LLM only pays for real
rewrites. Three detectors, then git for the evidence:

```bash
./dev.py mkdocs translate-validate --hide-localized   # structural drift
./dev.py mkdocs translate-diff --issues-only          # per-file issue list
./dev.py mkdocs translate --dry-run                   # hash-based: ANY change since last stamp
git log --since=<last-stamp> -p -- <page>.en.md       # WHAT changed (drives classification)
```

`translate --dry-run` catches **semantic drift** — pages that keep their structure but
whose prose went stale (validate stays silent on those). Never classify from issue
counts alone: classify from the actual git diff of the EN page.

- **Small drift** (few rows/lines): fix by targeted 4-language edits, then
  `./dev.py mkdocs translate-stamp --file <page>.en.md` so the pipeline skips the file.
- **Large drift** (new sections, rewrites, or stale prose under intact structure):
  leave for the pipeline.

Split report goes to the user before the pipeline run; after it, the closing checks below. When a page is linked
cross-language, prefer shared explicit anchors (`{: #name }` on the heading in all four languages) over localized
slugs.

### Manual Edits → Stamp (avoid re-translation)

The pipeline skips a file only while its `.en.md` **MD5 is unchanged** (cache: `.translate-hashes.json`). If you hand-edit a translation (`.it/.fr/.es.md`) for a **small targeted change** — instead of running `translate` — you also touch the `.en.md` source, changing its MD5. Without a stamp, the next `translate` run detects the change and **re-translates all languages, overwriting your manual edits**.

**Fix**: after manual translation edits, stamp the EN source so the cache records the current MD5 as done:

```bash
./dev.py mkdocs translate-stamp --file "user/transactions/import/directa.en.md"
./dev.py mkdocs translate --dry-run --file "user/transactions/import/directa.en.md"   # → "up-to-date. Nothing to translate."
```

The stamp updates only `.translate-hashes.json` (tracked in git) — it never rewrites the translation files. Commit it alongside the edited docs.

### Translating by hand: prove the languages equal

When a page is translated by hand (the Italian admin guide became the source of the English one), compare each
language with the English page: `translate-validate --file <page>.en.md --lang it fr es -L` must report 0 errors.
Besides headings, links, fences and inline code, it checks the Mermaid skeleton (ids, arrows, `style`/`classDef`),
content tabs (count, proper names, 4-space body), table rows and cells, the sets of variables / `dev.py` commands /
paths, code that differs by more than comments, nested admonitions and `{: #id }` anchors
(`mkdocs_src/aphra-pipeline/page_equivalence.py`; developer docs: *Equivalence checks* in
`mkdocs_src/docs/developer/docs/translation-pipeline/validation.md#equivalence-checks`). English equal to Italian and
French and Spanish equal to English make the four languages equivalent. Then
`translate-stamp` the `.en.md`: the translations are real, not debt.

### Closing checks: the same as the release pipeline (developer decision, 12/12/2026)

Any work that touches a translation (a pipeline run, a hand edit in IT/FR/ES, a CHANGELOG line, a page moved or
split) ends with **every** docs check of `.github/workflows/release.yml`, not only the ones the task seems to need.
On `dev` these steps only soft-fail (the nightly stays green and lists them in «Soft-failed steps»); on the release
tag they stop it. Each must pass:

```bash
./dev.py mkdocs translate-diff --issues-only                  # rc 0: bold markers, math, headings… counted per page
./dev.py mkdocs translate-validate --hide-localized           # 0 errors (warnings: no new ones)
V=$(grep -m1 -oE '^## \[[0-9][^]]*' CHANGELOG.md | sed 's/^## \[//')     # newest numbered chapter, if any
GITHUB_REF=refs/tags/v$V ./dev.py mkdocs translate-validate --file CHANGELOG.md --hide-localized   # 0 errors
GITHUB_REF=refs/tags/v$V ./dev.py mkdocs translate-diff --issues-only    # rc 0 as if tagged
./dev.py mkdocs check-links                                   # rc 0
./dev.py mkdocs build                                         # strict, rc 0, no new WARNING lines
```

- `translate-diff` and `translate-validate` catch different things: validate can be clean while diff finds a page
  with one `**` or one formula more or less than English. Run both.
- **As if tagged**: without a tag the newest CHANGELOG chapter is «open» and its anomalies are information only
  (`ℹ️ … open chapter`); the tag turns them into errors. The nightly checks only `translate-validate` that way, so the
  `translate-diff` line above is the one that finds them before the release.
- Fix a structural difference in the translation, never in the English page, and keep the translated wording. A
  difference the English page needs is a new English edit, with its own translation and stamp.
- Read the build's log: strict mode surfaces broken in-page anchors and links the validators miss.
- Long commands go under `~/.cache/librefolio-test-tmp/docs.sh` (the docs lock).

### Translation Architecture
- Strategy: `mkdocs-static-i18n` with suffix (`index.en.md`, `index.it.md`)
- LLM: Aphra workflow (Analyze → Translate → Critique → Refine)
- EN-only section: `Developer Manual`
- Cache: `.translate-hashes.json` (MD5-based skip)

## Documentation Style

How a page reads and the MkDocs mechanics (admonitions with their mandatory empty line, one emoji per H1–H3, Mermaid
inline with the ELK layout, English first): skill `docs-style`, which the rule `.claude/rules/mkdocs.md` loads on the
docs pages.
