# 🚫 Exclusions {: #exclusions }

An asset can leave the analysis at two different moments, and the distinction is recorded:

- **Before any metric is attempted**, when its source data cannot support one: no usable price, no usable currency
  conversion, an invalid currency. These are reported as unusable assets, each carrying its reason.
- **When the scope is resolved**, if the asset has no usable prepared return series at all. The scope is reduced to
  the assets that survive, each exclusion keeps its reason, and a warning for each reason names the assets dropped.

In neither case does the analysis refuse to run: it runs on what remains and says so. An excluded asset changes *what
was measured*, so it forces out of the clean state every result whose measurement it changed — and only those.

---

## 🎯 Which Results Carry an Exclusion {: #which-results-carry-an-exclusion }

An exclusion is a hole in the per-asset series of the scope: the return series of each holding, aligned on the
[shared calendar](alignment.md#alignment-what-missing-data-actually-costs). Every result built from those series
inherits it: the asset is listed as excluded, the warning naming it travels with the result, and the result is
`partial`.

That covers:

- correlation, risk contribution, risk/return and the simulation;
- the KPIs, the Value at Risk and the comparison replayed on the current composition — today's weights run over those
  series;
- the analyses of a set of assets picked directly.

### 📜 The Historical Mode of a Portfolio {: #the-historical-mode-of-a-whole-portfolio }

The exception is the historical mode of a portfolio: all of its brokers, a selection of them, or a *slice*, a selection
of its assets. There, four analytics read the portfolio's own
[time-weighted return](../../performance-metrics/portfolio-engine/twrr.md) (TWRR) on its
[observation days](alignment.md#coverage), instead of the per-asset series:

- the KPIs (volatility, Sharpe, Sortino, …);
- the historical [Value at Risk](../value-at-risk/index.md) and
  [Conditional Value at Risk](../conditional-value-at-risk.md);
- the drawdown;
- the comparison against a benchmark, which adds only the benchmark's own series.

For a slice that history holds the selected assets alone, day by day, the ones sold during the period included. When the
value of the slice is not known on some day, for example because an exchange rate is missing, the four are not computed.

That history already values every holding — one without market quotes at the price of its last purchase or sale, or at
its cost when it has neither.

So an asset missing from the per-asset series costs these four nothing in value: at most, the days on which only that
asset was quoted stop being observation days, and their returns are chain-linked into the next one.

These four inherit neither the exclusion nor the warning that names it. Nor do they carry the warning that the part of
today's composition counted at zero return includes value in transit: a statement about a composition they never use.
The same request still reports the exclusion on every result that reads the per-asset series.

What can still make these four `partial` is the data behind the portfolio history itself, and for the comparison the
preparation of its benchmark — see [Result Status](result-status.md#interpretation).

### ⚡ The Stress Tests {: #the-stress-tests }

The stress tests apply rules of their own:

- A [historical replay](../historical-replay/index.md) prepares its own series over the window of its episode. It
  leaves out the assets it cannot price at both ends of that window, for reasons of its own, named in its own warnings.
- A [hypothetical shock](../hypothetical-shock.md) reads no return series at all: it shocks every holding through its
  classification. An exclusion from the per-asset series costs it nothing, and it inherits neither the exclusion nor
  its warning.

---

## 🏷️ Exclusion Reasons {: #exclusion-reasons }

Every excluded asset carries one reason, and each reason has a sentence of its own in the warning:

| Reason | Why the asset was left out |
|---|---|
| `no_price_source` | No price source is assigned to it and no price has ever been recorded for it. A permanent state rather than a gap in the data — typically a private investment, such as a crowdfunding loan, that no market quotes. |
| `missing_price` | It has a price source, or prices on record, but no usable price for the period: the source returned nothing for it, or every recorded price falls after the period. |
| `missing_fx` | Its prices could not be converted into the target currency. |
| `invalid_currency` | Its prices carry no valid currency. |
| `zero_price` | It has a price of zero on a day the calculation reads, or starts from one: no return can be computed from it. The portfolio's own series still counts that day. In the risk/return chart through time only the windows that hold that day have no point. |
| `insufficient_history` | There is not enough history in the period to give it a usable return series. |

Prices recorded only *before* the period never cause an exclusion: the last of them is carried into the period, as
described under [Alignment](alignment.md#alignment-what-missing-data-actually-costs).

Only the result tells the first two reasons apart: in its source-data report, an asset that nothing prices is still
listed among the unusable assets as `missing_price`.

---

## ⚖️ The Excluded Weight {: #excluded-weight }

The analyses of the current composition that state weights — risk contribution and risk/return — keep an excluded
holding at its weight and count it at zero return. The figures they compute are exactly those the same money held in
cash would give.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="The Am I as diversified as I think? block of the Dashboard's Risk tab: three cards — the effective number of positions, the diversification ratio, and the share not measured, split into cash and holdings without prices — above the bars of weight against risk contribution per holding and the correlation matrix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The result names that part separately, as the third card above does:

- `excluded_weight` is the sum of the weights of the scope's holdings left without a series — the *without prices*
  part of the card;
- `cash_weight` is the zero-return residual: the share of the scope's value held outside the holdings that have a
  series — cash, any value in transit and the excluded holdings.

In every result these two analyses produce, the excluded weight is part of that residual. The two could fail to nest
only if the holdings were worth more than the net worth — a negative cash balance not offset by value in transit — and
then neither analysis produces a result: it comes back `unavailable`.

Selections without weights, such as a set of assets picked directly, carry neither.
