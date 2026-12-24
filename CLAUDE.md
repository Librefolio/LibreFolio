# LibreFolio — Claude Code Instructions

## What is LibreFolio

LibreFolio is a **self-hosted, open-source financial portfolio tracker** — alternative to Ghostfolio. It supports traditional assets (ETFs, stocks, bonds, crypto), multi-provider FX rates, technical analysis (EMA, MACD, RSI, Bollinger), import from 11+ brokers, and versioned AI Export for factual datasets and analysis-ready prompts.

## Tech Stack

| Layer | Technology | Details |
|-------|-----------|---------|
| **Backend** | Python 3.13 + FastAPI | SQLModel/SQLite, Alembic, Pipenv |
| **Frontend** | SvelteKit 2 + Svelte 5 | Tailwind CSS 4, ECharts 6, Zodios, Playwright |
| **Docs** | MkDocs Material | i18n (suffix strategy), Mermaid, LaTeX (KaTeX) |
| **Deploy** | Docker single-image | Backend serves frontend as static files |
| **CLI** | `dev.py` | Single entry point for everything |

## Project Structure

```text
LibreFolio/
├── backend/           # Python FastAPI (API, DB, services, providers)
├── frontend/          # SvelteKit SPA (routes, components, stores, i18n)
├── mkdocs_src/        # Documentation (MkDocs Material, i18n)
├── scripts/           # CLI tools (imported by dev.py)
├── dev.py             # Main CLI — ALWAYS use this, never manual commands
└── .github/           # CI workflows, issue templates, commit message rules
```

## Key Architectural Decisions

1. **Frontend or backend — the pole star** (DEC-4 of release 1.5; developer, 16/12/2026). A calculation stays in the frontend only if the user sees it change in real time while typing or choosing: form fields, a selection, column filters, a slider. If it waits for the backend's data anyway, it belongs to the backend. Every frontend exception is declared where it lives, and in the list of rule 6 of the financial-math rule. Example: the Lots table footer sums the rows the user selects or filters, so it stays in the frontend (D-MF6(b) of release 1.3); the reward group row has fixed variants, so it comes from the backend. A frontend exception is a small sum or product kept in a shared helper, never copied (developer decision, 25/10/2026)
2. **FIFO at Runtime** — cost matching computed on-demand, not persisted
3. **Provider Registry Pattern** — auto-discovery for FX, Asset and BRIM providers with `params_schema` for dynamic forms
4. **Multi-Provider with Fallback** — FX rates from ECB→FED→BOE→SNB + MANUAL sentinel
5. **Svelte 5 Runes** — `$state`, `$derived`, `$effect` in new components
6. **Zodios API Client** — types from OpenAPI, Zod runtime validation
7. **Data Separation prod/test** — completely isolated folders
8. **Dual View** — card grid + DataTable for Assets and FX, toggle persisted in localStorage
9. **AI Export Boundary** — backend owns deterministic versioned facts; frontend owns safe prompt rendering, localization, clipboard, and contextual draft memory
10. **One home for financial math** — every financial calculation has one implementation, and its home is `backend/app/services/financial_math/` (where each one lives today: `.claude/rules/backend.md`, «Financial Math — One Home»). Search there before writing a calculation, add new ones there, never keep a local or partial copy, and report any copy you find

## Fundamental Rules

- **Caveman mode ultra — only between agents** (developer decision, 16/12/2026). Use the `caveman` skill at `ultra` intensity in messages between agents and sessions and in your own working notes: max compression, abbrevs, arrows for causality (X → Y). Never with the developer, in the journal, in commits, in docs or in any user-facing text: there, plain readable prose, with every code or short name explained at first use. Off everywhere if the developer says "stop caveman" or "normal mode".
- **ALWAYS use `./dev.py`** for complex operations — never manual commands (in a worktree: `PIPENV_CUSTOM_VENV_NAME=LibreFolio-SAUMUTtc pipenv run python dev.py …`, see «Writing Tests»)
- **Legacy support case-by-case** — tend to migrate to the correct design; keep an old path only with a concrete reason (e.g. not breaking released installs/APIs)
- **Code in English** — comments, docstrings, variables, README
- **Multilingual UI** — only the graphical interface in EN/IT/FR/ES
- **Edit > Rewrite** — prefer targeted edits to avoid regressions
- **A message another program must read: talk to its owner first** (developer decision, 24/12/2026). Before adding or
  changing a notice, warning, code, state or field that another piece of software reads (another service, a script, a
  plugin, another subsystem), ask whoever maintains the reader how it treats a value it does not know, and agree on the
  meaning. Example: a backup notice that means «this backup cannot be restored» is agreed with every program that
  chooses backups by their notices, or it may keep a backup nobody can restore
