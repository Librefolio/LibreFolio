# 📉 Max Drawdown

Max Drawdown (MDD) measures the **largest peak-to-trough decline** of the compounded return curve before a new peak is established. It answers the question: *"What was the worst fall an investment went through, from a high to the low after it?"*

The curve is built from **returns**, not from the money held. A deposit raises the value of a portfolio without being a recovery, and a withdrawal lowers it without being a fall; a curve of values would record both as market moves. A curve of compounded returns records neither.

---

## 🔢 Formula {: #formula }

The returns $r_1, \dots, r_T$ of the period are compounded into a growth index that starts at $1$ on the day before the first return:

$$
W_0 = 1, \qquad W_t = \prod_{s=1}^{t} (1 + r_s)
$$

The drawdown at any point $t$ is the distance of that index from the highest level it had reached so far:

$$
DD_t = \frac{W_t - \max_{\tau \leq t} W_\tau}{\max_{\tau \leq t} W_\tau}
$$

and Max Drawdown is the minimum (most negative) value of $DD_t$ over the entire observation period:

$$
MDD = \frac{Trough - Peak}{Peak} = \min_{t} DD_t
$$

!!! info "Which returns the curve compounds"

    The returns are those of the series the analysis prepared (`wealth_index` and `underwater_drawdown`, read by `summarize_drawdown` and `drawdown_episodes`):

    - on a **portfolio** or a **broker**, the [time-weighted return](../performance-metrics/portfolio-engine/twrr.md) (TWRR) of each day, which is neutral to deposits and withdrawals by construction;
    - on an **asset**, its price returns, converted into the currency of the analysis;
    - on a portfolio narrowed to some of its assets, or in the mode that measures today's composition, today's weights replayed over the past returns of the assets — a backtest of the current holdings, which the result declares in its `return_basis` (`current_composition_backtest`).

    The [Current Drawdown](current-drawdown.md), the [Ulcer Index](ulcer-index.md) and the drawdown quantiles walk the same curve.

---

## 💡 Interpretation {: #interpretation }

| Max Drawdown | Typical Context |
|---|---|
| $-5\%$ to $-10\%$ | Normal correction, well-diversified portfolio |
| $-10\%$ to $-20\%$ | Significant correction |
| $-20\%$ to $-30\%$ | Bear market territory |
| $-30\%$ to $-50\%$ | Severe bear market (2008, COVID-2020) |
| $> -50\%$ | Catastrophic (concentrated positions, crypto) |

!!! example "Numerical example"

    Growth index, rebased to 100: 100 → 120 → 90 → 110 → 130 (returns of $+20\%$, $-25\%$, $+22.2\%$, $+18.2\%$)

    - Peak: 120
    - Trough: 90
    - MDD: $(90 - 120) / 120 = -25\%$
    - Recovery: reached 120 again, then new high at 130

    Had the investor deposited money on the day of the trough, the value of the portfolio would have jumped while the index above did not move: the deposit is capital added, not ground regained.

---

## ⏱️ Recovery Time {: #recovery-time }

An equally important metric is **recovery time** — how long the portfolio stayed below a peak it had already reached. The clock starts at the **peak**, not at the trough: it begins the day the portfolio leaves its high-water mark and stops only when that mark is reached again.

$$
T_{recovery} = t_{recovery} - t_{peak}
$$

The decline is therefore part of the count, and the duration is expressed in **calendar days** between those two dates. The worst episode is always reported together with its state, and the state decides what else can be said about it:

| Recovery state | What it means | What comes with it |
|---|---|---|
| *recovered* | The previous peak was reached again | Peak, trough and recovery dates; the duration is final |
| *open* | The peak has not been reached again within the observed period | Peak and trough dates, and **no recovery date**; the duration is still running |
| *no drawdown* | The portfolio never closed below a previous peak | No dates and no recovered fraction; depth and duration are zero |

These are not presentation conventions: the combinations are enforced on the result itself, so an open episode cannot carry a recovery date, and an episode that never happened cannot carry a partial recovery.

