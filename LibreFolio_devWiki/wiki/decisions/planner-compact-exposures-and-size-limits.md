---
title: "Planner contract 2.1.0: exposures grouped with each name sent once, unread result fields removed, and size limits that go together — an ordinary ETF portfolio had hit the wall"
category: decision
status: resolved
date: 2026-12-23
tags: [backend, frontend, tools, pac-allocator, rebalancer, planner, contract, api, limits, performance, preview, release-1.5]
related:
  - features/F-106
  - features/F-107
  - features/F-108
  - decisions/pac-contract-compacted-before-release
  - decisions/planner-search-time-turns-by-usable-cpus
  - decisions/planner-pause-between-search-rounds
  - decisions/tool-contract-from-pydantic-compiled-renderer
  - sources/release-1.5-planner-2026-12
---

# Decision: a smaller request before a larger limit

## Context

The request of a plan carries the composition of every Asset: type, sectors, countries. Since the app fills those profiles
by itself, the composition became the heaviest part. Each row cost about 129 bytes and repeated the category's name for
every Asset. The Tool platform accepts at most 131 072 bytes per calculation: with full profiles on five Brokers, a PAC of
21 Assets was the largest that passed.

The plugin declares 262 144 bytes, and this misled more than one reader: the platform takes the smaller of the two values
without a word (`effective_operation`), so the limit in force is **131 072**.

## Options Considered

| Form of a composition | Bytes per Asset, full profile | Outcome |
|---|---|---|
| One row per category, with its name (1.4) | 4 171 | replaced |
| Pairs of code and weight | 867 | refused: the generator of the frontend codecs has no fixed-length tuples |
| **Groups with two parallel lists, codes and weights** | **863** | chosen |
| The same, one key per dimension | 827 | refused: it cannot hold two sources of data for one dimension |
| Numbers instead of codes | 597 | refused: a wrong index gives a wrong category, silently, for three more Assets |

Also refused: dropping or merging small rows (it changes the result), and only raising the limit (the solver's memory is
the real cost, see below).

## Decision

- An Asset carries groups `{dimension, provenance_id, category_ids, weights}`; the request carries `exposure_labels`, one
  name per category used. The schema refuses lists of different length, repeated groups, a code with no name and a name no
  Asset uses. Results are identical, names included.
- **One version step for the whole release.** Contract `2.1.0` was opened before the parallel work started, so every change
  widened the same unreleased version. A request written for `2.0.0` keeps valid parameters, except `exposures`.
- **Fields no screen reads leave the result**: `deployment`, a second copy of the uninvested money, most terms of the
  accounting identity. The engine still checks them (`models/outcome.py`).

Largest portfolios that pass now, PAC / selling Rebalancer:

| Brokers | Full composition, before | Full composition, now | Short composition, now |
|---|---|---|---|
| 1 | 27 / 22 | 84 / 51 | 113 / 61 |
| 2 | 25 / 21 | 71 / 46 | 91 / 54 |
| 5 | 21 / 18 | 48 / 35 | 56 / 39 |

After the change the declared routes are about three quarters of the weight: they are the next wall.

- **The answer has a limit too.** It was 262 144 bytes and a plan of about 120 Assets on one Broker was refused **after**
  the whole search. It is now 524 288 bytes. An answer can be about 3.4 times its request, so the two limits must be chosen
  together: raising the first alone moves the refusal to the end of the wait.
- **Raising the request limit** waits for measures of memory and time on the larger portfolios it would let in: not built
  yet.

## The preview of a large portfolio

Three defects of the short calculation that gives today's figures on each step:

- From about 30 Assets on five Brokers it did not finish: a check of the clock was repeated more than a million times
  (`40e62ea95`).
- When the scenario was too large it said that «the calculation is not affected», which was false. It now uses the words of
  the calculation (`97994d8a0`, `9c3fb3adb`).
- Its 4 s counted the start of the worker process, which alone takes 2 to 4 s on a busy server. The 4 s now count from the
  start of the calculation, and the start has up to 10 s of its own (`4d530de40`).

## Consequences

- When a value is clamped by another layer, read the effective one: here `effective_operation`, or the catalogue route.
- Before raising a limit, look at what fills it: the compact form gave more Assets than doubling the limit would have.
- Generated types follow the schema: a compact form that the code generator cannot express is not an option.

## Source files

| Role | Path |
|------|------|
| Grouped exposures, labels | `backend/app/schemas/pac_allocator/request.py` |
| Reading the groups | `backend/app/services/pac_allocator/normalize/assets.py` |
| Request builder of the page | `frontend/src/lib/features/tools/pac-allocator/planner/request.ts` |
| Platform limits | `backend/app/schemas/tools.py` |
| Clamp of an operation | `backend/app/services/tools/catalog.py` |
| Declared limits, preview time | `backend/app/services/tool_plugins/pac_allocator/plugin.py` |
| Fields kept in the engine | `backend/app/services/pac_allocator/models/outcome.py` |
| Preview | `backend/app/services/pac_allocator/preview.py` |
| Tests | `backend/test_scripts/test_schemas/test_pac_planner_schemas.py`, `backend/test_scripts/test_services/test_pac_planner_preview.py`, `backend/test_scripts/test_api/test_pac_planner_tool_api.py` |
| Developer page | `mkdocs_src/docs/developer/backend/pac_allocator/tool_envelope.md` |
| Plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/plan-phase1.5Planner.prompt.md` |