- **Diagrams for the developer** — when a Markdown document explains a flow, a state machine or who-calls-what, draw it as a Mermaid code block: the developer's editor (MarkText) renders it
- **One Alembic migration per release** (developer decision, 19/10/2026, confirmed 24/10/2026) — between one release and the next there is exactly one migration file, `00N_release_<x_y_z>_schema.py` (1.3: `005_release_1_3_0_schema.py`). A schema change edits that file, never a new revision. Workstreams working in parallel each edit it on their own branch; when the branches are merged, their changes are merged into that one file (never `alembic merge`, never a second head). A file inside a released tag is frozen; `db create-clean` only for fresh/test DBs. Details: `.claude/rules/backend-db.md` «Alembic Migrations»
- **After modifying API** — run `./dev.py api sync` to regenerate TypeScript client
- **After modifying DB models** — edit the release's migration file (rule above) and test the upgrade from the previous release's head; use `db create-clean` only for fresh/test DBs
- **Git: local yes, remote only the developer** (developer decision, 14/10/2026).
  - **Allowed locally**, when the task needs it: commit, merge, fast-forward,
    cherry-pick, branch create and rename.
  - **The developer's alone:** `git push`, force-push, and any change to remotes or to
    remote branches and tags. They push when they want, after their own review.
  - **Coordinated work:** only the coordinator mutates history; child workstreams never
    commit or merge. See `.claude/agents/release-coordinator.md` («Git authority»)
    and `.claude/agents/coordinated-workstream.md` («Git policy»).
  - **Guardrails, always:**
    - **Never destroy work you do not own.** No `reset --hard`, `checkout -- …`,
      `restore`, `clean -fd` or `stash drop` on changes you did not create: a dirty tree
      is someone's open work.
    - **Never rewrite history that already exists on `origin`.** No amend or rebase of
      pushed commits.
    - Delete or force-update a branch only if all of its commits are already in the
      target or preserved elsewhere.
    - Before every history operation, record HEAD and `git status --porcelain`. After
      it, verify HEAD, parents and cleanliness, and report the resulting SHAs.
    - Stage explicit, reviewed paths only. Never `git add -A` on a checkout shared with
      other sessions or with the developer's IDE.
    - Never commit secrets or ignored/generated artifacts.
    - Commit messages follow Conventional Commits: `.github/git-commit-instructions.md`, the one source.

## Terminal Command Rules

- **Where scripts and logs go** (developer decision, 16/12/2026): `~/.cache/librefolio-test-tmp/<lane>/`, where `<lane>` is your runtime lane's name, or outside coordinated work a short name of the task. Never `/tmp`: it is a RAM disk, wiped at reboot, and a long log there eats memory. Written below as `$LF_TMP`.
- **Long commands (>10 lines)** → do NOT paste them directly into the shell. Instead, write the command/script to a file under `$LF_TMP` (e.g. `$LF_TMP/libreFolio_<descr>.sh` or `.py`) and execute that file. This avoids quoting/escape issues and keeps the terminal log readable.
- **Truncated output (`tail`, `head`, `grep -m`, `| head -n`, etc.)** → always `tee` the full output to a file in `$LF_TMP` *before* truncating, so the complete log can be re-inspected without re-running the command. Pattern:
    ```bash
    <command> 2>&1 | tee $LF_TMP/libreFolio_<descr>.log | tail -n 100
    ```
    Then, if more context is needed, read `$LF_TMP/libreFolio_<descr>.log` instead of re-executing the command.
- ⚠️ **`tee` followed by `head` or `grep -m` truncates the log itself.** `head` and `grep -m` close the pipe early, `tee` dies with SIGPIPE, and the log silently loses everything it had not written yet — with exit code 0 (measured: 14–22 thousand of 200 000 lines). Only a consumer that reads to the end, like `tail`, is safe after `tee`. For `head` or `grep -m`, write the file first, or drain the pipe:
    ```bash
    <command> > $LF_TMP/libreFolio_<descr>.log 2>&1; head -n 40 $LF_TMP/libreFolio_<descr>.log
    <command> 2>&1 | tee $LF_TMP/libreFolio_<descr>.log | { head -n 40; cat >/dev/null; }
    ```
