---
title: "CoinGecko as a price source: Demo plan, one year of history without fallback, its own id, attribution on its pages"
category: decision
status: resolved
date: 2026-11-18
tags: [backend, assets, providers, crypto, coingecko, licensing, prices, release-1.4]
related:
  - decisions/live-prices-read-in-bulk-per-provider
  - decisions/plugin-call-counters-calendar-windows
  - decisions/plugin-settings-groups-readiness-allow-lists
  - entities/asset-profile-enrichers
  - concepts/daily-point-policy
  - sources/project75-76-fx-and-price-sources-1-4
---

# Decision: how CoinGecko prices crypto assets

## Context

Until 1.3 a cryptocurrency was priced through Yahoo Finance (`BTC-USD`, `PEPE24478-USD`). The developer
wanted a second, real source (D3, 16/11/2026) that stays inside CoinGecko's **free Demo plan** (10 000 calls a month,
100 a minute) for a normal portfolio. Yahoo stays available; crypto assets that exist keep their provider, with no
migration and no automatic proposal (A4, «zero clean-ups»).

## Decisions

1. **Self-hosted only, one system key per instance (D4).** The key is a required secret of the shared group
   `coingecko`, with the plan (`demo` or `pro`, which picks the API root). Without it the provider is «to configure»
   and cannot be searched or assigned ([[decisions/plugin-settings-groups-readiness-allow-lists]]). The paid managed
   cloud switches it off with `LIBREFOLIO_ASSET_PROVIDERS_ENABLED`.
2. **The official SDK, pinned (D5).** `coingecko-sdk` at its latest version, pinned in the lock and updated on
   purpose when a needed function arrives, never at every major release. Always `max_retries=0`: a 429 leaves at once
   as `AssetRateLimitedError` with its `Retry-After`, and the core's pause decides. The SDK sits behind one door,
   `services/coingecko/sdk.py`, which the enricher uses too (82 CG-A); it translates CoinGecko's error codes (10012:
   range beyond 365 days; 10005: paid endpoint; 10010/10011: a key on the wrong plan's root → `WRONG_PLAN`) and never
   puts the key in a message.
3. **One year of history, and no fallback (D2).** On the Demo plan CoinGecko answers the last 365 days only. The
   plugin moves an earlier start to today − 364 (so the request never meets 10012) and returns that first day in
   `history_starts`; the sync outcome tells the user from which day, and older prices are loaded by hand with «Import
   CSV» in the asset's price editor. A «fill-in provider» in the core (a second provider for old history only) was
   judged a project of its own and left out. The saved days stay, so the history grows every day.
4. **The CoinGecko id is CoinGecko's code, not a ticker (D6, N-ID).** `bitcoin` or `pepe` is the assignment's
   identifier, with a new provider input type `COINGECKO_ID` («CoinGecko ID», stored as `OTHER`), and it also goes in
   the asset's other identifiers as `coingecko:bitcoin`, where the enricher and the search find it. The asset's ticker
   stays the symbol (`BTC`). Why not `TICKER`: picking a search result would have written `bitcoin` into the asset's
   ticker. No new column: the ISO standard for tokens (ISO 24165, the DTI) exists, but no source LibreFolio uses gives
   it. The type was first named `PROVIDER_ID` and renamed (`bb1ec4660`).
5. **Currencies (A3).** `vs_currency`, required, must be the asset's currency, or the core drops the points. Only the
   45 national currencies of CoinGecko's 63 that are active ISO codes (`VS_CURRENCIES`, checked by a test against a
   recorded list): no crypto, gold, XDR or «sats» as an asset currency. Default EUR.
6. **The daily close.** CoinGecko's point at 00:00 UTC of day D is the close of D − 1; a point at another time (the
   «now» point) is dropped. Prices are read as decimals from the response text, never through a float
   (`precision=full`). No volume (`supports_meaningful_volume = False`).
7. **Very small prices are accepted as they are.** `price_history.close` keeps 12 decimals and the refresh truncates
   to them. A price of 1e-6 keeps 7 significant digits (one billion units of such a coin is off by less than 0.001 of
   a currency unit); below 1e-12 nothing is left and the point is dropped as «not above 0». Changing the schema would
   touch the price table, the manual price limits and the migration. A «price per 1 000 000 units» option (P2c) was
   approved as an idea and deferred until a coin below about 1e-9 needs it.
   *Superseded in 1.5 by [[decisions/numbers-limited-by-significant-digits]]*: a close keeps 15 significant digits wherever the point is,
   so the loss described here is gone and the option has lost its reason.
8. **Attribution only where CoinGecko is the subject (TL42).** CoinGecko's terms ask for «Powered by CoinGecko», linked
   to its site. It first appeared under every CoinGecko price (list, Dashboard, search, comparison). The developer
   (23/11/2026): keep it on CoinGecko's card in Settings › Plugins and on its page of the user guide, «not dirtying
   the rest of the project». The provider's `attribution` field stays for that card. A CoinGecko asset still shows
   CoinGecko's icon and links to the coin on coingecko.com.
9. **Calls are spent carefully.** Current prices go in bulk (`/simple/price`, 100 ids per request) and stay fresh for
   the «Price refresh» setting, 10–240 minutes, default 30
   ([[decisions/live-prices-read-in-bulk-per-provider]]). Calls are counted and limited on the group, shared with the
   enricher ([[decisions/plugin-call-counters-calendar-windows]]). The plan's estimate: 20 coins at 30 minutes use
   about 1 440 calls a month for current prices, about 2 700 in all.

Beside it, Yahoo's search now also offers a crypto's euro ticker (`BTC-EUR` beside `BTC-USD`, project 76 Y1), so a
coin can be priced in euros directly without CoinGecko.

## Consequences

- The search finds coins by name or symbol, sorted by market capitalisation, with their logo (the search results of
  every price provider can now carry an icon, S3).
- Two plugins read one account: the shared settings group was built for this case.
- The SDK was first tried with the developer's Demo key (P0, 17/11/2026); the recorded answers are in the journal,
  and the offline tests use answers of that shape.
- Not done: reading CoinGecko's own usage (`/key`, paid plans only, U6 «not for now»).

## Source files

| Role | Path |
|------|------|
| Price provider | `backend/app/services/asset_source_providers/coingecko/plugin.py` |
| SDK door, error codes | `backend/app/services/coingecko/sdk.py` |
| Currencies | `backend/app/services/coingecko/currencies.py` |
| Shared group | `backend/app/services/plugin_settings/groups/coingecko.py` |
| Enricher of the same account | `backend/app/services/enricher_providers/coingecko/plugin.py` |
| `COINGECKO_ID` input type | `backend/app/db/models/` |
| Tests | `backend/test_scripts/test_services/test_coingecko_prices.py`, `backend/test_scripts/test_services/test_coingecko_provider.py`, `backend/test_scripts/test_services/test_coingecko_search.py` |
| Developer page | `mkdocs_src/docs/developer/backend/assets/provider_coingecko.md` |
