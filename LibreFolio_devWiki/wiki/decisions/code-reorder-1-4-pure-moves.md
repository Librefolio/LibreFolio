---
title: "The 1.4 code reorder (lanes 63 and 64): pure moves proved by an OpenAPI dump, no re-exports, and a stop where a move would rewrite reactive state"
category: decision
status: resolved
date: 2026-11-11
tags: [backend, frontend, refactor, architecture, layering, openapi, svelte5, reorder, release-1.4, lane-63, lane-64]
related:
  - decisions/utils-leaf-functions-only
  - decisions/fx-gap-exclude-and-warn-fx-issues
  - concepts/svelte5-runes
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Decision: how the 1.4 reorder moved code, and where it stopped

## Context

The 1.3 backlog carried a list of large files and misplaced modules: `api/v1/brokers.py`, `brim_provider.py` (2 428
lines), `portfolio_service.py`, `schemas/risk.py` (1 865) and `schemas/signals.py` (1 372), loose modules in
`services/`, frontend components still under `lib/components/{fx,assets}` and chart primitives that imported feature
code. Release 1.4 gave them two mechanical lanes in a «quiet window» (wave B, 10–11/11/2026): 63 for the backend, 64
for the frontend, each run in sequence while the project lanes waited.

## Decision — the rule of every lot

- **A pure move**: same URLs, `operationId`, tags and behaviour; `./dev.py api sync` with no diff; the domain's suites;
  `check-orphans`. Beyond `api sync`, lane 63 dumped `app.openapi()` before and after and compared the dictionary and the
  path order. That dump caught a real slip: the first cut of W3 lost the decorator of `/duplicates` (off by one).
- **Moved, not rewritten**: AST scripts moved nodes as they were, then `ruff` removed the unused imports; callers (app
  and tests) were re-targeted by script.
- **No re-exports.** Every importer points at the new module by name (125 for the portfolio schemas, 138 for risk and
  signals). A façade module would keep two addresses for one name.
- **Cross-references as module attributes** (`storage.X`, `engine_facts.X`), not imported names, so a test's
  `monkeypatch` on the defining module reaches every user. Corollary: a test patches the module that **uses** the name
  (`wac_module._wac_cache`, `report_module._portfolio_l2_cache`).
- **Frontend**: `git mv` plus a rewrite of every specifier (`$lib/…`, relative, `vi.mock`, dynamic imports) and of the
  path strings in the runner, docs, wiki and gates; a dry run first; after each lot `npm run check`, the touched Vitest
  files and their neighbours, the touched pages' E2E, `check-orphans`, `theme-roles.mjs --check` (a moved file is declared
  with `--split`).

## What moved (backend, lane 63)

| Lot | From → to |
|---|---|
| W3 (`9ce5eab10`) | `api/v1/brokers.py` → `api/v1/brokers/` (`crud`, `access`, `files`, `parse`, `sets`, `lookup`, `guards`), include order = old registration order |
| W4/CP7 (`647c9a407`) | `services/brim/brim_provider.py` keeps the contract; `storage`, `combined_files`, `parsing`, `candidates`, `duplicates` beside it, dependencies one way |
| W5, W6 (`675fbc440`, `3e80c2d3e`) | plugin icons and the 68 sample reports into each plugin's folder (`static/`, samples by `test_file_patterns`) |
| CP-8a/b/c (`52d5c91fe`, `8b82fcc4a`, `f26e5b086`) | `services/portfolio/` package; `PortfolioService` composed of mixins (`data_access`, `summary`, `history`, `positions`, `report`, `wac`, `engine_facts`); `schemas/portfolio/` package |
| CP-9b/9c (`1c2537abf`) | `schemas/risk/` (`vocabulary`, `series`, `scope`, `results`, `outputs`, `scenarios`) and `schemas/signals/`, acyclic |
| CP5 (`b2483920c`) | `api/v1/signals/` (`preview`, `catalog`): the two signal catalogues leave the assets and FX routers, URLs unchanged |
| T-SG (`33dc29721`) | `provider_registry.py` → `services/platform/` |

