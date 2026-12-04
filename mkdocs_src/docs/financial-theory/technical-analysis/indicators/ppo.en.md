# 📐 PPO — Percentage Price Oscillator

PPO is MACD's cousin, with changes that matter a lot in practice: it expresses momentum as a **percentage** of price instead of raw price units, making it directly comparable across assets of any price level.

---

## 💡 Financial Meaning

A €2 MACD reading means something very different for a €10 stock than for a €500 stock. PPO removes that ambiguity: a PPO of 2% is 2% regardless of the instrument's price, so screening a whole portfolio for "which assets have the strongest momentum right now" becomes meaningful with PPO in a way it is not with raw MACD.

---

## 🔢 Mathematical Formulas

1.  **PPO Line** — the spread between a fast and a slow **simple** moving average (the plugin does not pass a moving-average mode, so the library default, SMA, applies; MACD uses EMAs), divided by the slow average and rescaled to a percentage:

    $$
    PPO_t = 100 \cdot \frac{SMA_{fast}(C_t) - SMA_{slow}(C_t)}{SMA_{slow}(C_t)}
    $$

2.  **Signal Line** — an **exponential** (EMA) smoothing of the PPO line itself:

    $$
    Signal_t = EMA_{signal}(PPO_t)
    $$

3.  **Histogram** — the momentum-of-momentum:

    $$
    Histogram_t = PPO_t - Signal_t
    $$

---

## ⚙️ Parameters

The fast period must be lower than the slow period; otherwise the plugin rejects the request.

| Parameter | Key | Default | Description |
|---|---|---|---|
| Fast Period | `fastPeriod` | 12 | Short-term moving-average window (sessions). Range 2–200; must be lower than the slow period. |
| Slow Period | `slowPeriod` | 26 | Long-term moving-average window (sessions), also the PPO's normalising denominator. Range 2–500. |
| Signal Period | `signalPeriod` | 9 | EMA smoothing applied to the PPO line (sessions). Range 2–100. |

---

## 🎛️ Signal Processing Equivalent — Gain-Normalised Band-Pass Filter

MACD's band-pass output (see [MACD](macd.md)) has an amplitude that scales with the input's absolute level. PPO divides a comparable band-pass output (fast minus slow moving average) by a low-pass estimate of the signal's own level ($SMA_{slow}$) — this is exactly **Automatic Gain Control (AGC)**, a standard technique in signal processing for keeping a filter's output amplitude comparable regardless of the input's DC level.

```mermaid
flowchart LR
    C["💹 Close"] --> EF["📉 SMA fast"]
    C --> ES["📉 SMA slow"]
    EF --> DIFF["➖ SMA fast − SMA slow"]
    ES --> DIFF
    DIFF --> AGC["🎚️ ÷ SMA slow ×100 (AGC)"]
    AGC --> PPO["📐 PPO line"]
    PPO --> SIG["🔁 EMA(signalPeriod)"]
    PPO --> HIST["📊 Histogram = PPO − Signal"]
    SIG --> HIST
```

!!! info "Same crossovers, different scale"

    Every crossover rule that applies to MACD (line crosses signal, histogram flips
    sign) applies identically to PPO — only the units change, from price to percent.
    Use PPO instead of MACD whenever comparing momentum *across* different
    instruments; use MACD when working on a single instrument in its native units.

:material-link: [Percentage Price Oscillator on StockCharts](https://school.stockcharts.com/doku.php?id=technical_indicators:price_oscillators_ppo){ target="_blank" }
