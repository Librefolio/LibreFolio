# 💹 P&L submodes and the ladder

The `pnl` mode of `GrowthChart` has three submodes (`pnlSubmode`): a line on the time axis, and Candles and Income on a
category axis, the *ladder*. The shift animation and the partial update of the line are in
[Dashboard charts](dashboard-charts.md).

---

## 🎛️ Submodes {: #pnl-submodes }

- **Persistence.** The mode and the submode persist per user (`dashboard-growth-mode`, `dashboard-growth-pnl-submode`),
  shared by Dashboard and Broker detail; the defaults are `eur` and `line`.
- **The % fallback.** After every completed load, a `pct` view, restored or picked, over a history without % data
  (`hasPctData`) shows `eur`, and the % button is disabled.
- The fallback is display-only: the stored value is kept and `pctFallback` marks it. The next loaded history with %
  data brings the view back to `pct`, and the next mount still restores `pct`.
- `selectMode()` clears `pctFallback`, so a mode picked meanwhile, `eur` included, wins.
- **The buttons** float over the plot's top-left corner and fold to their icon below a 640 px container
  (`CONTROLS_COMPACT_BELOW_PX`), keeping the label as `title` and `aria-label`.

| Submode | Series | x-axis |
|---|---|---|
| `line` | Total P&L split by sign into two series (zero crossings interpolated); a dashed reference line flat at the first visible day's P&L (`__pnlReference__`, left out of the legend); one line per broker when `brokerPnlHistory` holds two or more (Broker detail passes none) | Time axis, shift animation |
| `candles` | One candlestick series of the total P&L, without broker overlay. A gap is ECharts' empty value `'-'`: a `null` item crashes the candlestick series on a category axis | Category axis (the ladder) |
| `income` | Six bar series in three columns per bucket: the income stack (dividends and interest above zero, costs below), deposits, and acquisitions split between new capital and reinvested returns | Category axis (the ladder) |

## 🪜 The ladder axis {: #the-ladder }