Kept where they were, on purpose: `market_series.py` (risk, signals and AI Export read it; no fitting home short of an
`analytics/` that does not exist), and all of `utils/` — the 11/11 analysis found nothing safe to move: every module has
callers in several areas or sits under layers (`config`, `logging_config`, `schemas`) that may not import services
([[decisions/utils-leaf-functions-only]]).

## What moved (frontend, lane 64)

| Lot | From → to |
|---|---|
| FE4a/b (`e97c9e531`, `dbf6dcfe6`) | `components/fx/*`, the FX stores and `fxConversionHelper` → `lib/features/fx/` (`fxRoutesStore` and `currencyGraph*` stay shared: risk, settings, transactions and selects use them) |
| FE5a (`45910a54d`) | `components/assets/*` and four asset utilities → `lib/features/assets/` (111 files; `utils/assetIdentifiers` renamed `identifierQuestions`, a homonym) |
| Y4a, Y-7 (`3c4b70a46`, `cae5680d1`) | `lib/charts` → `features/signals`; then the chart primitives depend on a neutral contract, `components/charts/chartSignalContract.ts`, so `components/charts` never imports `features/` |
| FE9+FE10 (`8b2e9f924`) | single-domain utilities and stores into their feature |
| U-B2 (`c946cd374`) | i18n sources next to the code: `lib/features/**/i18n/`, discovered recursively, named after their folder |

## Where it stopped, and why

- **X-R23 b and c** (the Asset Detail page's comparison loading and `loadChartData`) were **not** moved. Only slice a
  (pure helpers, `features/assets/detail/assetDetailChartRequest.ts`, `61c5fc120`) went in. What `loadChartData` reads
  before its first `await`, called from an `$effect`, is a dependency of that effect; moving it into a controller means
  turning 17 page `$state`s into controller fields while keeping the order of reads and the place of every `untrack`. The
  coordinator judged that the risk to reactive tracking outweighed a reorder's gain (11/11).
- **FE11** (file-name suffixes) was dropped: taste without gain, no convention in the source.
- **CP-11** left the lane: it changed what the user sees, so it became a product decision
  ([[decisions/fx-gap-exclude-and-warn-fx-issues]]).

## Consequences

- One name, one address: a grep for a module finds its only path. A wiki page citing an old path is stale, not an alias.
- Tests that patch must name the using module; a patch on a re-export would silently miss.
- Residues: the `calendarReturn` tests still live in `components/charts/priceChartHelpers.test.ts`; `PasswordStrength` is
  still in `components/ui/input`.

## Links
- [[decisions/utils-leaf-functions-only]] — the backend `utils/` rule the 11/11 analysis confirmed.
- [[concepts/svelte5-runes]] — why moving effect-read state is not a pure move.
- Source: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/63_backendReorder/plan-phase02BackendReorder.prompt.md`,
  `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/63_backendReorder/analisi-utils-20261111.md`,
  `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/64_frontendReorder/plan-phase02FrontendReorder.prompt.md`.

## Source files

| Role | Path |
|------|------|
| Brokers API package | `backend/app/api/v1/brokers/__init__.py` |
| BRIM provider cut | `backend/app/services/brim/brim_provider.py`, `backend/app/services/brim/storage.py`, `backend/app/services/brim/parsing.py` |
| Portfolio service mixins | `backend/app/services/portfolio/portfolio_service.py`, `backend/app/services/portfolio/engine_facts.py` |
| Schema packages | `backend/app/schemas/portfolio/__init__.py`, `backend/app/schemas/risk/__init__.py`, `backend/app/schemas/signals/__init__.py` |
| Signals router | `backend/app/api/v1/signals/catalog.py` |
| Provider registry | `backend/app/services/platform/provider_registry.py` |
| Neutral chart contract | `frontend/src/lib/components/charts/chartSignalContract.ts` |
| X-R23 slice a | `frontend/src/lib/features/assets/detail/assetDetailChartRequest.ts` |
| Feature folders | `frontend/src/lib/features/fx/`, `frontend/src/lib/features/assets/`, `frontend/src/lib/features/signals/` |
