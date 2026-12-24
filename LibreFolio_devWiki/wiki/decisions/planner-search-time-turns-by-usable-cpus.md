---
title: "Planner: each search has its own 30 s — three searches at once from three usable CPUs, in turns below; limits derived per row, phases streamed so the connection never stays silent"
category: decision
status: resolved
date: 2026-11-21
tags: [backend, frontend, tools, pac-allocator, rebalancer, planner, scip, timeouts, cpus, streaming, progress, reverse-proxy, release-1.4, project-67]
related:
  - features/F-106
  - features/F-107
  - features/F-108
  - decisions/planner-proof-labels-local-optimum-margin
  - decisions/pac-scip-searches-exact-replay-certifies
  - problems/planner-same-request-different-plans
  - sources/project67-rebalancer-ingest-2026-12
---

# Decision: the search time, by usable CPUs

## Context

Since 17/11/2026 every Rebalancer request runs **three** searches with fresh random seeds, in parallel processes (the PAC
since SLIP, 02/12), and the developer chose to wait for all three: «direi che bisogna aspettarla altrimenti come facciamo a fare la logica di esclusione?» — two runs that
agree can be refuted by a third with a lower plan, and stopping at two would never see it. On a server with fewer than
three CPUs three parallel searches slow each other down: a CPU quota shares its CPUs among the group's processes whatever
their priority, so under a quota of one CPU each search would get a third of its 30 s. And a long calculation behind a
reverse proxy risks a silent connection that the proxy closes.

## Options Considered

1. **Shorter searches on small machines** — every search loses proof.
2. **Multiply the time allowed** (the developer's first words, 19/11: ×3 with one CPU, ×1.5 with two) — with two CPUs
   ×1.5 leaves the third search 15 s.
3. **Each search always has its own 30 s, in turns** (T5, the developer's «Per me è ok», 19/11) — chosen.

## Decision

- **One product number**: `RUN_LIMIT_MS = 30 000`, one search's limit (`tool_plugins/pac_allocator/plugin.py`).
  Every other value is derived by `plan_policy(turns)` from identities the Tool platform validates.
- **Never more searches at once than usable CPUs** (lot SEEDS-c): the smaller of the CPU affinity and the CPU quota's
  whole CPUs, cgroup v2 or v1, every ancestor counted, never below 1 (`services/tools/cpus.py`, `e998d0059`). Turns =
  ⌈3 / usable CPUs⌉: one turn from three CPUs up, two on two, three on one. A later search starts when one ends.
- **A grace of 5 s between turns** (`RUN_GRACE_SECONDS`): a search that reaches its limit answers a little after it
  (0.05–0.17 s measured), so without the grace the last search would publish less than 30 s.
- **The rows** (window = T·30 + (T−1)·5; soft = window + 14; client = request + 6):

  | Usable CPUs | Turns | Search window | Waiting panel's limit |
  |---|---|---|---|
  | 3 or more | 1 | 30 s | 65 s |
  | 2 | 2 | 65 s | 100 s |
  | 1 | 3 | 100 s | 135 s |

  The developer had approved 60 and 90 s; the grace made them 65 and 100 s (consultant, 21/11, told the developer as information).
  The platform declares the rows with `operations_by_usable_cpus` and picks one when it builds its executor
  (`cb10be83d`, `9369a24ab`); its ceilings were raised for three turns (`6e41305e8`). `server_bound` equals `request` in
  every row: **the margin is zero**, and one more millisecond of queue or cleanup fails validation and removes the whole
  Tool from the catalogue.
- **«Impossible» needs two runs**: once one run says it, the next starts even with no time left, on a short budget.
- **Progress phases** (lot V; the developer's (b) of 11/11 via the session 71: real phases, no percentage): `validate`,
  `model`, `search` («n of m»), `verify`, `report` (`pac_allocator/progress.py`, `85bde0adc`). A message carries a phase
  name and at most two whole counts, never a datum of the scenario or the result. The platform forwards them on
  **`POST /api/v1/tools/compute/stream`**, one JSON line per message, then the result (`986f53660`); `POST /tools/compute`
  is unchanged. With turns, each turn's stages count as new steps (TURNI-4d, `c7caf353f`), so the stream speaks at every
  turn and the connection never stays silent for long.
- **Behind Nginx** the admin guide's reverse-proxy page suggests `proxy_read_timeout 150s;` as a margin over the 135 s
  limit (`84aa353d0`).

## Consequences

- On a one-CPU server a plan can take up to about 1 min 45 s; the waiting panel says so. On G5 about three requests in
  ten have a search that does not close and wait the whole limit with the plan already proven by the other two: the
  accepted cost of the exclusion logic.
- **Size: no request is refused for its size** (the developer, 17/11, `specifica-REB.md` §16.19: «Piano col margine»).
  The consultant's measures on synthetic requests (cloned Assets, fees on every Broker, one request per size, a loaded
  machine): with fees the proof is lost between 21 and 28 Assets on two Brokers, and 60 s does not bring it back; five
  currencies on two Brokers still prove in 11–19 s, four Brokers or more with 7 Assets do not at 28 s; past about 100
  Asset × Broker routes the plan itself is poor, and the margin («within 74 € … 20 598 €») is what shows it
  ([[decisions/planner-proof-labels-local-optimum-margin]]). Time and memory are already bounded: the search stops at
  its limit; the whole calculation's real memory grew 142 → 479 MB from the smallest to the largest request, under the
  Tool's 1 GiB, and the platform stops a job past it; the request and the result have a byte limit, which refuses the
  two largest requests before the engine. *Corrected on 2026-12-24: the plugin asks for 256 KB of request, but the
  platform clamps it to 128 KB (131 072 bytes) — [[decisions/planner-compact-exposures-and-size-limits]].* Keeping 30 s was the consultant's advice, not a developer
  decision.
- **«Pause and resume»** (T1–T4, decided 19/11: the calculation stays alive, shows its plan, waits, resumes; a new
  calculation of the same user closes the paused one; a page that does not answer for 2 minutes closes it; a paused
  calculation yields its place) was not in 1.4. *Delivered in 1.5, for both Tools:
  [[decisions/planner-pause-between-search-rounds]].*
- A budget for the tie-breaks (stages after the score at most `max(the score's seconds, a tenth of the limit)`) was tried
  on six requests (18/11): no plan changed, but it shortens the wait only when no run is slow on its score, and a
  result cut by it reads «time limit». Not built.

## Source files

| Role | Path |
|------|------|
| Limits per turns, rows by CPUs | `backend/app/services/tool_plugins/pac_allocator/plugin.py` |
| Runs, turns, grace, «impossible needs two» | `backend/app/services/pac_allocator/seed_runs.py` |
| Usable CPUs | `backend/app/services/tools/cpus.py` |
| Phases | `backend/app/services/pac_allocator/progress.py` |
| Stream route | `backend/app/api/v1/tools.py` |
| Operation policy, `progress_phases` | `backend/app/schemas/tools.py` |
| Executor tests | `backend/test_scripts/test_services/test_tools_executor.py`, `backend/test_scripts/test_services/test_pac_planner_seeds.py` |
| Tool platform developer page | `mkdocs_src/docs/developer/backend/pac_allocator/tool_envelope.md` |
| Decisions T1–T7 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/decisioni-REB.md` (§14) |
| Search time plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step7SearchTime.prompt.md` |
