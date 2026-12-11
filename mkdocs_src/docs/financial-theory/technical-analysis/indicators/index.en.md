# 📉 Technical Indicators

LibreFolio exposes **24 backend-calculated technical indicators**, grouped by the market property they measure. The same mathematical contracts power Asset charts, compatible FX charts, annotations, and analytical consumers such as AI Export.

Indicators count **sessions**, not calendar days: a session is a day on which the series has a quote of its own — a price for an Asset, a published rate for an FX pair. A day the series fills with the last known value — a weekend, a market holiday, any day without a quote — is not a session, and neither is a stored price dated on a weekend or a market holiday that only repeats the close before it (a [stored carry](../risk-metrics/data-quality/freshness.md#stored-carries)). Periods, warm-up and minimum history all count sessions, so SMA 200 averages the last 200 sessions, about 290 calendar days. The chart keeps its calendar dates: an indicator has values on sessions only, and its line bridges the closed days in between. The Risk family counts its windows otherwise. Rolling Volatility, Rolling Sharpe Ratio, Rolling Semi-deviation, Rolling Gains / Losses and Rolling Beta count **return observations** of the asset's prepared return series: one return per session, measured from the session before it — for Rolling Beta, per date of the two assets' [joint calendar](../risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs) — so a window of $w$ reads $w$ returns from $w + 1$ prices. **Rolling Return** counts **calendar days**: it compares each date with the resolved close exactly $N$ calendar days earlier ([Rolling Return](../../fundamentals/returns.md#rolling-return-calendar)), the same calculation as the chart's [Rolling Return mode](../../../user/assets/detail/chart.md#primary-modes).

!!! info "Price fields matter"

    Not every indicator can run on every series. **10 of the 24** are close-only
    indicators and work on both Assets and FX rates (EMA, SMA, KAMA, MACD, RSI,
    ROC, PPO, Stochastic RSI, Bollinger Bands, Rolling Return). Indicators requiring high, low, or
    volume are Asset-only and report themselves as unavailable when those fields
    do not exist. The **Risk** family is also Asset-only, except
    Rolling Return, which is also produced for FX pairs.

---

## 📈 Trend

Trend indicators smooth price or measure whether a directional move is established.

| Indicator | Main Question | Data | Details |
|---|---|---|---|
| **EMA** | Where is the recent weighted trend? | Close | [📖](ema.md) |
| **SMA** | What is the equal-weight average price? | Close | [📖](sma.md) |
| **KAMA** | How should smoothing adapt to noise? | Close | [📖](kama.md) |
| **ADX** | How strong is the trend? | High, Low, Close | [📖](adx.md) |
| **Aroon** | How recently did new extremes occur? | High, Low | [📖](aroon.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-ema" alt="Asset chart with an EMA overlay"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Trend group overview](trend.md)

---

## ⚡ Momentum

Momentum indicators measure speed, directional pressure, and acceleration.

| Indicator | Main Question | Data | Details |
|---|---|---|---|
| **RSI** | Are buyers or sellers dominating? | Close | [📖](rsi.md) |
| **MACD** | Is trend momentum accelerating? | Close | [📖](macd.md) |
| **ROC** | How fast has price changed? | Close | [📖](roc.md) |
| **Stochastic RSI** | Where is RSI inside its recent range? | Close | [📖](stochastic-rsi.md) |
| **PPO** | What is moving-average momentum in percentage terms? | Close | [📖](ppo.md) |
| **CCI** | How far is price from its recent statistical mean? | High, Low, Close | [📖](cci.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-macd" alt="Asset chart with the MACD, its signal line and histogram"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Momentum group overview](momentum.md)

---

## 🌊 Volatility

Volatility indicators measure range, dispersion, and channel width rather than direction.

| Indicator | Main Question | Data | Details |
|---|---|---|---|
| **Bollinger Bands** | How wide is the statistical price envelope? | Close | [📖](bollinger-bands.md) |
| **ATR** | How large is the typical true range? | High, Low, Close | [📖](atr.md) |
| **NATR** | How large is volatility relative to price? | High, Low, Close | [📖](natr.md) |
| **Donchian Channels** | What are the period's highest high and lowest low? | High, Low | [📖](donchian-channels.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-bollinger" alt="Asset chart with Bollinger Bands"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Volatility group overview](volatility.md)

---

## 📊 Volume

Volume indicators combine price direction with trading activity.

| Indicator | Main Question | Data | Details |
|---|---|---|---|
| **OBV** | Is signed volume accumulating or distributing? | Close, Volume | [📖](obv.md) |
| **MFI** | Is money flow buying or selling pressure? | High, Low, Close, Volume | [📖](mfi.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-obv" alt="An asset chart with the OBV line in its own pane"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Volume group overview](volume.md)

---

## ⚠️ Risk

Risk indicators turn the price series itself into a rolling risk read-out. They are **Asset-only** — FX pairs do not produce them — except **Rolling Return**, which also runs on FX rate series.

| Indicator | Main Question | Data | Details |
|---|---|---|---|
| **Underwater Drawdown** | How far below the running peak is the price? | Close | [📖](../risk-metrics/current-drawdown.md) |
| **Rolling Return** | How much did the price move over the last $N$ calendar days? | Close | [📖](../../fundamentals/returns.md#rolling-return) |
| **Rolling Volatility** | How dispersed are recent returns? | Close | [📖](../risk-metrics/volatility.md) |
| **Rolling Sharpe Ratio** | Is excess return paying for its risk? | Close | [📖](../risk-metrics/sharpe-ratio.md) |
| **Rolling Semi-deviation** | How large are recent falls below a target? | Close | [📖](../risk-metrics/sortino-ratio.md#downside-deviation) |
| **Rolling Gains / Losses (Omega)** | Did recent gains outweigh recent losses? | Close | [📖](../risk-metrics/omega-ratio.md#rolling-signal) |
| **Rolling Beta** | How sensitive is the asset to a comparison asset? | Close + comparison asset | [📖](../risk-metrics/beta-active-return.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-drawdown" alt="Asset chart with the Underwater Drawdown line"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Risk metrics overview](../risk-metrics/index.md)

---

## 🔗 Related

- 🎯 **[Synthetic Benchmarks](../synthetic-benchmarks/index.md)** — Mathematical reference curves
- 📈 **[Interactive Chart](../../../user/assets/detail/chart.md)** — Where indicators are displayed
- 📊 **[Signals](../../../user/assets/detail/signals.md)** — How to configure overlays in LibreFolio
