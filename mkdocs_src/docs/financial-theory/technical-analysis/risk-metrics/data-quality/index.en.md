# 🧪 Data Quality

A risk figure is only as trustworthy as the observations behind it. So every risk result travels with a source-data
report, a status derived from it, and — when something was missing — the list of what was missing.

| Page | The question it answers |
|---|---|
| ⏳ **[Fresh and Held-Over Prices](freshness.md)** | When does a price held over from an earlier date count against a figure? |
| 🧮 **[Shared Calendar and Coverage](alignment.md)** | What does a holding that starts late cost the others, and what do the coverage ratios measure? |
| 🚫 **[Exclusions](exclusions.md)** | When does an asset leave an analysis, which results notice, and what weight does it leave behind? |
| 💡 **[Result Status](result-status.md)** | What do `ok`, `partial`, `unavailable` and `failed` say about one result? |

---

## 🚦 Source-Data Status {: #source-data-status }

Source data is classified on three levels:

| Status | What it means |
|---|---|
| `ok` | Nothing missing, and nothing held over for longer than the [staleness threshold](freshness.md#staleness-threshold). The series is what it claims to be. |
| `carried_forward` | Nothing is missing outright, but some prices or exchange rates were held over from an earlier date for longer than the staleness threshold — stale quotes, carried-forward price points, carried-forward FX points. |
| `partial` | Something is missing outright: prices, FX pairs, dates inside the analysed window on which not every holding could be valued, unresolved currency pairs, or assets that could not participate at all. |

**It is derived, not declared.** The status is recomputed from what the report holds, so a producer cannot claim `ok`
while reporting missing prices. `partial` takes precedence over `carried_forward`:

```mermaid
flowchart LR
    A{"Anything missing<br/>outright?"} -->|yes| P["partial"]
    A -->|no| B{"Anything held over<br/>past 7 days?"}
    B -->|yes| C["carried_forward"]
    B -->|no| O["ok"]
```

**It is categorical, not numeric.** The status says *what kind* of imperfection is present, never *how much* is
tolerable. No level of completeness makes the system declare a figure untrustworthy: that judgement is left to the
reader, on purpose.

---

## 📋 What the Report Records {: #what-the-report-records }

The report is an inventory, not a score:

| Signal | What it captures |
|---|---|
| Missing price assets | Holdings for which no usable price could be obtained |
| Missing / unresolved FX pairs | Currency conversions that could not be resolved |
| Stale prices | Holdings whose latest price is older than the [staleness threshold](freshness.md#staleness-threshold) |
| Carried-forward price points | How many price points were held over past the staleness threshold, and for which assets |
| Carried-forward FX points | How many conversion points were held over past the staleness threshold, and for which pairs |
| Incomplete dates | Dates on which valuation, NAV, book value or allocation could not be completed for every holding |
| Unusable assets | Assets excluded before any metric was attempted, each with a reason |
| Warnings | Free-form notes attached by the producing stage |

Each entry names the object it concerns — the asset, the currency pair, the date. So a reader can ask *which* one
degraded the figure, not merely *whether* something did.

---

## ⚠️ Limitations {: #limitations }

!!! warning "A status describes the inputs, not the model"

    `ok` says the series was complete. It does not say that the metric is appropriate, that the window is long enough,
    or that the past resembles the future: every caveat on the metric pages still applies.

!!! warning "Carried-forward data flatters a risk figure"

    A held-over price gives a period return of exactly zero in the instrument's own currency; after conversion into
    the target currency, only the exchange rate moves it. Every held-over price does this, however young, and those
    returns enter the sample like any other.

    Within the [staleness threshold](freshness.md#staleness-threshold) that is ordinary: the instrument had no new
    quote, and its next quote catches up.

    A price held over for longer stands in for days on which the instrument may well have moved, so a series rich in
    such points reports **less** movement than the instrument had. The `carried_forward` status is the warning that a
    calm-looking figure may be calm for the wrong reason.

!!! warning "A holding valued from its trades stands still"

    On a portfolio's TWRR, a holding that no market prices is valued at [the price of its last purchase or
    sale](../../performance-metrics/portfolio-engine/price-resolution.md) — or, received only by transfer, at that
    transfer's cost.

    In its own currency it stands still from one trade to the next; with neither, it is valued at its cost, which
    stands still in the target currency too.

    For a loan held at its nominal value — a typical crowdfunding investment — that is the truth. For a holding whose
    value really moves, it flattens every figure read on the TWRR, as a held-over price does.

    No status flags it: the portfolio's report does not count a valuation from trades or at cost against its status,
    and for a holding with no price source it treats that valuation as the intended, permanent state.

!!! warning "No quality threshold discards a figure"

    Apart from the [minimum observation counts](result-status.md#the-minimum-number-of-observations), nothing in the system declares a
    coverage or a carried-forward share beyond which a figure must be discarded. That absence is deliberate — the
    honest number is the one that comes with its own provenance — but the final judgement is yours.

---

## 🔗 Related {: #related }

- 📅 **[Observed Annualization](../observed-annualization.md)** — the annualization factor counted from the same observations, and why a sparse series is not necessarily a broken one
- 🔗 **[Correlation](../correlation.md)** — reports the observation count behind every single cell
- 📊 **[Volatility](../volatility.md)** — the figure most directly flattened by carried-forward prices