- ⚠️ **Never `npx` for frontend tools.** Without a local `node_modules/.bin`, npx (npm 11) queries the registry: plain `npx` installs a missing package into the user cache without asking (no TTY), and even `npx --no-install` silently runs a cached copy when it is the latest published version — in both cases not the version pinned by the lock. Call the locked binary explicitly, `frontend/node_modules/.bin/<tool>`, or an `npm run <script>` from `package.json`: a missing binary then fails with "No such file". `dev.py front build` and `dev.py api client`/`api sync` check `frontend/node_modules/.bin` first and stop with exit 1, naming the missing tools and `npm ci`; `dev.py test` stops before anything starts when `frontend/node_modules/.bin` lacks Vitest or Playwright (J-8). So in a **fresh worktree** run the approved `npm ci` before the first `dev.py test` run that starts the shared backend, even a backend-only one (`server --test` builds the frontend when the build is missing), and before any `dev.py test front-*`, `front build` or `front check`. No manual build is needed after it: the runner and `dev.py mkdocs gallery` run `dev.py server --test --build-only` in the foreground before they start the test server, so a missing or stale debug build and site are built, visibly, outside the startup timeout (300 s, `LIBREFOLIO_TEST_STARTUP_TIMEOUT`), which measures the server start only.
- **Rationale**: avoid re-running expensive commands (tests, builds, db operations) just to see output that was truncated earlier.

## Async I/O Rule (Event Loop Safety)

In `async def` handlers, **every sync library doing I/O** MUST be wrapped in `await asyncio.to_thread(...)`. Never call `requests.get()`, `yf.Ticker().info`, etc. directly — they block the entire event loop. If an endpoint only does light sync I/O (e.g. `Path.exists()`), define it as `def` (not `async def`).

**The one exception: inside an asset provider or an enricher.** The core already runs those plugins' calls in a worker thread, so there sync I/O is called directly, never wrapped (skills `asset-plugin` and `enricher-plugin`).

## Frontend Conventions

- **Svelte 5 Runes**: use `$state()`, `$derived()`, `$effect()` — never old `$:` reactive
- **Tailwind CSS 4**: config via `@theme {}` in `app.css` — no `tailwind.config.ts`
- **Colours and dark mode**: the colour roles of `lib/theme/tokens.css` through their utilities (`bg-lf-card`, `text-lf-muted`, `border-lf-input`…), which change value under `html.dark` — never `dark:` on a role, no new palette class or hand-written colour (ratchet gate). For any new or changed UI: skill `design-system` (the two themes, the palette, the rules); details in `.claude/rules/frontend.md` «Design System»; migrating legacy classes: skill `theme-roles`
- **Icons**: lucide-svelte; in an HTML string, `iconSvg` with the `lucide-static` file, never a hand-written SVG
- **Components and browser features** (the developer, 16/12/2026): our components first, a new one modular
  (`.claude/rules/frontend.md` «Custom components»); every recent browser, *Baseline Widely available* features freely, newer ones as
  progressive enhancement without polyfills; a browser feature that replaces hand-written code only inside the
  shared component, with the same look. A shared component may be changed when a newer browser feature does its
  job better, keeping its look and its callers. Which feature and how: skill `modern-web-guidance`
