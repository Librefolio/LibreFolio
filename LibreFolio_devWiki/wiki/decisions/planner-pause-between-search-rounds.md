---
title: "Planner: when the time ends on an unproven plan, show it and ask whether to keep searching — the search waits whole in memory, and the plan shown is never lost"
category: decision
status: resolved
date: 2026-12-22
tags: [backend, frontend, tools, pac-allocator, rebalancer, planner, scip, pause, streaming, memory, release-1.5]
related:
  - features/F-106
  - features/F-107
  - features/F-108
  - decisions/planner-search-time-turns-by-usable-cpus
  - decisions/planner-proof-labels-local-optimum-margin
  - decisions/tool-item-runs-in-owned-process
  - problems/planner-limit-cut-plan-kept-useless-moves
  - sources/release-1.5-planner-2026-12
---

# Decision: pause between two rounds of search

## Context

A search that stops at its time limit has a good plan, but no proof that it is the best. Until 1.4 the only way to look
further was to calculate again from zero. The behaviour was decided on 19/11/2026 and moved out of 1.4; release 1.5
delivers it for both planner Tools.

## Options Considered

- **Calculate again from zero with a longer limit**: refused by the developer, because the work already done would be
  lost.
- **Keep the search alive and ask** — chosen.
- **A countdown on the question**: dropped by the developer. The plan stays in any case, so there is no reason to hurry the
  reader. A fixed sentence says that with no answer within 2
  minutes the plan is kept.

## Decision

The plan appears at once, with two buttons: «Keep searching» and «This is fine».

**When the planner asks.** Only if going on can improve the plan: it is a plan of the prudent model, it is not proven, and
at least one search is still open. A proven plan, «impossible» and «no plan» are final.

**What waits.** Each open search stays in its own process with its model, and the next round resumes the same search. The
last tie-breaks would free that model, so the plan to show gets them on a copy.

**The plan shown never gets worse.** A new round replaces it only with a plan at least as good, stage by stage, in exact
arithmetic.

**The platform** offers this to any Tool, through an operation declared `resumable`:

```mermaid
stateDiagram-v2
    [*] --> Searching
    Searching --> Paused: a round is shown
    Paused --> Searching: continue
    Paused --> Closed: enough, no answer in 120 s, or one of the other reasons
    Searching --> Closed: near the memory limit, a later round fails, or the server stops
    Searching --> Ended: the answer is final
    Closed --> [*]
    Ended --> [*]
```

- The page opens `POST /api/v1/tools/compute/stream?pausable=true`, for a batch of one item. A paused round arrives as a
  `round` line; the answer goes to `POST /api/v1/tools/rounds/{execution_id}`, `continue` or `enough`.
- Each round has the whole time budget again, counted from the answer.
- A `closed` line gives one of seven reasons: `accepted`, `unanswered`, `yielded` (another calculation needed the place),
  `replaced` (the same user started another plan), `memory`, `failed`, `server_stopping`. A server asked to stop closes a
  paused calculation with the plan it shows, and a later round still running ends on the last plan shown. Whatever the reason,
  that plan is the answer.
- A paused calculation does not count against the user's limits, and gives its place to a calculation that waits.

## Memory: it grows with every round, and it is not a leak

Measured on invented portfolios of 40 and 30 Assets on 5 Brokers, against the limit of 1 GiB per calculation:

- Memory grows by 55–115 MB per round and does not fall. The cause is the search itself: over four rounds one paused
  search went from 431 to 3 749 open nodes, and from 55 to 118 MB held by SCIP. Repeating the final step ten times left the
  memory flat.
- A round that ends at 80 % of the limit or more (`round_memory_percent`) offers no pause: its plan is the answer, and the
  page says that the server has no memory for another round. On those portfolios this allowed three rounds with one CPU and
  two with sixteen, where the three searches run together.
- The reading adds the resident memory of every process, so it counts shared pages once per process: 837 MB read, 626 MB
  real. A finer reading would allow more rounds, but the same reading drives the hard stop that protects the server, so
  it did not change in 1.5.
- Not measured inside the Docker image, where the limit and the reading can come from the container.

## Consequences

- The text next to the stop button now says that stopping ends the calculation: when the page closes the stream, the server
  cancels the job. Until 1.4 it said that only the wait ended.
- The pause is certain only with one API process, as in the Docker image. With several, the answer can reach a process that
  does not know the calculation and gets a `409`; the plan on the page stays.
- With the pause the search time is no longer a promise of proof: large portfolios with three currencies can stay «Local
  optimum» after more rounds.

## Source files

| Role | Path |
|------|------|
| State of a pause, who ends it | `backend/app/services/tools/rounds.py` |
| Supervisor, place given up | `backend/app/services/tools/executor.py` |
| Worker that shows a round and waits | `backend/app/services/tools/worker.py` |
| Closed reasons, 120 s, 80 % | `backend/app/schemas/tools.py` |
| Routes | `backend/app/api/v1/tools.py` |
| Searches kept alive | `backend/app/services/pac_allocator/seed_runs.py`, `backend/app/services/pac_allocator/solver.py` |
| Rounds of a plan | `backend/app/services/pac_allocator/planner.py` |
| Question and closing line on the page | `frontend/src/lib/features/tools/pac-allocator/planner/result/SearchPause.svelte`, `frontend/src/lib/features/tools/pac-allocator/planner/result/SearchClosed.svelte` |
| Page state between rounds | `frontend/src/lib/features/tools/pac-allocator/planner/run.svelte.ts` |
| Tests | `backend/test_scripts/test_services/test_tools_executor.py`, `backend/test_scripts/test_services/test_pac_planner_seeds.py`, `frontend/e2e/tools/planner-pause.spec.ts` |
| Developer pages | `mkdocs_src/docs/developer/architecture/patterns/tool_plugins/isolated_execution.md`, `mkdocs_src/docs/developer/architecture/patterns/tool_plugins/api.md`, `mkdocs_src/docs/developer/backend/pac_allocator/solving.md` |
| Plan, memory measurement | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/plan-phase1.5Planner.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/notes/memoria-giri.md` |
