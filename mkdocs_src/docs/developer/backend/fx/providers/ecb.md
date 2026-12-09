# 🇪🇺 ECB — European Central Bank

| Property | Value |
|----------|-------|
| **Code** | `ECB` |
| **Base Currency** | EUR |
| **API Endpoint** | `https://data-api.ecb.europa.eu/service/data/EXR/` |
| **API Format** | JSON (SDMX) |
| **API Key** | Not required |
| **Currencies** | Discovered at runtime by `get_supported_currencies()`: on 2026-10-08, 29 published daily and 44 plus EUR in the history. `GET /fx/providers` caches the list for 24 h (`backend/app/services/fx/catalog.py`) |
| **Update Frequency** | Daily, ~16:00 CET on ECB business days |
| **Historical Data** | Available from 1999 |
| **API Docs** | [ECB Data Portal API](https://data.ecb.europa.eu/help/api/overview) |

## ⚙️ How It Works

The ECB publishes daily reference exchange rates of the euro against about 30 currencies. The provider
(`backend/app/services/fx_providers/ecb/plugin.py`) asks the ECB Data Portal through the SDMX REST API, in JSON
(`format=jsondata`), one series per currency: `EXR/D.{CUR}.EUR.SP00.A`.

- **Dataset**: `EXR` (Exchange Rates); **frequency** `D` (daily); **series** `SP00` (spot rate).
- **Quotation**: «1 EUR = X CUR». The provider returns the rate as published, `(d, 'EUR', CUR, X)`; the FX service
  normalizes the pair (alphabetical order, inverted when needed).
- **Currency list**: `get_supported_currencies()` reads it from the same API, so it also returns the discontinued
  currencies still in the history. When the first discovery after a restart fails or is slow, `GET /fx/providers`
  shows `FALLBACK_CURRENCIES` instead: the list the discovery returned on 2026-11-05, 44 currencies plus EUR.
- **One currency at a time**: the ECB's bot protection reacts to parallel requests, so `fetch_rates()` asks the
  currencies in sequence.
- **Start date**: `"min"` asks from `FX_HISTORY_MIN_FALLBACK`; the series answer from 1999.

## 🚨 Errors

| Answer | Result |
|--------|--------|
| HTTP 429, on the rates or on the currency list | `FXRateLimitedError` with the response's `Retry-After`. `fetch_rates()` stops at the first refusal: the whole call is refused, and the core pauses the provider ([Paused Providers](../configuration/paused-providers.md#paused-providers)) |
| An empty answer (a weekend, a holiday) | No rates for that currency, no error |
| Any other HTTP error, or an answer that cannot be parsed | That currency is skipped (an empty list, logged as a warning); the others go on |
| A value that is no number | That day only is skipped |
| A currency list without EUR, or that cannot be parsed | `FXServiceError` |

## 💰 Supported Currencies

Published daily (29 on 2026-10-08, from the ECB's `eurofxref-daily.xml`): AUD, BRL, CAD, CHF, CNY, CZK, DKK, GBP, HKD,
HUF, IDR, ILS, INR, ISK, JPY, KRW, MXN, MYR, NOK, NZD, PHP, PLN, RON, SEK, SGD, THB, TRY, USD, ZAR.

History only: discontinued currencies such as BGN (last rate 2025-12-31, before Bulgaria adopted the euro), HRK and RUB.
`fetch_rates()` gets their past observations from the same `EXR` series and nothing after the last one.

## ⚠️ Limitations

- No data on weekends or ECB holidays.
- Some emerging market currencies may have gaps during local holidays.
- Historical data before 1999 is not available.
