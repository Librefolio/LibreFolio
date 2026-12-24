---
title: "One stored price of zero failed the whole risk page"
category: problem
status: resolved
date: 2026-12-23
tags: [risk, prices, zero-price, data-quality, errors, release-1.5]
related:
  - features/F-110
  - concepts/risk-observation-days
  - entities/risk-trajectory
  - sources/release15-trajectory-2026-12
---

# Problem: a price of zero

## Symptoms

With one asset holding a zero among its stored prices, a risk request ended in an error, for the other assets too.

## Root cause

A return divides by a price, so the preparation of the series refused the zero, and the refusal belonged to the **request**,
not to the asset. New prices of zero are refused when they are written; the row can only come from an old install, so no
test had one.

## Fix

- An asset with a zero on a day a measure reads (the day before the range included) is **left out of the measures on single
  assets**, and each names it with the reason `zero_price`. The request answers.
- **The portfolio's own series keeps it**: it is measured on what was held, on the days it was quoted, that asset included.
  Leaving it out would also have removed its days from the calendar, which thins the observations with no warning.
- In the trajectory an asset loses only the **windows** that hold the zero.

*Known limit, left on purpose*: a portfolio made only of an asset at zero to the very end does not show the loss as an
observation.

## Lesson

A bad datum of one subject is the absence of that subject, with a reason, never an error of the request. And leaving a
subject out of the measures is not leaving it out of the calendar: decide the two separately.

Source: [[sources/release15-trajectory-2026-12]].

## Source files

| Role | Path |
|------|------|
| Series preparation | `backend/app/services/market_series.py` |
| Eligibility and the reason | `backend/app/services/risk/eligibility.py` |
| Tests on every surface | `backend/test_scripts/test_services/test_risk_zero_price.py` |
