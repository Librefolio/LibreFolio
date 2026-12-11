# 📉 Value at Risk

Value at Risk answers a deliberately narrow question: over a given horizon and at a chosen confidence level, what is
the loss that should not be exceeded?

The narrowness is the point, and it is also the trap. VaR marks **where the tail begins** — it is a threshold, not a
maximum, and it is silent about everything past it.

---

## 🔢 Formula {: #formula }

At confidence level $c$, Value at Risk is the quantile of the loss distribution:

$$
VaR_c = \inf\left\{\, \ell : P(L \le \ell) \ge c \,\right\}
$$

In practice that is an ordering exercise: the losses observed over the analysed window are sorted, and the figure is
read off at the position the confidence level points to — which position, and over how many values, is on
[Which Observation Is the VaR](order-statistic.md).

The result is a **frequency statement**. At 95%, it says that in 19 periods out of 20 the loss is no worse than the
figure reported — and that in the remaining one it is worse, by an amount this measure does not state.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="The How much can it hurt? block of the Dashboard's Risk tab: the cards A bad day and Thirty bad days, The worst fall and Below the peak, today, the underwater chart of the time spent below the peak, and the histogram of daily returns with a dashed line at the VaR threshold" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The histogram at the bottom is the sorted sample seen from the side: the dashed line is the Value at Risk, and the 5% of
days at its left are the tail it says nothing more about. The first two cards above it read that tail's depth instead — the
[Conditional Value at Risk](../conditional-value-at-risk.md).

---

## 📜 Measured, Not Modelled {: #measured-not-modelled }

LibreFolio's Value at Risk is **historical**: it is the empirical quantile of the losses the portfolio actually
experienced. There is no assumed distribution anywhere in it — a deliberate choice against the most common
alternative, in which returns are assumed to be normally distributed and the quantile is read from that curve.

!!! warning "The Gaussian assumption fails exactly when the number matters"

    Real market returns have **fatter tails** than a normal distribution: extreme moves occur more often, and are
    larger, than the bell curve allows for. A parametric Gaussian VaR therefore promises that the worst days are rarer
    than they are, most confidently at the high confidence levels that crises are read at.

    It is a measure of risk that is reassuring in proportion to how wrong it is. The empirical approach cannot make
    that error, because it never claims a shape: it counts what happened.

The advantage is earned, not free, and the price is on the same page as the benefit:

!!! warning "It cannot show you a loss you have never lived"

    An empirical quantile is bounded by the sample it is drawn from. A short history, or a calm one, produces a calm
    Value at Risk — not because the portfolio is safe, but because nothing worse has been observed yet. A window that
    contains no crisis contains no crisis-sized losses.

---

## 💡 Interpretation {: #interpretation }

Read the figure as *how often*, never as *how much at worst*:

- **It is a threshold, not a bound.** Losses beyond it are not excluded — they are, by construction, expected to occur at the stated rate.
- **It says nothing about the depth beyond.** Two portfolios can report the same VaR while one exceeds it modestly and the other catastrophically. That difference is what [Conditional Value at Risk](../conditional-value-at-risk.md) is for, and it is the reason this section leads with that figure rather than this one.
- **It is a rate, not a schedule.** "One period in twenty" does not mean one bad period every twenty. Bad periods arrive in clusters, and a quantile has no memory of order.

That last property separates this measure from half the section: **shuffle the order of the observed returns and the
Value at Risk does not move at all.** It reads the distribution, not the sequence.

The figures that read the sequence — [Max Drawdown](../max-drawdown.md) and [Current Drawdown](../current-drawdown.md)
— can change completely under the same shuffle. Neither view is complete alone, which is why both are published.

The least favourable single observation is reported as its own figure, [Worst Realization](../worst-realization.md):
where Value at Risk says *one period in twenty goes worse than this*, that one says *and the worst was this, on this
date*.

---

## ⚠️ Limitations {: #limitations }

!!! warning "Silent beyond the threshold"

    The measure stops at the boundary of the tail. Whether the losses past it are slightly worse or many times worse
    is information it does not carry, and no confidence level recovers it. Use
    [Conditional Value at Risk](../conditional-value-at-risk.md) for the depth.

!!! warning "The confidence level changes the question, not the precision"

    Moving from 95% to 99% does not produce a more accurate answer; it asks about a rarer event, estimated from fewer
    observations: a thinner slice of the same history.

!!! warning "A long horizon counts overlapping windows, not independent ones"

    Above one day the tail is read from **overlapping** windows: `horizon_compounded_returns` compounds every run of
    $n$ consecutive returns, starting one observation after the previous run, so two neighbouring windows share $n - 1$
    of their $n$ returns. The count $T = N - n + 1$ therefore overstates how much independent evidence the figure rests
    on.

    The 30-day Value at Risk — the Thirty bad days card, `historical_var` and `asset_set_var` at a horizon of 30 days —
    makes the gap concrete. One year of trading days gives $N \approx 252$ and $n = 21$, hence $T = 232$ windows; but
    they hold only about $252 / 21 = 12$ **non-overlapping** months.

    The 5% tail of $T = 232$ is some 12 windows that share 20 of their 21 days: mostly one or two bad stretches seen
    from adjacent starting days. The gate of 20 compounded windows is met from $N = 40$ returns, fewer than two
    independent months.

    The 1-day figure has no such overlap: each of its $T = N$ observations is a separate day.

    At the same window and confidence level, the 30-day Value at Risk is a **far noisier estimate** — a different
    window, or one extra crisis month, moves it by much more — and it should be read as an order of magnitude rather
    than to its last digit.

!!! warning "It inherits its window"

    The figure is computed from the returns of the analysed period, over the observation calendar those series share.
    The window, the observation count and the basis used are published with the result — see
    [Data Quality](../data-quality/index.md).

---

## 🔗 Related {: #related }

- 🌊 **[Conditional Value at Risk](../conditional-value-at-risk.md)** — how deep the tail goes once the threshold is passed
- 📉 **[Max Drawdown](../max-drawdown.md)** — the worst fall along the path, which a quantile cannot see
- 📊 **[Volatility](../volatility.md)** — dispersion as a whole, rather than one point of the distribution
- ⏮️ **[Historical Replay](../historical-replay/index.md)** — a specific episode instead of a summary statistic
- 🔻 **[Worst Realization](../worst-realization.md)** — the deepest single observation, as a dated fact rather than a rate
- 🎯 **[Which Observation Is the VaR](order-statistic.md)** — the position read in the tail, and the count of compounded windows behind it
- 🧪 **[Data Quality](../data-quality/index.md)** — the window and observations the quantile was read from
