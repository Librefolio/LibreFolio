# 🔌 Providers: Search Order and Active Ones

## 🥇 The Order of the Price Providers in the Search {: #provider-order }

When you create an asset, the search asks every price provider at once and lists the results provider by
provider.

Each provider declares its tier, **premium** (a source an instance vouches for, such as licensed
data) or **community** (the default), and its priority inside the tier. The results of the premium providers
come first. None of the providers shipped with LibreFolio is premium, so without one the search keeps its order.

**Where**: in LibreFolio's `.env`. Restart LibreFolio after a change: the server receives the variables of `.env` when
it starts, and applies them from the next search.

### `LIBREFOLIO_ASSET_PROVIDERS_PREMIUM` {: #librefolio-asset-providers-premium }

The providers to count as premium, by code, separated by commas, such as `yfinance,justetf`: exactly these, whatever
they declare.

**Default**: not set: what each provider declares.

### `LIBREFOLIO_ASSET_PROVIDERS_ORDER` {: #librefolio-asset-providers-order }

The providers to list first, in this order, by code, separated by commas; the others follow in their declared order.
Premium providers still come before the others.

**Default**: not set: what each provider declares.

For both variables:

- The codes of the providers shipped with LibreFolio are `yfinance`, `justetf`, `borsa_italiana`, `coingecko`, `css_scraper`
  and `scheduled_investment`; a provider you add has its own. Case and spaces around the codes do not
  matter.
- A code that no provider has is ignored, and the server logs it once.

---

## 🔌 The Active Providers {: #enabled-providers }

By default every price provider, every exchange-rate provider and every enricher (a source of the asset profile)
shipped with LibreFolio, or added to it, is active.

An instance can keep only some of them: the others then do not exist for it. They are not listed, not searched, not
offered when you assign a provider to an asset or to an exchange-rate route, and their settings are not shown.
A provider that arrives with an update stays off until you list it.

**Where**: in LibreFolio's `.env`. Restart LibreFolio after a change: the server receives the variables of `.env` when
it starts.

### `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` {: #librefolio-asset-providers-enabled }

The price providers to keep, by code, separated by commas, such as `yfinance,justetf`.

**Default**: not set: all of them.

### `LIBREFOLIO_FX_PROVIDERS_ENABLED` {: #librefolio-fx-providers-enabled }

The exchange-rate providers to keep, by code, separated by commas, such as `ecb,fed`. Hand-entered rates (`MANUAL`)
always stay.

**Default**: not set: all of them.

### `LIBREFOLIO_ENRICHERS_ENABLED` {: #librefolio-enrichers-enabled }

The enrichers to keep, the sources of the asset profile, by code, separated by commas, such as `justetf`. An asset
bound to one left out keeps its binding and its profile; LibreFolio does not read it from that enricher.

**Default**: not set: all of them.

For the three variables:

- Case and spaces around the codes do not matter. A code that no provider has is ignored, and the server logs it once.
  A list made only of such codes leaves no provider active (but `MANUAL`): check the log after a change.
- Nothing is deleted. An asset already assigned to a provider you leave out keeps its assignment and its saved
  prices, and gets no new ones. A provider left out is never asked for exchange rates: a pair takes its rates from
  its next route, and they are saved under the name of the provider that gave them.
- Settings shared by several providers or enrichers (such as one API key) disappear with the last one that reads them.
