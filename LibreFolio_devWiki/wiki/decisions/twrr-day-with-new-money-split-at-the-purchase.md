---
title: "TWRR of a day with new money: the day is cut at the purchase, and a day from zero counts"
category: decision
status: resolved
date: 2026-12-22
tags: [financial-math, twrr, mwrr, returns, deposits, fees, portfolio, release-1.5]
related:
  - concepts/twrr-mwrr-algorithms
  - decisions/portfolio-risk-reads-its-own-daily-series
  - decisions/mwrr-boundary-fix
  - problems/mwrr-pole-dataless-period-start
  - features/F-058
  - entities/portfolio-engine
  - sources/release15-trajectory-2026-12
---

# Decision: where in the day new money starts to work

## Context

The daily return divided the day's gain by yesterday's value and took the deposit out at the end of the day. When the
deposit was invested the same day, its gain counted and its money did not: with 50 € held, 5 000 € deposited and invested,
and a close at −2 %, the day read **−200 %**. With one price per day no rule is exact in every case: it depends on when
the money came in.

## Options considered

| Case (invented numbers) | Right | Before | (a) deposits at the start of the day | (c) cut at the purchase |
|---|---:|---:|---:|---:|
| 50 € held; 5 000 € in and invested, close −2 % | −1.98 % | −200 % | −1.98 % | −1.98 % |
| 1 000 € that make +2 %; 10 000 € in, left in cash | +2 % | +2 % | **+0.18 %** | +2 % |
| 1 000 € that make +2 %; 500 € more bought at the close | +2 % | +2 % | **+1.33 %** | +2 % |
| the same, bought at yesterday's price | +2 % | +3 % | +2 % | +2.67 % |

- **(a)** is simple and wrong whenever the new money rests: it dilutes a return that was right.
- **(c) without the costs** multiplies a purchase fee by the size of the deposit (−11.75 % instead of −2.04 % for a 5 €
  fee on the first case). So costs travel with the purchase.

## Decision — rule (c), the developer, 22/12/2026

`r = (V₁ − F − G) / V₀ × V₁ / (V₁ − G) − 1`, with V₀ and V₁ the values of yesterday and today, F the net deposit and G what
the day's purchases gained from the price paid to the close, less their costs. Without a net deposit the old formula
stands. One home, `_sub_period_return`, read by the Dashboard, Risk and AI Export.

- **Costs follow their movement.** Second half of the day: costs linked to a purchase or a deposit of the day, costs linked
  to nothing, the slip of the day's currency conversions. First half: costs linked to a sale, an income, a withdrawal or a
  movement of another day.
- **A day that starts from exactly zero counts**, from the price paid to the close: a portfolio's first day, or the day an
  emptied one is filled again. The MWRR opens at the same place, the close less that day's gain
  (`opening_value_from_zero`): otherwise the «timing effect» showed 2 points on a single deposit, where there is no timing.
- **A day that starts below zero returns 0.** On a negative base the sign was wrong: from −100 to −50 read −50 %.
- **An asset that arrives in kind is not a purchase of the day.**

## Consequences

- Numbers move only on days with a net deposit; the simple ROI is unchanged.
- **Declared limits**: the rule cannot know which money paid for a purchase, nor how far the other assets had already
  moved. The error never exceeds the day's move of what was bought.
- A return of −100 % or less no longer fails the whole risk request: only the measures that need the series are undefined.
- AI Export's performance rows start from the opening of the period (0), not from the first point, which can now differ
  from 0.

Source: [[sources/release15-trajectory-2026-12]]. See also [[concepts/risk-observation-days]].

## Source files

| Role | Path |
|------|------|
| The rule | `backend/app/services/financial_math/returns.py` (`_sub_period_return`, `period_twrr`, `period_mwrr`) |
| What the day's purchases gained | `backend/app/services/financial_math/portfolio/purchase_gain.py` |
| The opening from zero | `backend/app/services/financial_math/portfolio/derived_views.py` |
| Theory | `mkdocs_src/docs/financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.en.md` |
| Theory (MWRR) | `mkdocs_src/docs/financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.en.md` |
