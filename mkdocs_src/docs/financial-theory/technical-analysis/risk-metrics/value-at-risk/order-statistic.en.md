# 🎯 Which Observation Is the VaR {: #what-the-correction-changes }

Value at Risk here is an **order statistic**: the calculation sorts the observed losses, worst first, and reads off the
one at the position the confidence level points to. The number reported is always a loss the portfolio actually
experienced. This page says which position that is, and what the count $T$ behind it is.

---

## 🔢 The Position in the Tail {: #the-position-in-the-tail }

With $T$ losses sorted worst first and a confidence level $c$, the nominal tail holds $m = (1-c) \cdot T$
observations, and the Value at Risk is the $\lceil m \rceil$-th worst loss:

$$
VaR_c = L_{(\lceil m \rceil)}, \qquad m = (1 - c)\,T
$$

Losses are floored at zero: when the observation at that position is a gain, the Value at Risk is zero, never
negative.

!!! example "250 and 500 days at 95%"

    With $T = 250$, $m = 12.5$: the Value at Risk is the 13th worst loss. With $T = 500$, $m = 25$ exactly: it is the
    25th worst loss — the last observation inside the nominal tail.

---

## 🎚️ A Step Function of the Index {: #why-the-change-is-all-or-nothing }

Because it reads one position, the figure is a step function of an index, not a continuous function of the data.
Between one position and the next it does not move at all; when the position shifts, it selects a **different
observation** and jumps by a whole order statistic.

So two ways of counting the tail either give the identical figure, bit for bit, or differ by one whole observation.
Nothing in between is possible.

---

## 📅 When $(1-c) \cdot T$ Is a Whole Number {: #which-histories-are-affected }

When $m$ is not a whole number, $\lceil m \rceil = \lfloor m \rfloor + 1$, and the two common ways of counting the tail
pick the same observation. When $m$ is whole, they part: LibreFolio takes the $m$-th worst loss, the last one inside
the tail; a convention that counts $\lfloor m \rfloor + 1$ takes the $(m+1)$-th, a milder one.

$m$ is whole when $T$ is divisible by 10 at 90% confidence, by 20 at 95%, and by 100 at 99%:

| Observations $T$ | 90% | 95% | 99% |
|---|---|---|---|
| 250 | whole | — | — |
| 500 | whole | whole | whole |
| 750 | whole | — | — |
| 1000 | whole | whole | whole |
| 1003 | — | — | — |
| 2000 | whole | whole | whole |

**The whole cases are the tidy histories.** One year, two years, a thousand days: the round numbers are the divisible
ones, and round numbers are what an interface invites you to type. A history of 1,003 observations is whole at no
confidence level at all.

!!! tip "Comparing with another tool"

    On a round history, a figure computed elsewhere can sit exactly one observation below this one, for this reason
    alone. Match the history length and the confidence level before reading anything into the gap.

---

## ⏳ The Observation Count Is Not the History Length {: #the-observation-count-is-not-the-history-length }

$T$ is not the number of days in the window. The tail is computed from **horizon-compounded** returns — every run of
$n$ consecutive returns compounded into one — so the number of values entering the calculation is

$$
T = N - n + 1
$$

where $N$ is the number of returns in the window and $n$ is the horizon counted in observations. The
**Horizon (days)** parameter $h$ is in **calendar days**, converted at the rate the series was observed — its
[observed annualization factor](../observed-annualization.md) $f$:

$$
n = \max\left(1,\ \operatorname{round}\left(\frac{h \cdot f}{365}\right)\right)
$$

A horizon therefore spans the same stretch of calendar on every series, to the nearest observation.

!!! example "Thirty days on two kinds of series"

    Thirty days — the Thirty bad days card beside the bad day — are $n = 21$ observations of a series quoted on
    trading days ($f \approx 252$), and $n = 30$ of one quoted every calendar day ($f = 365$).

The analytic publishes both quantities with the result: $n$ as its horizon in observations, $T$ as its observation
count. That published count, not the window length, is the $T$ of the rule above.

It is also the count the minimum of 20 observations is checked against: with fewer than 20 compounded windows the
figure is not computed, and the result comes back unavailable for insufficient history. A bad month therefore needs
$N \ge 40$ returns at $f \approx 252$, where $n = 21$, and $N \ge 49$ at $f = 365$.

### 🔀 How the Horizon Moves the Whole Cases {: #how-the-horizon-moves-the-whole-cases }

Horizon is a form field on the analytic, defaulting to $h = 1$ and accepting values from 1 to 365. At the default,
$n = 1$ on every series — none is observed more than once per calendar day, so $f \le 365$ — and $T = N$: the round
histories are the whole ones.

Raise it and the table above inverts:

- at $h = 10$, a series quoted on trading days compounds $n = 7$ observations, so a round $N$ yields $T = N - 6$, a
  number ending in 4;
- a series quoted every calendar day compounds $n = 10$, and $T = N - 9$ ends in 1.

Neither is ever divisible by 10, 20 or 100. The same holds on any series observed at least 54.75 times a year: ten days
then hold between 2 and 10 observations, so a round $N$ loses between 1 and 9 of them.

At $h = 10$, 250, 500, 750, 1000, 1250 and 2000 observations are whole at none of the three confidence levels, on
either kind of series.

The exception is a series observed less often, such as a weekly fund ($f \approx 52$): ten days still round to a single
observation, and $T = N$.

So a comparison between two analyses has to match the horizon as well as the window and the level — and, since the same
horizon holds a different $n$ at a different $f$, the observed frequency of the series too.

!!! info "How to check a particular case"

    Take the observation count the Value at Risk publishes with its figures — `observations`, already net of the
    horizon and published next to `horizon_observations` — and multiply it by $1 - c$. A whole number means the figure
    is exactly the $m$-th worst loss; anything else means it is the observation just past $m$.

    The observation count in the result's metadata (`n_observations`, see [Data Quality](../data-quality/index.md)) is
    $N$, counted before compounding: it equals $T$ only when $n = 1$.
