---
title: "Projects 75 and 76 — central-bank FX providers and price sources (release 1.4)"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/75_fxCentralBanks/ and 76_cryptoPrices/
tags: [fx, providers, central-banks, coingecko, crypto, prices, plugins, rate-limit, release-1.4, project-75, project-76]
related:
  - concepts/central-bank-fx-plugin-rules
  - problems/fed-boe-fx-rates-wrong-direction-and-series
  - problems/fx-route-stored-another-providers-rate
  - decisions/fx-route-search-shortest-plus-next-level
  - decisions/live-prices-read-in-bulk-per-provider
  - decisions/plugin-call-counters-calendar-windows
  - decisions/plugin-settings-groups-readiness-allow-lists
  - decisions/coingecko-price-source-choices
  - domains/fx
  - features/F-015
  - features/F-017
---

# Source: projects 75 (FX central banks) and 76 (crypto prices) of release 1.4

## Summary

Two projects of release 1.4, run in parallel lanes from 16/11/2026 and merged into `dev_release2` by 20/11/2026, with
follow-ups until early December.

- **Project 75** (`75_fxCentralBanks/`): a research over the world's central banks and aggregators (one note per region), then three waves.
  Wave 0 repaired FED and BOE (16/11). Wave 1 added BDI, BCB, NORGES, NBU, BOC (merge `1854fcd09`). Wave 2 added
  BANXICO, CNB, SARB, BCRP, TRM, CBC, CBN, CBK, RBI, BOG, BNR, BOI, NBP, BCRA, BOK (last merge 20/11, `9f37aab3b`), made
  XDR a currency every bank that publishes it serves, and changed how the route window searches chains.
- **Project 76** (`76_cryptoPrices/`): CoinGecko as a price source, and the core machinery it needed for every plugin
  family — bulk live prices per provider, a per-provider freshness, shared settings groups, a readiness check for
  plugins that need settings, instance allow-lists of providers, call counters with administrator limits, and a
  menu and search for Settings › Plugins.

## Key Takeaways

- Twenty new FX providers, **no shared parser**: each bank is a self-contained plugin under common rules (direction
  test, D2 dates, format check, request budget, anti-bot never bypassed, synthetic fixtures) —
  [[concepts/central-bank-fx-plugin-rules]].
- FED stored 16 currencies upside down and BOE downloaded nothing (and read the wrong euro series); stored rows are
  not rewritten, a «Sync All» over «All» repairs them — [[problems/fed-boe-fx-rates-wrong-direction-and-series]].
- A pair with two answering routes could store one route's rate under the other's provider, since 1.3.0; legs are
  now keyed by provider — [[problems/fx-route-stored-another-providers-rate]].
- The `wait_for(120)` in the FX sync never cuts a slow provider: a slow fetch slows the whole sync. Hence the request
  budget of every plugin.
- The route window searches the shortest routes plus the next length (cap 4), in a Web Worker, drawing 200 chains per
  group — [[decisions/fx-route-search-shortest-plus-next-level]].
- Live prices are read once per provider group (Yahoo's v7 quote list, CoinGecko's `/simple/price`), with an aligned
  expiry, a group stamp and single-flight; a live quote never replaces a past close —
  [[decisions/live-prices-read-in-bulk-per-provider]].
- Every call to an outside service is counted in five UTC calendar windows by one atomic SQLite statement; an
  administrator can cap each window, and a full window behaves like a 429 —
  [[decisions/plugin-call-counters-calendar-windows]].
- Shared settings groups owned by the core, one readiness check, `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` /
  `LIBREFOLIO_FX_PROVIDERS_ENABLED` — [[decisions/plugin-settings-groups-readiness-allow-lists]].
- CoinGecko: Demo plan, one year of history and no fallback (CSV import for older days), `COINGECKO_ID`, attribution
  only on its own card and page — [[decisions/coingecko-price-source-choices]].

## Smaller facts worth keeping

