---
title: "Income spent on a purchase the same day was counted as new capital"
category: problem
status: resolved
date: 2026-11-24
tags: [portfolio-engine, cash, k-r-split, dividend, drip, intraday-order, financial-math, project-79, release-1.4]
related:
  - concepts/3-pool-cash-model
  - entities/portfolio-engine
  - decisions/reward-income-in-kind
  - decisions/lots-fifo-and-lifo-one-request
  - sources/release14-rewards-lifo-global-view-2026-11
---

# Problem: a same-day dividend reinvested read as money the user put in

## Symptom

A dividend paid and spent on a purchase the same day — a broker's automatic reinvestment (DRIP) — was shown as
**new capital**: in the Growth chart's purchases (`new / reinvested`) and in the split of cash between money
deposited (K) and money the portfolio generated (R). Net worth, P&L and income were right.

Example: deposit 1 000, buy for 900 (K 100, R 0). A dividend of 30 is reinvested the same day in a 30 BUY. Expected:
K 100, R 0, the BUY 30 «reinvested». Shown: K 70, R 30, the BUY 30 «new capital» — as if the user had bought with their
own money and still held the dividend in cash. With the BUY on the next day the figures were already right.

## Root cause

The [[concepts/3-pool-cash-model]] makes a BUY drain R first, then K. Inside one day `daily_state.py` replayed the
rows in a fixed order: position additions (quantity > 0), then reductions, then **the non-position rows**, cash income
included. So the BUY drew on K before the DIVIDEND reached R. The same fact gave two answers depending on whether the
income came the day before or the same day.

Found on 23/11/2026 by the STK-1 worker while comparing a REWARD with the pair it stands for, DIVIDEND + BUY the same
day ([[decisions/reward-income-in-kind]]): the golden test could not compare the K/R split. The REWARD itself was
never affected, since it moves no cash.

## Fix

`f122de87d` (24/11/2026, lane 80, decision of the developer P-21: fix it in 1.4): the day order is now **cash income
(DIVIDEND, INTEREST) first**, then additions, reductions and the other rows. Cash income is recognised with
`income.CASH_INCOME_TYPES` and `transaction_type_code`, the layer's one home. The other rows keep their order,
including J2 (a linked cash arrival after its same-day departure).

The change reaches beyond the DRIP, by the same rule, and was accepted as a direct consequence:

- **any** day with cash income and a purchase at the same broker: deposit 1 000, buy 1 000 and interest 100 on one
  day now give K 100 / R 0 and a purchase 900 new / 100 reinvested (before: 0 / 100 and 1 000 / 0);
- a FEE or TAX of the same day is paid from that income first (the tax withheld on a DRIP);
- a realized loss of the same day consumes that income before the capital.

Tests: `TestDividendReinvestedSameDay` and `test_a_withheld_tax_is_paid_from_the_dividend` in
`test_reward_equivalence.py` (10 red on the old order), `TestSameDayIncome` in `test_cash_decomposition.py`; three
older tests there moved their income to the next day to keep their story. The golden REWARD test now compares the K/R
split too. CHANGELOG 1.4, 🐛 Fixed.

## Lesson

Transactions carry a day, not a time, so **every engine that replays a day needs an explicit intraday order**, and
each order is a domain rule, not an implementation detail. LibreFolio has two, and they are different on purpose:

| Engine | Order inside a day | Why |
|---|---|---|
| Portfolio engine (`daily_state.py`) | cash income, additions, reductions, other non-position rows | the K/R pools: an income spent the same day must be in R first |
| Lot engine (`_EVENT_PHASES`) | transfer departures, arrivals, splits, merged rewards, inflows, outflows | the lots: inflows before outflows, so a sale never fails or opens a short against a same-day purchase ([[decisions/lots-fifo-and-lifo-one-request]], D4) |

Do not merge them: the lot engine does not see cash, and the portfolio engine does not match lots.

## Source files

| Role | Path |
|------|------|
| Day order of the cash pools | `backend/app/services/financial_math/portfolio/daily_state.py` |
| Cash income types | `backend/app/services/financial_math/income.py` |
| Tests | `backend/test_scripts/test_services/test_financial_math/test_reward_equivalence.py`, `backend/test_scripts/test_services/test_financial/test_portfolio_engine/test_cash_decomposition.py` |
| Theory (ordering note) | `mkdocs_src/docs/financial-theory/technical-analysis/performance-metrics/portfolio-engine/index.en.md` |
| Explanation for the developer | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/79_stakingRewards/spiegazione-STK1-1-dividendo-reinvestito.md` |