Candles and Income draw on a category axis, one slot per bucket, so every candle body and bar gets the same width at
any zoom. Its labels and separators come from a ladder plan (`growthLadderAxis.ts`), not from the
[responsive time-axis policy](date-axis.md#responsive-date-axis). Each submode keeps a fixed number of series in a
fixed order, which the partial update relies on across zoom and pan.

### 📏 Rungs

The rungs are calendar periods (`growthLadderBuckets.ts`):

- `1D`; `1W` from Monday to Sunday; `1M` from the 1st; `3M`, `6M` and `1Y` as quarters, halves and years.
- `3D` and `2W` have no calendar unit: they are fixed blocks counted from 1970-01-01 and from Monday 1969-12-29, so
  their edges never move.
- The caption's unit letter comes from `datePicker.granularity.*Short`.

### 🏷️ Axis labels

`planLadderAxis` writes the labels.

- **What a label names**: the **start** of its bucket's calendar period on the entry's rung (`entry.rung`), even when
  the series covers only part of it.
- **Day rungs** (`1D`, `3D`, `1W`, `2W`): a label is the day number, with the month on the first visible label and
  wherever the month changes, and the two-digit year wherever the year changes, but never the year on the first visible
  label.
- **`1M`** prints the month; **`3M`** the quarter (`dashboard.pnlAxisQuarter`, `Q{quarter}`); **`6M`** the months it
  spans joined by an en dash; **`1Y`** the year.
- On `1M`, `3M` and `6M`, the two-digit year (`dashboard.pnlAxisWithYear`, `{label} ''{year}`) goes on the first
  visible label and wherever the year changes.
- "Changes" compares a bucket with the previous labelled one, so two neighbouring labels never read the same.
- Dates go through `Intl.DateTimeFormat` in the interface locale, and both keys are translated.

!!! example "Labels of each rung (in English)"

    - Data from Thursday 1 January 2026 gets *Dec 29* as its first `1W` label.
    - Day rungs: *Oct 6 · 13 · 20 · 27 · Nov 3 · 10 … Dec 29 · Jan 5 '26 · 12 …*
    - `1M`: *Oct '25 · Nov · Dec · Jan '26*; `3M`: *Q4 '25 · Q1 '26 · Q2 · Q3*; `6M`: *Jul–Dec '25 · Jan–Jun '26*;
      `1Y`: *2026*.
    - A quarter reads *Q4 '25* in English and *T4 25* in Italian.

### 📐 Label layout

- Horizontal labels need 8 px between them (`LADDER_LABEL_GAP_PX`, widths estimated at 0.6 × font size × characters).
  The outermost ones move inward to stay 2 px inside the canvas (`LADDER_EDGE_SAFETY_PX`).
- If even one visible label does not fit, all of them turn 45°, never just some.
- Turned labels are thinned only when they would still overlap, that is when slot × √½ is less than one label row
  (`LADDER_LABEL_ROW_EM`). Then every second, third… bucket keeps a label, counted back from the most recent one,
  which keeps its own.
- In practice only dense Candles get there; an Income slot is always wide enough.
- A turned label that the canvas edge would cut off is left out (on the left, the next candidate becomes the first
  label).
- For the band under the axis, `ladderLabelMeasure` measures the turned labels at 14 px in the chart's font
  (`echarts.format.getTextRect`) and gives every label the widest one's box (`labelBox`), so `containLabel` reserves
  room for it.

### 🧮 Offer and selection

- **Offer** (`availableCandleWidths`, against the measured plot width): a rung is removed, not disabled, when a candle
  body would be narrower than 2.5 px (`LADDER_MIN_BODY_PX`).
- In Income, a rung is removed when each of the three bars would be narrower than 4.5 px (`INCOME_MIN_BAR_PX`; the bars
  keep 30 % of the slot between buckets and 10 % of a bar between columns).
- A rung also needs three buckets, except `1D`. Income starts at `1W`, and the offer is never empty: the floor rung
  stays.
- **Selection** (`reconcileCandleWidth`): the first ladder render takes the finest rung offered, and every entry into
  Income takes `1M`, or the nearest rung offered (`incomeOpeningPending`). Otherwise Candles and Income share
  `candleWidth`.
- A rung that leaves the offer climbs to the next wider one offered, or to the widest.
- The width is not persisted, and a zoom never changes it: it only re-plans the axis labels.

## 🌗 Edges of the series {: #ladder-edges }

- A bucket the series starts inside, or a past bucket it stops inside, is `partial` and drawn at half opacity
  (`PARTIAL_BUCKET_OPACITY`) in both submodes. Otherwise the bucket that has not ended yet is `current` and drawn whole.
- The tooltip header prints the rung and the whole calendar period, by design (`1M - 1 Oct 2026 → 31 Oct 2026` in
  `en-GB`), then `chart.tooltip.partialBucket` or `chart.tooltip.currentBucket` (none on a one-day bucket).
- Then it prints `chart.tooltip.valueAt` the last day with data, except in Income, whose bars are sums.
- Every day goes through `formatDay`; a `1D` bucket prints only its date.

## 🕯️ Candles {: #pnl-candles }

- **Source.** The daily OHLC comes from the backend (see
  [Price Resolver](../../../backend/transactions/price_resolver.md#intraday-range-open-high-low)), requested through
  `onRequestPnlCandles` on entry while none is loaded.
- **The request is tracked on purpose.** What the page's loader reads before its first `await` becomes a dependency of
  the effect. So a saved Candles view asks again once the Dashboard knows its brokers (`canAsk`).
- A failed request is asked again when a retry falls due, at most three times, 2, 4 and 8 s later
  ([Lazy sections after a failure](../../state/domain-state/lazy-retry.md#lazy-report-retry)). An `untrack` around the call would
  silence both.
- **A bucket** takes the first open, the highest high, the lowest low and the last close of its days that have a candle
  (`ladderCandleMetric`). A bucket with none is a gap, whose tooltip prints `common.noData`.
- **The disclosure caption** (`dashboard.pnlCandlesHypotheticalShort`) stays on one line under the plot. When it does not fit it
  ends with an ellipsis and is scrolled by `scrollOnOverflow`, unless the user prefers reduced motion.

## 💰 Income {: #pnl-income }

- A bucket sums its days (`ladderFlowMetric`).
- **Legend.** Both acquisition series are named `dashboard.bookValue`, so the legend, deduplicated by name, lists five
  entries and one click toggles both zones. Since ECharts keeps legend state by name, it also toggles the Abs area with
  the same text.
- **Tooltip.** It lists dividend, interest and their total, then costs, deposit and the purchase value with its two `↳`
  halves, each only when non-zero.
- **Data.** The four flow series come from `POST /api/v1/portfolio/report` (`include_income_history`,
  `include_cost_history`, `include_deposit_history`, `include_acquisition_funding`).
- The first three scan the transactions of each broker in scope, asset-linked or not, keep their sign, and leave out an
  amount whose FX conversion fails, listing its pair in the series' `missing_fx_pairs`, which the answer leaves out.
- The funding split comes from the engine's per-broker cash pools, where a `BUY` spends the returns pool before
  capital.