- **Provider note levels.** `warning_level` on `FXRateProvider` (`"warning"` ⚠️ default, `"info"` ℹ️), exposed by
  `GET /fx/providers` (`943d14333`). FED, BCRP, TRM, CBC and BNR use `info`; BDI and the undocumented endpoints (CBN, CBK, BOG) use
  `warning`, and so does SNB by the base's default. The per-provider levels are in `.claude/rules/backend-providers-fx.md`.
- **One FX sync per pair at a time** (project 81, U35, `b210c96b0`). `fx/sync_claims.py` keeps an in-process registry
  of the pairs being synced, keyed alphabetically. `POST /fx/currencies/sync` claims all its pairs or none; a busy pair
  answers **409** `{"code": "fx_sync_in_progress", "pairs": [{"pair", "started_at"}]}`. The weekly job claims the free
  pairs and leaves the busy ones to the sync already running. The claim has no `await` between check and claim, so it
  is atomic on the event loop. **In-process on purpose**: with several uvicorn workers each has its own registry, and
  two syncs of one pair on two workers still write the same rows by upsert, as before. The interface switches the
  pair's Sync buttons off and «Sync All» counts for every pair it covers.
- **BDI's icon is served by LibreFolio** (`frontend/static/icons/fx/bdi.png`): the bank's site does not let other sites
  show its favicon. A commented exception to «icon = the bank's favicon URL».
- **Licences for the cloud.** BDI, SARB, RBI, BCRA and CBN have terms that forbid redistribution or commercial use, or
  none found: allowed on self-hosted instances, listed in the journal's cloud reminder to be switched off in the
  managed profile.
- **Open at 10/12/2026**: the external tests and live checks of BANXICO and BOK with a real key (developer decision
  Q1, «go ahead meanwhile»); the final manual check of one pair per provider.
- **Settings › Plugins** gained a menu by family (All, To configure, Prices, FX rates, Imports, Tools, Asset profile,
  Shared) and a search over names, descriptions and setting labels in the page's language, kept in the address
  (wave S). These are UI facts, recorded here only.

## Wiki Pages Updated

- [[concepts/central-bank-fx-plugin-rules]] — new.
- [[problems/fed-boe-fx-rates-wrong-direction-and-series]] — new.
- [[problems/fx-route-stored-another-providers-rate]] — new.
- [[decisions/fx-route-search-shortest-plus-next-level]] — new.
- [[decisions/live-prices-read-in-bulk-per-provider]] — new.
- [[decisions/plugin-call-counters-calendar-windows]] — new.
- [[decisions/plugin-settings-groups-readiness-allow-lists]] — new.
- [[decisions/coingecko-price-source-choices]] — new.

## Source files

| Role | Path |
|------|------|
| FX plugins | `backend/app/services/fx_providers/` |
| FX core (base, runtime, sync, claims) | `backend/app/services/fx/base.py`, `backend/app/services/fx/runtime.py`, `backend/app/services/fx/sync.py`, `backend/app/services/fx/sync_claims.py` |
| FX sync endpoint (409) | `backend/app/api/v1/fx/currencies.py` |
| Weekly FX job | `backend/app/services/platform/scheduler/jobs.py` |
| Route search | `frontend/src/lib/utils/currency/currencyGraph.ts`, `frontend/src/lib/workers/currencyRoutes.worker.ts` |
| Bulk live prices | `backend/app/services/assets/bulk_current.py` |
| CoinGecko | `backend/app/services/asset_source_providers/coingecko/plugin.py`, `backend/app/services/coingecko/sdk.py` |
| Counters, limits, groups, readiness | `backend/app/services/platform/call_counter.py`, `backend/app/services/plugin_settings/call_limits.py`, `backend/app/services/plugin_settings/groups/coingecko.py`, `backend/app/services/plugin_settings/readiness.py` |
| BDI icon copy | `frontend/static/icons/fx/bdi.png` |
| FX provider table | `.claude/rules/backend-providers-fx.md` |
| Plans (journal) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/75_fxCentralBanks/plan-phase02FxCentralBanks.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/75_fxCentralBanks/plan-phase02FxCentralBanksOndata2.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/76_cryptoPrices/plan-phase02CryptoPrices.prompt.md` |
