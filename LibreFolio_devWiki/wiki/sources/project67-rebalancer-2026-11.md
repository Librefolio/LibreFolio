---
title: "Project 67 — the Portfolio Rebalancer and the common planner engine (release 1.4)"
category: source
source_type: plan
date_ingested: 2026-12-04
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/
tags: [pac-allocator, rebalancer, planner, scip, tools, release-1.4, project-67]
related:
  - features/F-108
  - features/F-107
  - decisions/planner-one-score-objective
  - problems/planner-same-request-different-plans
  - sources/phase00-pac-rebalancer-design-2026-09
  - sources/project67-rebalancer-ingest-2026-12
---

# Source: project 67, the Portfolio Rebalancer

## Summary
The folder `Release_2/Phase_1.4/67_rebalancer/` of the developer journal holds project 67 of release 1.4: the analysis,
the specification and the contract of the Rebalancer (`specifica-REB.md`, `contratto-REB.md`), the decisions taken with
the developer (`decisioni-REB.md`, M1–M34 and their follow-ups), and eight block plans: foundations, the single
objective, sales and taxes, the broker profile, the interface, tests and docs, the search time (three searches in turns
by usable CPUs), and SLIP — the PAC moved onto the common engine. «Invest only» was delivered; the block on sales and
taxes (approved 12/11/2026, «tappa 2») is not delivered at 04/12/2026: the app shows «Invest and sell» as coming soon.
*Delivered in 1.5: [[decisions/rebalancer-invest-and-sell-taxes-in-the-plan]].*
This page was a short filing made with F-108 (04/12/2026); the full ingest of the folder is
[[sources/project67-rebalancer-ingest-2026-12]] (10/12/2026).

## Key Takeaways
- Both planner Tools minimise one score, `plan_score = λ·D/R + C`, with a target fidelity chosen by the user —
  [[decisions/planner-one-score-objective]].
- Every request runs three searches with random seeds; a plan is proven only when a second search confirms it. On a
  large request the published plan can differ by cents between calls —
  [[problems/planner-same-request-different-plans]].
- One FX direction per Broker and currency pair, in SCIP and in the exact replay (V7, 12/11/2026).
- The Tool platform gained progress phases, a streaming compute route and time limits by usable CPUs; contract
  `2.0.0` with a `preview` operation.
- Sales and taxes are modelled but gated off in both Tools; the tax formulas move to `financial_math/` with the sales.

## Wiki Pages Updated
- [[features/F-108]] — rewritten: `planned` → `documented`.
- [[features/F-107]] — the sentences 1.4 made false; a status row.
- [[decisions/planner-one-score-objective]] — new.
- [[problems/planner-same-request-different-plans]] — new.
- [[decisions/pac-lexicographic-fixed-l2-objective]] — superseded.
- [[decisions/pac-contract-compacted-before-release]] — the `2.0.0` note.
- [[decisions/pac-scip-searches-exact-replay-certifies]] — the three seeded searches.
- [[features/registry]] and [[domains/calculations]] — the F-108 row and counts.

## Source files

| Role | Path |
|------|------|
| General plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Rebalancer.prompt.md` |
| Decisions | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/decisioni-REB.md` |
| Specification | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/specifica-REB.md` |
| Contract | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/contratto-REB.md` |
| Single objective | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step2SingleObjective.prompt.md` |
| Search time | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step7SearchTime.prompt.md` |
| SLIP | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step8Slip.prompt.md` |
