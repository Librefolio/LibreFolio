# 💡 Result Status

Every analytic result carries a status of its own, distinct from the [source-data status](index.md#source-data-status):
it says whether this one figure was computed, and whether it carries a known imperfection.

---

## 💡 Interpretation {: #interpretation }

| Result status | Meaning |
|---|---|
| `ok` | Computed with nothing missing or stale in its source data, nothing excluded from what it reads and no degrading warning |
| `partial` | Computed, but with source data missing or stale, something excluded from what it reads, or a degrading warning |
| `unavailable` | Not computed; a stable reason code explains why (insufficient history, data unavailable, invalid parameters, a calculation too large to run, incompatible scope or mode, …) |
| `failed` | The calculation broke off on an error the analytic does not declare — a fault of the calculation, never a verdict on the data. It carries the code `execution_failed` (*The backend calculation failed.*), the server logs it, and the screen reads **Calculation failed** |

A failure is not an undefined value. A metric that genuinely has no value for well-formed data — the correlation of a
series that never moved, a Sharpe ratio over zero volatility — does not fail.

That value comes back empty, flagged `undefined` in a correlation cell or explained by a warning such as
`sharpe_undefined`, and the rest of the result stays usable.

Conversely, an error the analytic did not anticipate is never reported as an undefined metric: that would turn a fault
of the calculation into a statement about your data.

### ⚠️ When a Result Is Partial {: #when-a-result-is-partial }

A result is `partial` when **any** of these holds:

- a warning that degrades the result is present;
- an asset of the scope that the result reads was [excluded](exclusions.md#which-results-carry-an-exclusion);
- the analytic itself excluded something;
- the status of the source-data report the result is judged on is anything other than `ok`. In this case an explicit
  warning is attached as well, so the degradation is never inferred from the status alone.

That report is the one of the series the result consumed:

- **A result built from the per-asset series of the scope** — including the KPIs, the Value at Risk figures, the
  drawdown and the comparison when they are replayed from those series, on the current composition or on a slice — is
  judged on the report of their preparation. When the scope is a portfolio, that report is merged with the
  portfolio's own.
- **The KPIs, the Value at Risk figures and the drawdown on a portfolio's TWRR** are judged on the portfolio's own
  source-data report. A holding that could not be valued, a missing exchange rate or a day on which the net worth could
  not be valued in full makes them `partial`.
- **The comparison against a benchmark on the TWRR** is judged on the portfolio's report plus the preparation of its
  benchmark, aligned on the shared calendar of the scope. A price or an exchange rate there held over past the
  [staleness threshold](freshness.md#staleness-threshold) — the benchmark's or a holding's — or a date lost from it
  makes it `partial`.

The portfolio's report tracks what could not be valued, not how old a valuation is: a price held over past the
staleness threshold inside the portfolio history does not degrade the figures read on the TWRR. And the holdings
excluded from the scope never entered the benchmark's calendar, so their exclusion does not degrade the comparison.

!!! info "How to read a partial result"

    `partial` does not mean *wrong*. The figure carries a known imperfection: it may rest on prices or exchange rates
    held over past the staleness threshold, or answer a slightly different question — over a calendar with incomplete
    dates, or over fewer holdings.

    The figure and the reason travel together, and they are meant to be read together: a risk contribution computed
    with two holdings excluded describes a portfolio in which those two stood still, like cash — not the portfolio as
    it is.

### 🔢 The Minimum Number of Observations {: #the-minimum-number-of-observations }

Analytics refuse to answer rather than answer badly. Each one declares the minimum number of observations it needs;
below that floor it comes back `unavailable` with an `insufficient_history` reason, carrying both the observations
available and the number required. Risk contribution and comparison against a benchmark, for instance, both need at
least 20.

- **Value at Risk** counts its horizon-compounded windows rather than its returns, so a longer horizon needs a longer
  window — see
  [Value at Risk](../value-at-risk/order-statistic.md#the-observation-count-is-not-the-history-length).
- **[Correlation](../correlation.md#how-each-cell-is-computed)** is never refused for short history. Its floor — an
  adjustable parameter, 20 observations by default — applies to the matrix as a whole: every pair shares one calendar,
  so below the floor every cell comes back `insufficient` with no coefficient, in a result marked `partial` rather
  than `unavailable`.
