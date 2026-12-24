---
title: "FIFO lots at the owner's share: replay whole, then scale each piece at its broker's share (path B)"
category: decision
status: resolved
date: 2026-12-02
tags: [fifo, lots, ownership, sharing, financial-math, ai-export, release-1.4, project-78]
related:
  - entities/lots-analysis-service
  - entities/fifo-lot-engine
  - entities/native-cash
  - features/F-010
  - problems/share-mismatch-warning-never-left-the-classifier
  - problems/lots-failed-when-a-transfer-crossed-the-broker-scope
  - decisions/ai-export-owned-brokers-scope
  - decisions/ai-export-version-bump-once-per-release
  - decisions/ai-export-lots-fifo-and-lifo-side-by-side
  - decisions/financial-math-one-home
  - sources/project78-71-ai-export-prompts-and-open-decisions
---

# Decision: lots count each piece at the share of the broker that holds it

## Context

Positions count each leg at the share of its broker (J-43, D-MF4 = a); a difference between two shares becomes a
result explained by the data-quality report (`ShareMismatch`). The lots analysis read every broker **whole**. In an AI
Export of a portfolio or an asset, on a broker the user co-owns, the two disagreed: on the fake DB one asset showed
5.70 units in the positions and 19 open in the lots, two numbers for one position in the same prompt (78 Q, found
02/12/2026).

A lot knows its brokers: `opening_broker_id`, its custody fragments (one per broker), its closures
(`LotClosure.fragment_id` → fragment → broker). The difficult case is a lot that crosses two **owned** brokers with
**different** shares (a transfer to a non-owned broker already leaves the scope as an adjustment, J-10).

## Options

| | A · one lot, one share (proposed first) | B · each piece at its share (chosen) |
|---|---|---|
| How | after `LOT_SUMMARY`: if every broker the lot touches has the same share *s*, the lot × *s*; otherwise left whole and marked `mixed_whole` | a share parameter in the lots service; opening, fragments and closures each at their broker's share, as the positions engine does |
| Mixed lot | whole, flagged | exact, the difference a result (J-43) |
| Cost | S–M, touches only AI Export loaders | M–L, touches the service the app shares |

**The coordinator chose B (02/12):** with A a mixed lot would again give two numbers for one position; J-43 decides.

## Decision (`033f101ec`)

- **Replay whole, scale after.** Scaling the transactions before the engine breaks transfers between different shares
  (the leg out × 0.3 does not match the leg in × 1). The FIFO engine replays whole quantities; the pure module
  `financial_math/lots/ownership.py` scales its **result** piece by piece:

  | Piece | Share used | Scaled |
  |---|---|---|
  | custody fragment | its broker (in transit: the broker it left) | quantity |
  | closure | the broker of its fragment | quantity, proceeds, native realized P&L |
  | lot opening | the opening broker | original quantity and cost (a SHORT also its opening proceeds) |
  | open / closed lot | sum of its scaled fragments / closures | open quantity / realized quantity and P&L |

  Unit prices, dates, states and ids never change. Income, fees and taxes are scaled at the share of the broker that
  paid or charged them, before the engine allocates them. A lot whose pieces are all at share 0 leaves. A broker with
  no share, or a closure of a fragment the replay lacks, is an **error**, never a whole broker.
- **The service default stays whole.** `get_lots_analysis(..., apply_ownership_share=False)`: the API and the app's
  lots page are unchanged. With the share, only `LOT_SUMMARY` and the replay-free analyses are allowed; another analysis
  raises `ValueError` — never a mix of scaled and whole pieces. Shares come from
  `native_cash.broker_shares(..., apply_ownership_share=True)`, the positions' own function.
- **Who asks for it:** the AI Export loaders, through `counts_ownership_share(scope)` — true for portfolio and asset,
  false in the broker domain (R11: a broker page counts the broker whole).
- **A mixed lot:** opening quantity is no longer open + realized; the difference lands in the P&L as the positions'
  `ShareMismatch` does. No new data-quality warning: the portfolio's report already carries it.

## Consequences

- Versions +1 over 1.3.0, component, catalogue placeholder and `COMPACT_COMPONENT_VERSIONS` together:
  `portfolio.fifo_summary` 3 → 4, `portfolio.fifo_lots` 3 → 4, `asset.lot_detail` 4 → 5; the broker's stay. The
  `fifo_methodology` line says the basis ([[decisions/ai-export-version-bump-once-per-release]]).
- Before/after on the frozen fake DB (13 analyses × 3 detail levels): only portfolio and asset prompts carrying lots on
  a broker under 100 % changed; broker prompts identical.
- Extending the share to histories, the Gantt or custody views needs its own work: those read pieces and transactions
  elsewhere, so they refuse rather than change silently.

## Source files

| Role | Path |
|------|------|
| Per-piece scaling (pure) | `backend/app/services/financial_math/lots/ownership.py` |
| Service flag and guard | `backend/app/services/portfolio/lots_analysis_service.py` |
| Broker shares | `backend/app/services/financial_math/native_cash.py` |
| AI Export loaders | `backend/app/services/ai_export/components/asset_resources.py`, `backend/app/services/ai_export/components/payloads/portfolio_broker.py` |
| Tests | `backend/test_scripts/test_services/test_financial_math/test_lots_ownership.py`, `backend/test_scripts/test_services/test_financial/test_lots_ownership_share.py`, `backend/test_scripts/test_services/test_ai_export_lots_ownership_share.py` |
| Analysis and decision | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/Q-scala-proprieta-analisi.md`, `.../Q-analisi-implementazione.md` |