!!! info "When the drawdown is still open"

    If the peak has not been reached again by the end of the observed period there is no recovery date, and the duration is measured up to the last observation instead:

    $$
    T_{open} = t_{last} - t_{peak}
    $$

    This figure **grows with every day that passes** while the portfolio remains below the peak: the number is not drifting, the episode simply has not ended yet.

    An open episode also carries a **recovered fraction** between $0$ and $1$: how much of the fall, measured from the trough, has already been climbed back. It is a progress reading rather than a verdict — the part of the descent that has been undone so far — and it is the figure that answers the question an investor still underwater is actually asking.

!!! warning "Why the count starts at the peak"

    Measuring only the climb back — from the trough to a new peak — always yields a **smaller** number, because it discards the decline itself. But the investor was already below the high-water mark while the portfolio was falling: that stretch is not a prelude to the loss, it is the loss happening. Starting the count at the peak reports the whole period spent underwater, which is the period the investor actually had to live through.

Historical context, by asset class:

| Asset Class | Typical Recovery Time (after major drawdown) |
|-------------|---------------------------------------------|
| US Stocks (S&P 500) | 1-5 years |
| Bonds | Months to 1-2 years |
| Crypto | Highly variable (months to years) |

These figures are general market history, not a LibreFolio measurement, and the basis on which they were counted is not stated — published recovery times are sometimes measured from the trough and sometimes from the peak. They are therefore **not directly comparable** with the duration reported above, which always counts from the peak and so covers a longer stretch than a trough-based figure for the same episode.

!!! warning "Asymmetry of losses"

    A 50% loss requires a **100% gain** to recover:

    $$
    \text{Required gain} = \frac{1}{1 + MDD} - 1 = \frac{-MDD}{1 + MDD}
    $$

    <div style="display: flex; justify-content: center;">

    | Loss | Required Gain |
    |:----:|:-------------:|
    | -10% | +11.1% |
    | -25% | +33.3% |
    | -50% | +100% |
    | -75% | +300% |

    </div>

    A total loss has no finite recovery gain: at $MDD = -100\%$ the denominator $1 + MDD$ is zero, and no gain brings back a value that has gone to nothing.

The table above is the general arithmetic of the asymmetry, tabulated against the depth of the **maximum** drawdown, and the drawdown result carries that figure for the worst fall itself. Next to its depth it publishes the **trough-to-peak gain**, $-MDD / (1 + MDD)$: the gain needed to climb from the worst trough back to the peak before it — $+33.3\%$ from 90 back to 120 in the example above. The figure is given for an open episode and a recovered one alike, because it describes how deep the fall went, not whether it has been climbed back. It is zero when there was no drawdown; a total loss leaves it without a number, and the result carries a warning that says why.

The same formula, computed by one function shared by both figures, is applied to the **current** drawdown as well: there it answers how much gain is needed to return to the peak *from where the portfolio stands today*, which is the only version of the question that can still be acted on. The two readings coincide only when the portfolio happens to be sitting at its deepest point ever — see [Current Drawdown](current-drawdown.md#what-it-takes-to-get-back).

---

## 📊 Drawdown Chart {: #drawdown-chart }

A drawdown chart plots $DD_t$ over time. It's always zero or negative, touching zero at each new peak. The deepest valley is the max drawdown. This visualization makes it easy to:

- Identify the **timing** of worst-case periods
- See how frequently drawdowns occur
- Compare recovery patterns across different strategies

On the asset chart this is the signal **Underwater Drawdown**. Seen as a filter, it divides the series by a peak-hold
detector — see [Current Drawdown](current-drawdown.md#signal-processing-equivalent).

---

## 🔗 Related {: #related }

- 📊 **[Volatility](volatility.md)** — Standard deviation doesn't capture drawdown severity
- 📐 **[Sharpe Ratio](sharpe-ratio.md)** — Risk-adjusted return (uses volatility, not drawdown)
- 🔀 **[Diversification](../../portfolio-theory/diversification.md)** — The primary tool for reducing max drawdown