- **Selectors**: always use `data-testid` — never CSS classes or text (fragile with i18n)
- **Flag and emoji fonts**: the `'LF Flags'` and `'LF Emoji'` faces (`static/lf-flags.css`) lead every font stack, in this order. Flags: Apple's on Apple devices, the self-hosted Noto flags subset elsewhere. Other emoji: Apple's on Apple devices, elsewhere one self-hosted file holding only the emoji the app and the guide write (`scripts/update_js_cache.py` cuts it from a pinned Noto font, keeping what lies inside the face's `unicode-range`). Never name an emoji font in a `font-family`, and never put a digit, `#`, `*`, ©®™ or an arrow in an emoji face's range; a component with its own stack starts it with `'LF Flags', 'LF Emoji'` or wraps the flag in `.emoji-flag`

## Developer Journal & Plan Methodology

Development history is tracked in a separate local repository, beside the main checkout, in its project folder `../LibreFolio_developer_journal/librefolio/`: the journal repository holds one folder per project (`librefolio/` for this app, `librefolio-cloud/` for the hosted service, which commits only its own folder). It has no remote and is not part of the public repository, so a plan is never committed here. Every journal path in these rules is relative to the main checkout; from a worktree, reach it with:

```bash
"$(git rev-parse --path-format=absolute --git-common-dir)/../../LibreFolio_developer_journal/librefolio"
```

The journal is one shared checkout, with no worktrees of its own: a workstream writes only its own files there and never runs Git in it; the coordinator commits them, on `main`, by explicit path. Outside coordinated work, whoever writes a plan commits it.

We follow a structured plan-driven workflow:

1. **Plan** → create a detailed implementation plan (`.prompt.md`)
2. **Execute** → implement the plan
3. **Repeat: BugfixPlan + Execute** → for each issue, create a bugfix plan and execute it
4. **Debug** → final verification pass

### File Naming Convention

Plans are saved with an ordered naming scheme that encodes phase, step, iteration, and bugfix round:

```
plan-phase{NN}{Description}.prompt.md              # Main plan
plan-phase{NN}Step{N}{Description}.prompt.md        # Step-level plan
plan-phase{NN}BugfixMigration.prompt.md             # Bugfix iteration
plan-phase{NN}Step{N}Round{N}-{Description}.prompt.md  # Bugfix round N
plan-phase{NN}Step{N}Round{N}{Suffix}.prompt.md     # Sub-iteration (e.g. part2, part3b)
```

When a plan spawns a follow-up, both files cross-link each other (the original links forward, the new one links back).

### Plan Execution — Progress Tracking Rule

When executing a plan, after completing **EVERY step**, immediately return to the plan `.prompt.md` file and:
1. Mark the step as ✅ completed with date
2. Add a line `> **Note implementazione**: ...` describing what was done
3. If there were **detours** (unexpected fixes, discoveries, errors), note them with `> **⚠️ Fuori pista**: ...`

**Do not wait until the end** — update after each step. If context resets mid-execution, nothing is lost.

### Archive Structure

Since Release 2 the journal is organised by release (`Release_N/`), and each phase is named after the release it
builds (developer decision, 13/12/2026): `Phase_1.1-1.2` (1.1 and 1.2), `Phase_1.3`, `Phase_1.4`, `Phase_1.5`… The
active phase holds one folder per theme:

```
Release_N/
├── Phase_X.Y/                    # ACTIVE release X.Y (today Phase_1.5)
│   ├── ATTIVITA_INIZIO_X.Y.md    # what the release starts from
│   ├── 00_coordination/ondataN/  # coordinator papers, one folder per wave
│   └── NN_<theme>/               # plan-phase<X.Y><Theme>.prompt.md + notes/
├── Phase_1.1-1.2/BACKLOG_POST_1.2.md   # single backlog index, dated sign lines per item
└── phases/                       # ARCHIVE, original folder names kept
    ├── 00-index.md               # one row per archived folder
    └── Phase_X.Y/NN_<theme>/     # archived folders of a release phase
```

A folder is archived only after its open items are verified **on the code**, not on the plan's own ✅; whatever stays open
goes to the next phase (`ATTIVITA_INIZIO_*.md`, `RESIDUO_CLOUD.md`) or to `TODO_FUTURI.md`, by the developer's decision.
The move is a `git mv` inside the journal repository, followed by the link fixer of the `plan-archive` skill.
`RoadmapV4_UI/phases/` and older roadmaps are history (`phase-{NN}-subplan/`, plans grouped by step): leave them as they are.

### Skills

Use the `plan-archive` skill for plan verification and archiving operations (see `.claude/skills/plan-archive/SKILL.md`).


## Persistent Knowledge Layer (devWiki)

`LibreFolio_devWiki/` is the accumulated knowledge base for this project — decisions, patterns, problems solved, entity documentation. It is NOT the source of truth (code is) and NOT user docs (mkdocs is). It is the living memory that compounds across sessions.

**For the main dev agent**, two wiki skills are available:

| Skill | When to Use |
|-------|------------|
| `wiki-search` | At the **start** of a task — enrich context with accumulated knowledge before coding |
| `wiki-file` | At the **end** of a session — preserve discoveries, solved problems, decisions made |

**Rule**: before touching code in a domain with prior history (providers, FIFO, async I/O, FX, etc.), run `wiki-search` first to avoid re-deriving what's already been learned.

**Historian agent**: for full wiki operations (ingest sources, query the wiki, health-check), invoke the `project-historian` agent — the workflows are embedded directly in that agent's instructions.

### Graphify Knowledge Graph

The devWiki is backed by a **graphify knowledge graph** (`LibreFolio_devWiki/graphify-out/graph.json`), built from **docs and code**. graphify scans the repository root, filtered by the allow-list in `/.graphifyignore`: devWiki pages, English MkDocs pages, `backend/app`, `backend/alembic/versions`, `frontend/src/lib` and `frontend/src/routes`. Read its real size from `graphify-out/GRAPH_REPORT.md`, never from prose: code is extracted by AST, docs semantically.

> ⚠️ **The code is in the graph, but the bridge from docs to code is thin.** Only a small share of the edges (about 2% on 08/11/2026) joins a doc to the code. A query about *what the code does* is well covered, and so is one about *what the docs say*. A query about *how a doc page maps to the code* answers partially and **looks complete**.
>
> Before writing a wiki page, run `python3 LibreFolio_devWiki/check_source_paths.py`: every path cited in a `## Source files` table must exist. And remember that **a plan is not a chronicle**: a path read out of a proposal is not a path that was delivered.

- `wiki-search` uses graphify BFS/DFS as primary lookup (much faster than reading raw files)
- `./dev.py graph update` — incremental rebuild after code changes (AST, no LLM); a run with nothing changed leaves graphify-out untouched
- New or changed `.md` pages need the semantic pass: the `graphify` skill run from the repository root with `GRAPHIFY_OUT=LibreFolio_devWiki/graphify-out` (see the `wiki-file` skill)
- `./dev.py graph viz` — regenerates `graph.html` without reclustering; above 15 000 nodes it shows one node per community
- `./dev.py graph query "TOPIC"` and `./dev.py graph path "A" "B"` — BFS query and shortest path from the CLI

## Changelog Rules (CHANGELOG.md)

The repo-root `CHANGELOG.md` is bundled into the app at build time and shown in the
in-app changelog modal (sidebar version click → foldable panels). Keep it accurate.

**Structure** — Keep a Changelog, SemVer:
- One chapter per release: `## [x.y.z] - YYYY-MM-DD` (`## [Unreleased]` has no date
  and is supported — the parser keeps it).
- Inside a chapter: `###` sections, always with the leading emoji —
  `### 🧪 Beta` (beta subsystems), `### ✨ Added`, `### 🔄 Changed`, `### 🐛 Fixed`,
  `### ⚠️ Breaking changes`. Add an optional free-text intro paragraph before the
  first `###` to present the release in two or three sentences.
- `####` theme sub-headings are **mandatory** inside every `###` (e.g.
  `#### 🧠 Technical Analysis — backend Signals platform`); each carries an emoji too.
- The four files `CHANGELOG.md`, `CHANGELOG.it.md`, `CHANGELOG.fr.md`, `CHANGELOG.es.md` keep the same headings and
  entries in the same order. Themes, titles and checks: skill `changelog`.
- The modal folds `##` → `###` → `####` progressively, so headlines must be
  self-explanatory: the detail lives in the bullet list under them.

**Keeping it up to date**:
- While a release is being prepared, its chapter is the single place that accumulates
  user-visible changes (features, fixes, breaking notes) — add entries as work lands.
- On release: set the chapter date, tag `vX.Y.Z`; the next Docker/CI build bundles it.
- Entries are user-facing: no internal refactors unless they change observable behavior.
- The in-app modal also links to the remote file; GitHub Releases notes can point here.

## Writing Tests

**Every test within one runtime lane runs against one shared database and one shared
backend, alongside its neighbours.** So a test may never *assume* — it must *verify*:
no fixed positions, no global counts, no clock waits, no assertions on translated text.
Separate worktrees may run concurrently only when each has a unique pair of
`--test-port` and `--data-dir`; never share either resource between active lanes.
App-managed worktrees reuse the main locked environment without installing a
second one:
`PIPENV_CUSTOM_VENV_NAME=LibreFolio-SAUMUTtc pipenv run python dev.py test ...`.
Plain `pipenv run` from a worktree path may create an empty worktree-specific venv.

**Agent**: for writing, rewriting or repairing any test (backend or frontend), invoke the
`test-author` agent — the rules, the isolation classes, the runner registration and the
definition of done are embedded in `.claude/agents/test-author.md`.

| Skill | When |
|-------|------|
| `testing-backend` | pytest suites, coverage, catalogue |
| `testing-frontend` | Playwright E2E, Vitest, parallelism per block |
| `test-triage` | a red whose cause is not obvious — **before** calling anything "flaky" |

## Test Users

| Username | Password | Role |
|----------|----------|------|
| `e2e_test_user` | `E2eTestPass123!` | Normal user |
| `e2e_test_admin` | `E2eAdminPass123!` | Admin |

## Ports

| Port | Service |
|------|---------|
| 6040 | Backend production (default) |
| 6041 | Backend test mode (default; override per lane) |
| 6042 | MkDocs serve |
| 5173 | Frontend dev (Vite HMR) |


## Commit messages

See `.github/git-commit-instructions.md` (Conventional Commits).
