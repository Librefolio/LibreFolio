---
title: "CP-11: one rule for FX gaps — a missing rate excludes and warns (never forward-fill), an old rate warns everywhere (no limit), and missing rates leave `errors` as structured `fx_issues`"
category: decision
status: resolved
date: 2026-11-11
tags: [backend, frontend, fx, data-quality, api, breaking-change, risk, lots, yield-on-cost, release-1.4, lane-63]
related:
  - problems/fx-backward-fill-unbounded-stale-rates
  - problems/stale-price-banner-never-emitted
  - domains/fx
  - features/F-111
  - decisions/financial-math-one-home
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Decision: one rule for exchange-rate gaps, said as data

## Context

There is one conversion, `fx/conversion.convert_bulk`, with unlimited backward-fill («warning yes, limit no», decided
17/10/2026, [[problems/fx-backward-fill-unbounded-stale-rates]]). But each caller decided on its own what to do with
«no rate on or before this day» (a **gap**) and «the rate is 8 days old» (a **stale** rate). On 11/11/2026 lane 63
wrote a one-page analysis with one example (a 10 USD dividend in 2019, the first EUR/USD rate stored in 2020) and asked
the developer three questions. The answers changed what the user sees, not only the code, so the item left the
«pure reorder» lane rules and became lots CP-11a–d.

| Class of caller | The gap | The stale rate (before CP-11) |
|---|---|---|
| Report aggregates (summary, average cost, YoC, cash, engine) | the amount is excluded, the pair lands in `MISSING_FX_RATES` | the engine declared it (`stale_fx_pairs`); lots and YoC did not |
| Series to display (converted prices, events, `/fx/convert`) | the point stays in its own currency with an error **text** | each point carries `fx_rate_date`, `fx_days_back` |
| Risk eligibility | the probe asks a rate on the first and last day: a missing first rate makes the asset ineligible | its own warning |

## Options Considered

1. **The gap**: exclude and warn (today), or forward-fill with the first known rate — the dividend would enter as
   8.90 EUR, a value no rate of that day ever gave.
2. **The stale rate**: warn only where the engine does; **warn everywhere** (numbers unchanged); or limit the fill (for
   example 30 days, then «missing»), which changes numbers and was already refused on 17/10.
3. **Risk**: keep the strict first-day probe, or probe from the first day with a price (more assets eligible, different
   risk numbers).

## Decision

The developer, 11/11/2026 (`analisi-CP11-buchi-di-cambio-20261111.md` §6):

1. **Gap: exclude and warn, never forward-fill.** A forward-filled rate invents economics.
2. **Stale: warn everywhere, no limit** (CP-11a, `cf3565582`): lots analysis and Yield on Cost read the engine's
   `stale_fx_pairs` and show the same «out-of-date rate» notice as the Dashboard; no figure changes.
3. **Risk: the first-day probe stays strict, but the UI names the missing pair and from which date a rate is stored**
   (`0e396aeb9` backend, `6688e0f5d` frontend; merge `30cd3f93a`). The full-run fixes kept missing rates out of the
   series warnings, so the pair is said once (`7bd091491`).
4. **One way to write a pair** (CP-11b, `4bfb52638`): `formatCurrencyPairHtml(from, to, form)` beside
   `formatCurrencyCodeHtml`. Two forms, by meaning: `pair` for a forex pair in general (`$ 🇺🇸 USD / EUR 🇪🇺 €`), and
   `conversion` for an amount converted in a direction (`$ 🇺🇸 USD → EUR 🇪🇺 €`). The direction is FROM/TO, never the
   alphabetical order the pair is stored in; a side without a real symbol omits it. It replaced three spellings (`↔`
   without direction in the banner, `→` in YoC and import, `/` in backend texts).
5. **One reader of a converted rate's provenance** (CP-11c, `0014c678b`): `fx_days_back` in
   `financial_math/fx_rates.py`, used by `/fx/convert`, the event store, the price query, observed prices, YoC and
   average cost. No value changes.
6. **Missing rates as data** (CP-11d, `daf557c73`): the price query, the event query and the conversion endpoints stop
   writing missing rates as text in `errors`. A new `fx_issues` list carries `FxConversionIssue
   {code, from_currency, to_currency, first_date, last_date, count}` — one entry per pair and failure, in the direction
   of the conversion; `code` is `rate_not_found` (the value stays in its own currency) or `event_rate_missing` (an event
   carries no converted value). `errors` keeps the other errors. The regex that compressed the error texts is gone;
   `FxIssueText` keeps `convert_bulk`'s text parity.

## Consequences

- **Breaking change** in the API (CHANGELOG [Unreleased], «Server, API and command line»): a client reading missing
  rates from `errors` must read `fx_issues`. No deprecation period (the project's rule for API removals).
- The frontend draws an issue with `formatCurrencyPairHtml(…, 'conversion')`; the Asset Detail E2E reads `fx_issues`,
  not `errors` (`9b59f738c`).
- An interior gap of a past period is still filled silently by the engine for NAV (the problem page's `accepted` part);
  what changed is that every surface now says when it used an old rate.
- Before CP-11, lane 63 also did the value-free part (T-U1, merge `ee5d3f33c`): `is_stale` / `first_stale_day` in
  `platform/data_quality_thresholds.py` and `missing_pair_infos` in `financial_math/fx_rates.py`, replacing four
  identical copies, proved by parity tests against the old expressions.

## Links
- [[problems/fx-backward-fill-unbounded-stale-rates]] — the unbounded fill this rule keeps.
- [[problems/stale-price-banner-never-emitted]] — the same «say it» rule for prices.
- [[domains/fx]], [[features/F-111]] (the risk message).
- Source: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/63_backendReorder/analisi-CP11-buchi-di-cambio-20261111.md`,
  `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/63_backendReorder/plan-phase02BackendReorder.prompt.md` (CP-11).

## Source files

| Role | Path |
|------|------|
| `FxConversionIssue` | `backend/app/schemas/common.py` |
| Building the issues | `backend/app/services/fx/conversion_issues.py` |
| The one conversion | `backend/app/services/fx/conversion.py` |
| Endpoints: conversion, price query, event query | `backend/app/api/v1/fx/currencies.py`, `backend/app/services/assets/price_query.py`, `backend/app/services/assets/event_store.py` |
| `fx_days_back`, `missing_pair_infos` | `backend/app/services/financial_math/fx_rates.py` |
| `is_stale`, `first_stale_day` | `backend/app/services/platform/data_quality_thresholds.py` |
| Stale rates in lots | `backend/app/services/financial_math/lots/conversions.py` |
| The pair helper | `frontend/src/lib/utils/currency/currencyFormat.ts` |
| The banner | `frontend/src/lib/components/ui/feedback/DataQualityBanner.svelte` |
