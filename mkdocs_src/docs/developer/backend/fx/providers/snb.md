# 🇨🇭 SNB — Swiss National Bank

| Property | Value |
|----------|-------|
| **Code** | `SNB` |
| **Base Currency** | CHF |
| **API Endpoint** | `https://data.snb.ch/api/cube` |
| **API Format** | JSON — `/devkum/dimensions/en` (currency list), `/devkum/data/json/en` (rates) |
| **API Key** | Not required |
| **Currencies** | ~25, read from the dataset's dimensions at first use (e.g. USD, EUR, GBP, JPY, CNY, AUD, CAD, …). `GET /fx/providers` caches the list for 24 h (`backend/app/services/fx/catalog.py`) |
| **Dataset** | `devkum` — monthly averages (`M0`); month-end values (`M1`) are not used |
| **Update Frequency** | Monthly, published around the 2nd business day of the following month |
| **API Docs** | [SNB Data Portal — devkum](https://data.snb.ch/en/topics/ziredev/cube/devkum) |

## ⚙️ How It Works

The SNB publishes its exchange rates through the Data Portal API, with **no daily-rate API**. The `devkum` dataset holds
monthly averages; the provider (`backend/app/services/fx_providers/snb/plugin.py`) stores each one on the **1st of its
month** to fit the daily-rate storage model.

- **Currency map**: loaded once per process from the `dimensions` endpoint (class-level cache). Forward rates (`USD3M`,
  `USD6M`) are skipped. The SDR (`XDR1`, the IMF's unit of account) is read like the others: CHF per 1 XDR, monthly
  average (1.12241 for 2026-10).
- **Request**: the filtered JSON endpoint with `dimSel=D0(M0),D1(…)` (only monthly averages, only the requested
  currencies) and `fromDate`/`toDate` in `YYYY-MM`. One request for every currency.
- **Quotation**: «X CHF per 1 (or 100) units of the foreign currency». The provider divides by the unit count and
  returns `(d, CUR, 'CHF', CHF per 1 CUR)`; the FX service normalizes the direction for storage.
- **Start date**: `"min"` asks from `FX_HISTORY_MIN_FALLBACK`. A currency missing from the map gets an empty list.

## 🔢 Multi-Unit Currency Handling

Each series id carries its unit count: `EUR1` is CHF per 1 EUR, `CNY100` is CHF per 100 CNY. The provider parses it
(`CNY100` → `CNY`, 100) and divides the value by it.

!!! example "A per-100 series"

    The `CNY100` series reads 12.5 for a month: 12.5 CHF per 100 CNY. The provider stores 0.125 CHF per 1 CNY on the
    1st of that month.

## 🚨 Errors

| Answer | Result |
|--------|--------|
| HTTP 429, on the currency map or on the rates request | `FXRateLimitedError` with the response's `Retry-After`; the core pauses the provider ([Paused Providers](../configuration/paused-providers.md#paused-providers)) |
| The currency map cannot be loaded | `FXServiceError` («Cannot load SNB currency list: …») |
| Any other HTTP error, or a rates answer that is not JSON | `FXServiceError` («SNB API error: …» or «Unexpected SNB response: …») for the whole call |
| A series with an unknown key, a point with no value, zero, no number or an unreadable date | That series or point is skipped |

## ⚠️ Limitations

- One value per month, dated the 1st: no daily movement.
- In chain routes, `compute_chain_rate()` (`backend/app/services/fx/conversion.py`) needs a rate on the exact same date
  for every leg, so a chain through SNB yields rates only on the 1st of each month. The provider's `warning_i18n`
  surfaces this as ⚠️ on such routes.

## 🧪 Tests

`backend/test_scripts/test_services/test_snb_errors.py` pins the currency map and the series it skips, the base
currency, an unknown currency, the HTTP errors and the JSON parser (monthly and 10-character dates, out-of-range points,
zero, the unit count, an unknown key, a value that is no number), all with a fake `httpx` (no network, no DB, no
server). It is registered among the provider error paths:

```bash
./dev.py test services provider-errors
```

The external test reads the real API:

```bash
./dev.py test external fx-providers --providers SNB
```
