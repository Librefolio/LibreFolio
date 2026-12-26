---
title: "Release 1.5 — the portfolio backend: files split by theme, three wrong lots, two schemas"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/23_portfolioBackend/
tags: [portfolio, fifo, lots, refactor, performance, database, release-1.5]
related:
  - entities/portfolio-engine
  - entities/portfolio-service
  - entities/fifo-lot-engine
  - entities/lots-analysis-service
  - concepts/d1-income-eligibility-window
  - decisions/financial-math-one-home
  - problems/tests-on-create-all-prove-a-schema-no-install-has
---

# Source: the portfolio backend (release 1.5, folder 23)

## Summary

- **Split by theme**: `PortfolioService` is one mixin per theme; the FIFO engine, the daily state, the lots analysis and the
  models each became several modules. No behaviour moved with a file.
- **Wrong or missing lots**: a purchase and a transfer out on the same day no longer fail the account; income paid after the last
  sale goes to the lots of the last day held, up to 90 days; charges linked to a reward follow its income.
- **Less read**: the engine reads each asset's prices from the last close before its first movement, and columns only.
- **Contract**: three lots analyses with no reader left the API (custody, price and performance histories).
- **Schema**: the models follow the migrations, and a test compares the two.

## A trap worth remembering

Replacing `select(PriceHistory)` with a column read changed the golden test, though no number changed: only the exponents of
some Decimals. The old query returned objects **already in the session**, still holding the values as the test had written
them, not as the database stores them. A golden taken through the ORM's identity map can pin the test's own objects.

## What the code says differently from the plan

The assignment asked for a batch table rewrite to drop `price_history.adjusted_close`; the migration uses a plain
`DROP COLUMN`.

## Source files

| Role | Path |
|------|------|
| Analysis and lots | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/23_portfolioBackend/analisi-K8.md` |
| Models against migrations | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/23_portfolioBackend/DRIFT-CHECKPOINT.md` |
| Result | `backend/app/services/portfolio/`, `backend/app/services/financial_math/` |
