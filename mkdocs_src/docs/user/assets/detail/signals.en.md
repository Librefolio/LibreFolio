# 📊 Signals

Signals are lines drawn over the price chart: **technical indicators** that LibreFolio computes from the stored prices, **another asset or a currency pair** to compare with, and **reference curves** such as a steady growth. Use them to read trend, momentum, volatility and risk at a glance.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals" alt="Asset Signals Panel" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛠️ Add a signal

1. Open the **Signals** panel above the chart.
2. Pick a signal from one of its three menus: **Technical Indicators**, **Data Comparison** or **Synthetic Benchmarks**. In the indicators menu, type to search by name, description or the data an indicator uses.
3. Set its parameters on the card that appears; the chart follows.
4. Drag a card by its handle (arrows on a phone) to change the order, or remove it with 🗑️.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-tree" alt="Grouped indicator search on the asset signals panel">
</div>

Each line of a card, and each zone of indicators such as RSI, has its own colour and line style. Your signals are remembered for this asset, in this browser.

---

## 📉 Technical indicators {: #technical-indicators }

**24 indicators**, grouped by what they measure. Each name links to its theory page; the **?** on a card opens the same page.

### 📈 Trend

- [SMA](../../../financial-theory/technical-analysis/indicators/sma.md) — simple average of the closing prices
- [EMA](../../../financial-theory/technical-analysis/indicators/ema.md) — average that weighs recent prices more
- [KAMA](../../../financial-theory/technical-analysis/indicators/kama.md) — average that adapts to market noise
- [ADX](../../../financial-theory/technical-analysis/indicators/adx.md) — trend strength, with +DI and −DI for its direction
- [Aroon](../../../financial-theory/technical-analysis/indicators/aroon.md) — how recent the latest highs and lows are

### ⚡ Momentum

- [RSI](../../../financial-theory/technical-analysis/indicators/rsi.md) — buying and selling pressure, with overbought and oversold zones
- [MACD](../../../financial-theory/technical-analysis/indicators/macd.md) — momentum between two moving averages, with a signal line and a histogram
- [PPO](../../../financial-theory/technical-analysis/indicators/ppo.md) — the same momentum, in percent
- [ROC](../../../financial-theory/technical-analysis/indicators/roc.md) — speed of the price change
- [Stochastic RSI](../../../financial-theory/technical-analysis/indicators/stochastic-rsi.md) — where RSI sits within its recent range
- [CCI](../../../financial-theory/technical-analysis/indicators/cci.md) — distance from the average price

### 🌊 Volatility

- [Bollinger Bands](../../../financial-theory/technical-analysis/indicators/bollinger-bands.md) — a band around a moving average that widens with volatility
- [ATR](../../../financial-theory/technical-analysis/indicators/atr.md) — volatility in price units
- [NATR](../../../financial-theory/technical-analysis/indicators/natr.md) — volatility in percent of the price
- [Donchian Channels](../../../financial-theory/technical-analysis/indicators/donchian-channels.md) — the highest high and the lowest low of the period

### 📊 Volume

- [OBV](../../../financial-theory/technical-analysis/indicators/obv.md) — pressure of the volume behind price moves
- [MFI](../../../financial-theory/technical-analysis/indicators/mfi.md) — volume-weighted momentum

### ⚠️ Risk

