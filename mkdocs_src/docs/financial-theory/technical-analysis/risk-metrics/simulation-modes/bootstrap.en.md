# 🔁 Reshuffled History (Block Bootstrap) {: #block-bootstrap }

The default mode estimates nothing. It takes the simple returns of the holdings over the most recent observations of
the simulation's [own window](index.md#why-beta) that fit, aligned on one shared calendar — one row per observation
date, one column per holding. It turns them into log returns $x_{s,i} = \ln(1 + r_{s,i})$, and builds every future out
of **blocks** of consecutive rows of that matrix.

---

## 🧱 How a Path Is Assembled {: #how-a-path-is-assembled }

With $n$ observations in the window and blocks of $b$ observations, a path of $H$ steps is assembled from
$\lceil H/b \rceil$ blocks:

```mermaid
flowchart LR
    W["the window:<br/>n rows × holdings"] --> D["draw a start row<br/>uniformly among n"]
    D --> B["take b rows from it,<br/>wrapping past the last"]
    B --> J{"H steps<br/>reached?"}
    J -->|no| D
    J -->|yes| C["cut at H steps"]
```

The blocks are laid end to end. Holding $i$ grows along the path by the compounded sum of its drawn log returns, and
the portfolio is today's composition held without rebalancing, its cash share $c$ earning nothing:

$$
G_i(s) = \exp\Big(\sum_{u=1}^{s} x_{u,i}\Big), \qquad R(s) = c + \sum_i w_i \, G_i(s) - 1
$$

where $w_i$ are today's weights and $R(s)$ is the portfolio's return after $s$ steps. Three properties follow:

- **Whole rows are drawn.** Each holding's return of a date travels with every other holding's return of the same
  date, so their co-movement is carried by construction: no covariance is estimated, inverted or checked, and none
  can fail.
- **Consecutive returns stay together inside a block.** Short-range dependence — a turbulent week, a run of quiet
  days — survives within each block, and is broken only at the joins.
- **Without a regime, every step happened.** The tails are the window's own, not a bell curve's: a single step cannot
  move further than the largest move the window recorded.

---

## 📏 Calendar Days and Steps {: #calendar-days-and-steps }

The horizon is stated in calendar days, but the history is a sequence of observations: a series quoted on trading days
holds about 252 of them a year, not 365. A horizon of $D$ calendar days is converted at the window's observed frequency
$f$, the number of observations it holds per year (see [Observed Annualization](../observed-annualization.md)):

$$
H = \max\Big(1,\ \operatorname{round}\Big(\frac{D \, f}{365}\Big)\Big)
$$

The $H$ steps are simulated, then read back one point per calendar day: day $d$ shows step $\lfloor d \, H / D \rfloor$.
A day that falls between two steps repeats the one before — no trading, no move.

!!! example "A one-year horizon on trading days"

    $D = 365$ and $f = 252$ give $H = 252$ steps. Day 100 of the cone shows step $\lfloor 100 \times 252 / 365 \rfloor = 69$.

---

## 🧱 The Block Length {: #block-length }

Unless a block length is requested, it follows the moving-block rule of thumb, proportional to the cube root of the
sample:

$$
b = \max\big(2,\ \min(n,\ \operatorname{round}(n^{1/3}))\big)
$$

That gives 6 observations for a year of trading days, and 9 for three years: long enough to carry volatility
clustering across a few consecutive days, short enough to leave many distinct blocks to draw from. The result reports
the length it used, converted back into calendar days, as *Block length*.

??? info "A block length sent straight to the analysis"

    The analysis also accepts a requested length, `block_length_days`, from 1 to 5 000 calendar days, converted into
    observations at the same frequency $f$. The **What if…?** step does not offer it and always uses the rule above,
    so only a request sent straight to the analysis can set it — and only such a request can meet the refusal
    described under [Refusals and Size Limits](limits.md#limits).
