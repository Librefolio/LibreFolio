# 📉 EMA — Exponential Moving Average

The EMA tracks the **trend** by smoothing session-to-session price noise, giving more weight to recent observations than older ones.

---

## 💡 Financial Meaning

Traders overlay EMAs of different periods on a price chart: when a short-period EMA crosses *above* a long-period EMA, it signals upward momentum (a "golden cross"); the opposite crossing signals a slowdown ("death cross").

On the asset chart the EMA is drawn over the price, in the same pane:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-ema" alt="Asset chart with an EMA overlay"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔢 Mathematical Formula

The EMA is defined by the first-order recurrence:

$$
EMA_t = \alpha \cdot P_t + (1 - \alpha) \cdot EMA_{t-1}
$$

where $P_t$ is the closing price at time $t$ and $\alpha$ is the **smoothing coefficient**.

**Mapping $N$ → $\alpha$.**
Traders specify a "period" $N$ (in sessions). The coefficient is derived by matching the *average age* of data between an EMA and a Simple Moving Average (SMA) of the same window:

$$
\text{Age}_{SMA} = \frac{N-1}{2}, \qquad
\text{Age}_{EMA} = \frac{1-\alpha}{\alpha}
$$

Setting them equal:

$$
\alpha = \frac{2}{N+1}
$$

For example, $N = 14 \implies \alpha = 2/15 \approx 0.133$.

**Start and warm-up.**
The recurrence needs a starting value. LibreFolio computes the EMA with pandas-ta-classic, which delegates to TA-Lib. The series has **no value for the first $N-1$ sessions** (they are returned as missing, never filled), and the EMA starts at session $N$. Because the influence of that starting value fades only gradually, the backend asks for extra history so the EMA can stabilise: at least $N$ points are required, and $6N$ points in total are requested (a stabilisation tolerance of $10^{-6}$ on the normalised value). With very short histories the first visible values may therefore still depend on the starting value.

---

## ⚙️ Parameters

| Parameter | Key | Default | Description |
|---|---|---|---|
| Period ($N$) | `period` | 14 | Lookback window in sessions. Higher → smoother, slower. |
| Offset | `offset` | 0 | Vertical shift as % of base value. |

---

## 🎛️ Signal Processing Equivalent — First-Order IIR Low-Pass Filter

The recurrence $y[n] = \alpha\,x[n] + (1-\alpha)\,y[n-1]$ is precisely a **first-order IIR (Infinite Impulse Response) low-pass filter**. Its transfer function in the $z$-domain is:

$$
H(z) = \frac{\alpha}{1 - (1-\alpha)\,z^{-1}}
$$

The $-3\,\text{dB}$ cut-off frequency (normalised) is:

$$
\omega_c = \cos^{-1}\!\left(1 - \frac{\alpha^2}{2(1-\alpha)}\right)
$$

When $\alpha$ is small ($N$ large) the pass-band narrows dramatically, attenuating all but the DC component (the long-run trend).

!!! tip "Pole location"

    The single pole sits at $z = 1-\alpha$. For $N = 200$, $\alpha \approx 0.01$, so
    the pole is at $z = 0.99$ — extremely close to the unit circle, which explains the
    heavy smoothing and large group delay.

:material-link: [EMA on Wikipedia](https://en.wikipedia.org/wiki/Exponential_smoothing){ target="_blank" }


