# 🧪 Manual Testing and Debugging

How to make each issue appear by hand, and how to read what the backend sent.

---

## 📊 Dashboard

| Issue | How to trigger |
|-------|----------------|
| `MISSING_PRICE` | Hold an asset with no `PriceHistory`, no `BUY` or `SELL`, and an acquisition whose cost is not known in the report currency: an `ADJUSTMENT` without a cost basis (only a legacy row, see `MISSING_COST_BASIS`), or one whose cost basis is in a currency with no rate on or before its date. A cost basis of 0 is a known cost: that asset is valued at cost, at zero. A `BUY` is not enough either: its own price values the holding. |
| `TRANSACTION_IMPLIED` | Buy an asset **with a provider** that has no quote yet (e.g. a BTP during its placement), then set the end date more than 14 days after that first `BUY`, still before its first quote. A quote at least as recent as the latest trade, on or before the end date, clears it. |
| `VALUED_AT_COST` | Hold an asset **with a provider**, no quote and no `BUY` or `SELL`, brought in by an `ADJUSTMENT` with a cost basis (e.g. a fund received by succession before its first price sync). The issue shows once 14 days have passed since the `ADJUSTMENT`. A quote clears it; a `BUY` or `SELL` turns it into `TRANSACTION_IMPLIED`. |
| `STALE_PRICE` | Hold an asset **with a provider** whose newest market price, with no trade after it, is more than 7 days before the end date — e.g. prices seeded with `POST /api/v1/assets/prices` ending 10 days ago. Any fresh quote clears it, including the live-price polling of the asset pages (`POST /api/v1/assets/prices/current` stores today's quote). |
| `MISSING_COST_BASIS` | The app refuses to create the condition ([rule](rules.md#missing-cost-basis-rule)): insert a `TRANSFER` or `ADJUSTMENT` adding quantity without `cost_basis_override` straight into a test database, as `backend/test_scripts/test_db/legacy_cost_rows.py` does. |
| `INVALID_SPLIT_RATIO` | Hold an asset with an `ADJUSTMENT` linked to a `SPLIT` whose stored ratio is 0 or below. The API refuses one (`EVENT_INVALID_SPLIT_RATIO`) and a provider sync drops it, so write it straight into a test database. |
| `NON_ISO_CURRENCY` | Hold an asset, or cash, in a currency stored as a number or a name, such as `978`. The API refuses one: write it straight into a test database (as `test_portfolio_api.py::TestNonIsoCurrencyDataQuality` does with the ORM), or restore a backup of an earlier version. |
| `MISSING_FX_MARKET` | Hold an asset in a foreign currency (e.g. buy a USD asset) with EUR as dashboard currency and no EUR/USD pair configured. |
| `MISSING_FX_RATES` | Configure the pair of a currency X with the dashboard currency through a route with a real (non-`MANUAL`) provider, but no rate on or before the movements in X: e.g. deposit X and buy an EUR asset with it before the pair's first stored rate. With every route step `MANUAL`, the same gap lands in `missing_fx_rates_manual` with `navigate_fx`. Offline, route the pair through the test-only `MOCKFX` provider (`backend/app/services/fx_providers/mockfx/plugin.py`: 1.2345 for every day and currency, hidden from `GET /api/v1/fx/providers`): **Sync rates** stores real rates and the row goes. |
| `STALE_FX` | Value a holding on the last day from a stored rate older than the stale threshold (no newer rate synced). |
| `NAV_INCOMPLETE` | The `MISSING_PRICE` scenario: appears when the NAV is incomplete for at least one day of the period shown. |
| `MWRR_NOT_CALCULABLE` | Withdraw more than the period invested: deposit 1000, let it grow, withdraw 1500 while some value remains. From that day the net invested capital is below zero: no MWRR, and a gap in the chart's MWRR line. A single deposit inside the range is not a trigger. |
| `TRANSFER_SHARE_MISMATCH` | Own two brokers at different shares (e.g. 100 % and 50 %, or one at 30 % and one you only view), then move cash or securities between them with a linked `CASH_TRANSFER` or `TRANSFER` pair. The mock data does this for `e2e_test_user` (Interactive Brokers at 30 %) and the admin (at 40 %). |

---

## 📈 Asset Detail

| Issue | How to trigger |
|-------|----------------|
| `ASSET_ARCHIVED` | Asset detail → Edit → check "Archived" → save → reload the page. |
| `RANGE_BEFORE_FIRST_DATA` | Set the DateRangePicker's start before the first `PriceHistory` entry (e.g. 2018 for an asset with data from 2020). |
| `FX_PAIR_MISSING` | Open an asset in a currency other than the display currency (e.g. a USD asset, EUR display) with the EUR/USD pair **not** configured. |
| `FX_PAIR_NO_DATA` | Create an FX pair on the FX page but skip the sync: the pair exists but has no rates. |
| `FX_PAIR_PARTIAL_GAP` | Configure an FX pair with data from 2022, then open an asset with a range starting in 2020. |

---

## 💱 FX Detail

| Issue | How to trigger |
|-------|----------------|
| `RANGE_BEFORE_FIRST_DATA` | Open `/fx/EUR-USD?start=2000-01-01&end=<today>`, or set the DateRangePicker to a very early start. The range must reach the pair's data: with no point on the chart, there is no first date and no issue. |

---

## 🔍 Debugging: the `data_quality` payload

Open DevTools → Network → the `POST /api/v1/portfolio/report` request. The dashboard reads `summary.data_quality`:

```json
{
  "summary": {
    "data_quality": {
      "issues": [
        {
          "code": "MISSING_PRICE",
          "severity": "error",
          "count": 2,
          "affected_asset_names": ["BTP Più SC", "Apple Inc"],
          "cta_action": "navigate_asset",
          "cta_target": "123"
        }
      ],
      "stale_fx_pairs": []
    }
  }
}
```

The banner shows `issues[]` plus the client-side `STALE_FX` row built from `stale_fx_pairs`
([CTA System](cta.md#stale-fx-row)). Asset and FX detail issues are built client-side: there is no request to inspect.
