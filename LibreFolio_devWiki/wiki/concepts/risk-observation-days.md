---
title: "Observation days: on which days the portfolio's return is read"
category: concept
tags: [risk, portfolio, calendar, observation-days, volatility, beta, stale-price, release-1.5]
related:
  - decisions/portfolio-risk-reads-its-own-daily-series
  - decisions/yearly-returns-over-the-portfolio-life
  - entities/risk-trajectory
  - problems/annualization-factor-not-coverage
  - problems/zero-price-failed-the-whole-risk-page
  - features/F-110
---

# Concept: observation days

## Definition

The engine values a portfolio on every calendar day, but a day on which nothing held was quoted is a zero return no market
produced: counting it lowers volatility and beta. Risk therefore reads the portfolio's return only on its **observation
days**, and compounds the return across the days between them. The rule is `observation_days()` in `risk/results.py`.

## The rule

1. A day on which an asset held **that day** has a quote of its own. Not the assets held at the end of the period: read
   that way, a fall lived through an asset sold since could vanish from the maximum drawdown.
2. A day without a quote is **held back** by an asset that may have moved: from the first quote it has in its whole
   history to the day its last one goes stale (7 days). Outside that stretch it stands still, like cash.
3. When everything held stands still, the days any of the portfolio's assets was quoted count, at zero: the market was open.
4. **The closing move**: after the last observation of a period, the last day the value moved is one more observation;
   none if it did not move (`closing_move`). A sale, an interest or a new exchange rate after the last quote belonged to
   no return before, so Risk could differ from the Dashboard.

## Traps met on the way

| Tempting shortcut | What it does |
|---|---|
| An asset holds a day back for 7 days after **each** quote | An asset quoted once a month: beta falls from about 0.9 to 0.1. Between two quotes it moved, and a zero there is false |
| Only the days a held asset is quoted, to the letter | Years of cash or of never-quoted loans collapse into one observation with months of benchmark inside |
| The first quote **inside the period** as the start | The same day is an observation or not depending on where the reading starts |
| The period's last day as the closing observation | Same return, but annualized figures drift down with every quiet day that passes |
| An asset left out of the single-asset measures loses its days | A weekly calendar replaces the daily one: a fifth of the observations, with no warning |

## Where it applies

- The period's measures, every window of the trajectory and every yearly bar close the same way: one function for the three.
- The closing day also holds in the comparison with a benchmark, at the benchmark's last price if it is not stale.
- Declared limit: rule 3 reads every asset of the request, so a reading that starts earlier can add still days.

## Source files

| Role | Path |
|------|------|
| Observation days | `backend/app/services/risk/results.py` |
| Closing move, levels | `backend/app/services/risk/level_chain.py` |
| When each asset was held | `backend/app/services/financial_math/portfolio/held_spans.py` |
| Closing-move tests | `backend/test_scripts/test_services/test_risk_closing_move.py` |
| Theory | `mkdocs_src/docs/financial-theory/technical-analysis/risk-metrics/data-quality/alignment.en.md` |
