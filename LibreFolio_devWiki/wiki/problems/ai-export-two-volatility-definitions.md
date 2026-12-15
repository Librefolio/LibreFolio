---
title: "AI Export printed two volatilities for one FX pair and period: population vs sample deviation"
category: problem
status: resolved
date: 2026-11-25
tags: [ai-export, fx, volatility, financial-math, one-home, versioning, project-78]
related:
  - decisions/financial-math-one-home
  - decisions/ai-export-version-bump-once-per-release
  - decisions/ai-export-protection-and-market-regime
  - entities/ai-export-snapshot-service
  - sources/project78-71-ai-export-prompts-and-open-decisions
---

# Problem: two definitions of «volatility of returns» inside AI Export

## Symptom

After lot 78 L6 S1 moved `fx.market_summary` to the sample deviation, an FX prompt showed two daily volatilities for
the **same pair and the same period** (on the fake DB 0.1641 % and 0.1629 %): one in the market summary, one in the
conversion-timing context. The bucketed history of FX returns used a third private copy.

## Root cause

AI Export computed the standard deviation of returns by hand in several places. L6 S1 had put
`technical_context._daily_return_volatility` (which feeds `fx.market_summary` and the per-asset volatility) on the Risk
engine's definition (sample, ddof = 1), while `fx_timing_context._daily_return_volatility` — the same calculation,
copied — and the bucket volatility in `asset_fx_technical.py` still called `statistics.pstdev` (population). The factor between the two is √(n/(n−1)): +41 % with 2 returns, +12 % with 5,
+2.4 % with 21 — small on a long window, large on a short bucket. Two of the returns were also written by hand
(`current / previous − 1`) instead of the shared `price_return`. A violation of the «one home for financial math» rule
([[decisions/financial-math-one-home]]) that no test could see, because each figure was right by its own definition.

## Fix (78 L6 S2b, developer's decision: one definition, the sample one; 25/11/2026)

- One helper in `technical_shared/price_series.py` returns `risk.metrics.sample_standard_deviation` of the returns, or nothing under
  two returns (`723c9a844`, `c9e923802`); the hand-written returns go through `price_return` (`f5d794403`,
  `c5f523ba9`, `e0fb3b21b`).
- Versions: `fx.timing_context` v1 → v2 and `fx.returns_volatility` v1 → v2 (their payload values change by
  definition, so the builder changed); `fx.market_summary` already v2 from L6; the OHLC histories untouched. The
  earlier plan had named the wrong components (`asset.ohlc_returns`, `fx.rate_ohlc`): they never held the statistic.
- **A static guard**, test BV-03: no file of the AI Export service may name `pstdev` or `stdev` or import
  `statistics`; a standard deviation there comes from Risk.
- No threshold in backend or renderer read the per-bucket volatility, and no prompt text names the definition, so
  no text changed. CHANGELOG 1.4, Fixed: «the FX volatility is one figure … the sample deviation, as the Risk page
  does».

## Lesson

When a lot corrects one copy of a calculation, search for the others in the same lot: correcting one copy of several makes
the prompt **contradict itself**, which is worse than consistent figures on the old definition. A static test that forbids the
primitive (`pstdev`) keeps a fourth copy from appearing.

## Source files

| Role | Path |
|------|------|
| The one helper | `backend/app/services/ai_export/components/technical_shared/price_series.py` |
| Risk's definition | `backend/app/services/risk/metrics.py` (`sample_standard_deviation`) |
| Former copies | `backend/app/services/ai_export/components/technical_context.py`, `backend/app/services/ai_export/components/fx_timing_context.py`, `backend/app/services/ai_export/components/asset_fx_technical.py` |
| Tests, including the static guard | `backend/test_scripts/test_services/test_ai_export_fx_bucket_volatility.py`, `backend/test_scripts/test_services/test_ai_export_fx_timing_invariants.py` |
| Analysis | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/L6-S2b-analisi-implementazione.md` |
