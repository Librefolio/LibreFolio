# 🗓️ Data Quality and Eligibility {: #data-quality }

Which prices the [risk engine](index.md) trusts, which assets can take part in an analysis, and
what it does with the ones that cannot.

## 📐 Shared Thresholds {: #thresholds }

`backend/app/services/platform/data_quality_thresholds.py` holds the numbers that the portfolio's
data-quality banner, the risk engine and the eligibility check must agree on:

| Constant | Value | Used for |
|---|---|---|
| `STALE_PRICE_THRESHOLD_DAYS` | 7 calendar days | A price older than this is stale; the same distance makes a start "late" or an end "stale" in eligibility and replay coverage. |
| `RISK_MIN_OBSERVATIONS` | 20 | Floor of the statistical analytics and of analysis eligibility. |
| `REPLAY_EXCLUDED_WEIGHT_WARNING_SHARE` | 0.5 | A weighted historical replay warns (`historical_replay_mostly_excluded`) when the excluded holdings weigh more than this. |

`test_data_quality_thresholds.py` fails when a module redefines one of them, or writes a literal
floor of 20 instead of importing `RISK_MIN_OBSERVATIONS`. The reasoning behind the threshold and
behind stored carries is in [Data Quality](../../../../financial-theory/technical-analysis/risk-metrics/data-quality/freshness.md#staleness-threshold).

## 📅 Market Calendar {: #market-calendar }

Some price sources store a row for every calendar day, repeating Friday's close on weekends and
on exchange holidays. Read as quotes, those rows would add zero-return observations to every
joint calendar.

`backend/app/services/assets/market_calendar.py` defines the rule once, for risk and signals
alike: **a row dated on a weekend or on a market holiday whose close equals exactly the close of
the row before it is a carry, not a quote** (`is_market_closed_repeat`). A crypto asset that moves
on a Saturday, or a genuinely flat weekday, stays a quote.

- The holiday table is the union of the weekday holidays of seven QuantLib calendars (`TARGET`,
  `Italy.Exchange`, `Germany.Xetra`, `France.Exchange`, `UnitedKingdom.Exchange`, `Switzerland`,
  `UnitedStates.NYSE`) for 1970–2100. The union is safe because the rule also requires the exact
  repeat.
- The web process never imports QuantLib: a separate `spawn` process, started in the background
  by the application lifespan (`start_market_holiday_prewarm`), builds the table, and the first
  computation that needs it awaits it (`ensure_market_holidays`).
- A build has 120 s; after a failure, weekends alone apply for 10 minutes before the next attempt.
- `RiskService` awaits the table once per request and passes it to every preparation.
  `market_series.mark_market_closed_carries()` turns stored carries into carried points,
  `eligibility.load_price_window_facts()` and `quote_days()` apply the same rule in SQL, and the signal price query
  (`backend/app/services/assets/price_query.py`) applies it when signals are requested.

## ✅ Analysis Eligibility {: #eligibility }

`POST /api/v1/risk/eligibility` says, for each asset, whether it can take part in an analysis of
a period (`RiskService.asset_eligibility`). Each asset is judged on **its own quotes**, not on a
joint calendar (one aggregate query, plus one FX probe per currency at both ends of the period),
so the verdict on one asset never depends on what else is selected.

| Level | Reason | Rule (`analysis_eligibility`) |
|---|---|---|
| `ineligible` | `no_price_history` | Never quoted. |
| | `no_prices` | Quoted, but not in the period: another period can help. |
| | `too_few_quotes` | Fewer than `RISK_MIN_OBSERVATIONS` quotes in the period. |
| | `missing_fx` | Its currency does not convert to the target at both ends of the period. |
| | `zero_price` | A quote of the period, or the one it starts from, is not above zero; `zero_price_date` is its day, the first one. |
| `warning` | `starts_late` | First quote more than 7 days after the start. |
| | `stale_at_end` | Last quote more than 7 days before the end. |
| `eligible` | — | None of the above. |

The response also carries:

- `min_quotes` and `stale_days`, so the client quotes the thresholds instead of copying them;
- `common_range`, from the latest first quote to the earliest last quote of the quoted assets;
- only when the chosen period is what troubles a quoted asset, a `suggested_range` that a second
  reading of the facts has verified to make every quoted asset eligible without warnings.

The quote floor is necessary, not sufficient: analytics count returns on the selection's joint calendar.

## ⏮️ Replay Coverage {: #replay-coverage }

A [historical replay](../../../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)
compares values at the two ends of a crisis window, so it prepares its **own** series over
`replay_range` (`prepare_historical_replay_context()` in `risk/replay.py`), bounded first like the
request's range ([The Range First](request_flow.md#range-first)).

The bounded window drives everything below. The parameters keep the request, so `metadata.params`
echoes it as asked, while `output.replay_range` states the window replayed, the bounded one,
which `metadata.analyzed_range` narrows to the observations found.

**Automatic exclusions.** Before that preparation, every scope asset the user neither proxied nor
excluded is checked with `replay_coverage()`. An asset not priced at both ends within the
staleness threshold is excluded automatically (`no_prices_in_window`, `starts_after_window_start`,
`stale_at_window_start`, `stale_at_window_end`, `missing_fx`, `zero_price`). It neither blocks the
replay nor moves the joint baseline and shortens the replay of every other asset.

**A shorter window.** When a shorter window would bring back the assets its edges exclude, the
service proposes it (`suggested_replay_range`, verified by a second reading in
`verified_replay_range()`) and never applies it. The proposal lies inside the bounded window, so
applying it never walks further than the replay itself could.

**Options.** `proxy_assets` and `excluded_assets` must belong to the scope, and every proxy must
exist, or the replay is `invalid_parameters`.

## 🚫 Exclusions and Warnings {: #exclusions }

A scope asset left without a usable return series is listed in `metadata.excluded_assets` with
its reason, and announced by one `assets_excluded` warning per reason:

- `missing_price`;
- `no_price_source`, for an asset nothing will ever price, with no provider assigned and no stored price;
- `missing_fx`, `invalid_currency`, `insufficient_history`;
- `zero_price`: a price that is not above zero, in any currency, on a day the calculation reads. No close of zero is
  written since release 1.3.0; older rows can hold one. The trajectory layers leave out only the windows that hold it.

A degraded data-quality report adds one `data_quality_degraded` warning per cause: stale prices,
stale or missing FX rates, missing prices, incomplete dates. Which results inherit an exclusion
is described in [Exclusions](../../../../financial-theory/technical-analysis/risk-metrics/data-quality/exclusions.md#exclusions).

For an `asset_set` scope the service also builds the `data_quality.issues` of the lab's
[banner](../../../frontend/data-quality-banner/index.md), with its *Sync* actions: one issue per
category, as on the Dashboard's banner. It reads the configured FX routes with
`load_configured_fx_pair_sets()` (`financial_math/portfolio/data_quality.py`), as the portfolio
report does, so a missing pair falls in the same category on both banners.

## 🗂️ Scenario Catalogue {: #scenario-catalog }

`GET /api/v1/risk/scenario-catalog` serves the typed scenarios the stress editors start from.

- The built-in YAML files under `backend/app/services/risk/scenario_catalog/built_in/`
  (`historical/`, `hypothetical/` and the `geography/` groups) are loaded at startup, and an
  invalid one stops the application.
- Host files placed under `scenario_catalog/historical/` or `scenario_catalog/hypothetical/` in
  the data directory are optional: a rejected one only adds a `host_scenario_rejected` warning to
  the catalogue.