- [Underwater Drawdown](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md) — how far the price is below its running peak ([full history](#drawdown-full-history))
- [Rolling Return](../../../financial-theory/fundamentals/returns.md#rolling-return-calendar) — price-only return against the close a chosen number of calendar days earlier, the same measure as the chart's [Rolling Return](chart.md#rolling-return) mode
- [Rolling Volatility](../../../financial-theory/technical-analysis/risk-metrics/volatility.md) — annualized volatility over a sliding window
- [Rolling Sharpe Ratio](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md) — excess return per unit of volatility over a sliding window
- [Rolling Semi-deviation](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation) — the volatility of the days below a target return, on the same axis as Rolling Volatility: when falls and rises are alike it sits at about 70% of the volatility; well below that, the falls were lighter than the rises, above it heavier
- [Rolling Gains / Losses (Omega)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md#rolling-signal) — over a sliding window, the gains above a target divided by the losses below it: above the 1× line the window gained more than it lost; a window with no loss has no value. With a short window and many days without movement, rare spikes can appear: they are real; to look at the area around 1, set the axis scale by hand in the chart settings
- [Rolling Beta](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md) — how strongly the asset follows a comparison asset you pick

Rolling Sharpe Ratio, Rolling Semi-deviation and Rolling Gains / Losses use **your risk-free rate**, the one you set in the rate field of a [Risk tab](../../dashboard/risk/index.md#risk-free-rate): the chart shows it in place of a field, so a chart and a Risk tab never use two different rates. When you change the rate in the asset's own Risk tab, or on the [Correlation](../correlation/index.md) tab of the asset list, these lines are recalculated with the new rate, on the chart and on the asset cards. In Rolling Beta's comparison asset, the asset the chart shows is listed apart and cannot be chosen.

Periods count **sessions**, the days the asset was quoted: an SMA 200 covers 200 sessions, about 290 calendar days ([why](../../../financial-theory/technical-analysis/indicators/index.md)). The **Window** of Rolling Volatility, Rolling Sharpe Ratio, Rolling Semi-deviation, Rolling Gains / Losses and Rolling Beta counts **observations**: one return for each day the asset was quoted — for Rolling Beta, for each day either of the two assets was quoted, the other counting at its last price. The **Window** of Rolling Return counts **calendar days**, as in the chart's [Rolling Return](chart.md#rolling-return) mode.

!!! info "Not every indicator can run on every asset"

    ADX, Aroon, ATR, NATR, CCI, Donchian Channels and MFI need **high** and **low** prices; OBV and MFI need the **volume**. Without them, the card tells you which data is missing.

### 📉 Drawdown over the full history {: #drawdown-full-history }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-drawdown" alt="Drawdown signal card with the full-history toggle">
</div>

The **Underwater Drawdown** card has a **Full history** checkbox, on by default: the drop is measured from the highest price of the asset's whole history, even years before the dates on screen. Untick it for a quicker view, measured from the highest price within the dates on screen.

---

## 💱 Compare with an asset or a currency pair {: #data-comparison }

The **Data Comparison** menu adds:

- **Asset Comparison** — another asset on the same chart, such as a stock against its index ETF. In **%** view both lines start at 0 %. The asset is picked in the same panel as the risk comparison's: a search box, **Type** and **Currency** filters, the benchmarks listed first, one click to choose. The chart's own asset is greyed out; one that another comparison already uses carries a warning mark but can still be chosen.
- **FX Pair** — the rate of one of your currency pairs.

With **All** selected, the chart starts on the older of the two series. If the compared asset has prices from 1985 and the chart's own asset from 2010, the chart is drawn from 1985, the chart's own line empty until 2010, and the **From** date shows 1985. In **%** view each line starts at 0 % on its own first price. If the compared asset starts later than the chart's own, the chart stays as it was and the comparison line begins on its own first day. The other signals (indicators and synthetic benchmarks) follow the chart's own days, so they are empty before its first day.

**Sync** (🔄) on an Asset Comparison card downloads that asset's prices for the chart's dates, together with the exchange rates that convert it, for pairs that exist. When the pair is missing, an amber ⚠️ on the card creates it; when its rates are missing, an amber 🔄 syncs them.

In [Rolling Return](chart.md#rolling-return) mode only Asset Comparison and FX Pair comparison stay: each compared asset or FX pair becomes a rolling return, with the same window and currency. The indicators and the other signals are hidden, not deleted, and come back in **Prices** mode.

---

## 📐 Synthetic benchmarks

Reference curves drawn from their parameters alone, with no market data:

- [Linear Growth](../../../financial-theory/technical-analysis/synthetic-benchmarks/linear.md) — $y(t) = y_0\,(1 + r\,t)$
- [Compound Growth](../../../financial-theory/technical-analysis/synthetic-benchmarks/compound.md) — $y(t) = y_0\,(1 + r)^t$
- [Sine Wave](../../../financial-theory/technical-analysis/synthetic-benchmarks/sine-wave.md) — $y(t) = A \sin(2\pi t / T) + y_0$

---

## 🩺 Read a signal card

- A **spinner** turns while the signal is computed.
- **📈 N** is the number of price points loaded.
- A grey **ℹ** — computed, with a small caveat: a short gap or a nearly complete warm-up. Hover the icon for the details.
- An amber **⚠** — computed, with a caveat worth a look: larger gaps, an incomplete warm-up, or data that starts after the first date on screen. The card turns amber too.
- A red **⚠** — not computed: a missing price field, too little history for the parameters, no data at all, or a calculation error. The card turns red.

??? note "🧩 Patchy price history — when a signal is partial"

    ADX, Aroon, ATR, NATR, CCI, Donchian Channels, MFI and OBV can run on a patchy history: they use the most recent stretch without gaps that is long enough, and the tooltip names that stretch and how many points were left out. The other indicators need a history without gaps, and explain why they cannot run rather than draw a misleading line. A weekend or a market holiday is not a gap.

---

## 🔗 Related

- 📚 **[Technical Indicators](../../../financial-theory/technical-analysis/indicators/index.md)** — Every indicator's formula and how to read it
- ⚠️ **[Risk Metrics](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — The metrics behind the risk signals
- 🧠 **[Asset AI Export](../../ai-export/asset.md)** — Technical indicators computed by the same backend, exported for an AI assistant
- 🛠️ **[Signal Plugin Guide](../../../developer/architecture/patterns/signal_plugin_guide/index.md)** — For developers: how indicators are computed, checked and added
