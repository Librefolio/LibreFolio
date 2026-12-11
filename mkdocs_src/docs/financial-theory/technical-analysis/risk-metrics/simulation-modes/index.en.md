# 🎲 Simulation Modes

The simulation projects a portfolio forward by generating many possible futures and reading where they arrive. It is
the one place in this section where **nothing in the output happened**: every path is manufactured, and the way it is
manufactured decides what the results can contain.

There are five ways of manufacturing them. The result names the one it used, with its settings, in a short block —
*What this simulation assumed* — but not what those settings imply. These pages state it.

---

## 🧭 The Five Modes {: #the-five-modes }

On the **Risk** tab of the Dashboard and of a broker's page, the simulation is the third tool of **What if…?**, after
the historical replay and the hypothetical shock. The **Risk & Scenarios** tab of an asset's detail page shows the same
panel for that one asset, with the same five modes.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="The Dashboard's What if…? Simulation box: the model warning, the five modes with Reshuffled history recommended, horizon, paths and seed, and after Simulate the terminal figures, the cone and What this simulation assumed" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Mode | How the paths are made | Assumption added to the history |
|---|---|---|
| <span class="lf-recommended"></span>**Reshuffled history** — *Recommended*, the default | [Joint block bootstrap](bootstrap.md#block-bootstrap) | None: your own returns, reordered in blocks |
| **Calm market** | Joint block bootstrap with a [regime](regimes.md#prescribed-regimes) | Swings reduced by 30% for the whole horizon |
| **Prolonged crisis** | Joint block bootstrap with a regime | Swings ×2.5 and a level falling 20% a year, for 14 months |
| **Shock and recovery** | Joint block bootstrap with a regime | A 35% drop over the first two months, then the history as it was |
| **Normal curve (GBM)** — *Advanced* | [Geometric Brownian motion](normal-curve.md#the-process) | Gaussian returns with a constant drift, volatility and correlation |

The first four draw real returns from the simulation's [own window](#why-beta) and differ only in the regime they
declare on top of them. The last one draws from a model fitted to that window. A regime cannot be combined with the
normal curve, and the list offers no such pair.

### ⚙️ The Settings {: #the-settings }

- **Horizon (days)** — 365 by default, at most 3 650. Write a number of days, or years, months and days: a year counts
  365 days and a month 30, so `2y3m5d` is 825 days. The field shows the days it comes to.
- **Simulation paths** — 8 192 by default, from 256 to 100 000. They run as asked unless the request exceeds the
  [size budgets](limits.md#limits), where the count falls to the largest power of two that fits.
- **Sampling strategy** — for the normal curve only (see [Two Ways of Drawing](normal-curve.md#sampling-strategies)).
- **Random seed** — fixes the draws, so the same inputs always give the same result. Quasi-Monte Carlo needs none.

**Simulate** runs it. The answer gives:

- the **Terminal mean return**;
- the **Probability of loss** — the share of paths that end below where they started;
- the range from the 5th to the 95th percentile on the last day, above a cone that draws the 5th, 50th and 95th
  percentiles day by day.

---

## 🧪 How Much History the Simulation Reads {: #why-beta }

The simulation does not read the period chosen on the page. Like the
[historical replay](../historical-replay/index.md), it prepares a window of its own: by default all the history the
holdings share, from the day after the latest first price among them — the first day on which every holding has a
price behind it — to today.

The step has its own choice, **Days drawn from**:

- *All the common history* — the default;
- *A period I choose* — a date picker that narrows the window inside the common history. A start earlier than the
  common history moves to it, with a warning; a period wholly outside the common history is refused.

Which holdings take part is still decided on all the available history, and the cone still starts where the available
history ends. The start moves no earlier than the price budget of one preparation allows: 1 000 000 days of prices
across all the holdings, about 27 years of calendar days at 100 holdings, more with fewer.

How much of that window each mode uses depends on what it carries to the calculation:

- **The reshuffled-history modes** — the bootstrap and its regimes — carry the history itself, and keep its **most
  recent** observations that fit: at most 5 000, and at most 250 000 divided by the number of holdings. The first bound
  governs up to 50 holdings; the second beyond them, down to 2 500 observations, about ten years of trading days, at
  100. A longer history is never refused: its oldest observations are left out.
- **The normal curve** carries only its estimates — drift, volatility, correlation — and fits them on the whole window.

### 💬 What the Result Says About Its History {: #what-the-result-says-about-its-history }

| When | The result says |
|---|---|
| Always | *Estimated on … of history, from … to … (… observations), whatever the period chosen above.* |
| Older observations were left out | *A longer common history exists: these are its most recent … observations, as many as the calculation can carry.* |
| A period was chosen | *(chosen period)* |
| Always, at the top of the step | *This is the only rung that is a model rather than a measurement. Read it as a range of possibilities, not a forecast.* |

### ⚖️ Horizon Against History {: #horizon-against-history }

What remains at work is the ratio between the horizon $H$, counted in steps, and the $n$ observations the simulation
reads. A resampled path of $H$ steps reuses each observation $H/n$ times on average.

!!! example "A one-year horizon from a quarter of history"

    With 63 observations — about a quarter of trading days — and a horizon of 252 steps, each observation is reused
    about four times. Whatever the quarter did — a rally, a calm spell, a slide — becomes the year.

The normal curve does not escape it: its drift and its volatility are the window's, carried forward unchanged however
long the horizon. The [uncertainty of the drift](drift.md#the-drift-is-an-estimate), shown beside every result, is that
ratio at work.

The shared history is short when one holding is (see
[Data Quality](../data-quality/alignment.md#alignment-what-missing-data-actually-costs)). So:

- a holding whose own history is shorter than the horizon stays out of the simulation — counted from its first price,
  or from its first exchange rate into the page's currency when that comes later. Its weight counts as cash earning
  nothing, the result names it with its history and the horizon, and a shorter horizon brings it back;
- when no holding reaches the horizon, all of them take part, and the shared history grows only with time;
- when that history, in calendar days up to today, is shorter than the horizon, an amber line says so — *The
  simulation projects … days from … days of history: the band is only as wide as that history.* — without refusing
  the simulation and without marking the result partial.

---

## 💡 Interpretation {: #interpretation }

Read the output as what the mode implies, never as what is expected to happen:

- **Nothing in it is evidence.** A resampled path rearranges what the window contained; a model path is a consequence
  of the drift, the volatility and the correlations fed in. A regime adds only the hypothesis it declares.
- **More paths reduce sampling error, not model error.** Raising the path count makes the result converge — to the
  answer *this mode* gives. No number of paths adds a crash the window did not contain, thickens a Gaussian tail or
  makes a fixed correlation move.
- **The centre of the distribution is an extrapolation.** It is the window's average growth carried forward — shifted,
  under a crisis or a shock, by the amount the regime declares. A window that rose produces futures that rise, and how
  precisely that average is known is the [drift's uncertainty](drift.md#the-drift-is-an-estimate).
- **The spread is as wide as the window was, and no wider** — save for the factor a regime declares. A calm window
  supplies calm swings and a comfortable co-movement, and the simulation produces a calm future in good faith.

The figures that read what actually happened — [Value at Risk](../value-at-risk/index.md),
[Worst Realization](../worst-realization.md), [Max Drawdown](../max-drawdown.md) — are bounded by a history that
occurred. A simulation is bounded only by its own assumptions:

- the normal curve can show a loss worse than anything on record, whose shape is the model's rather than the market's;
- a long resampled path can string bad blocks together into a fall the market never delivered in one stretch.

---

## ⚠️ Limitations {: #limitations }

!!! warning "The window is the only source"

    Every mode reads one window — the simulation's [own](#why-beta), not the page's period. The bootstrap reuses its
    most recent rows that fit, the normal curve fits its averages, and both weigh every observation equally.

    A window without a crash holds none to draw, and a window that rose is projected forward rising, however long the
    horizon. Its dates and observation count are stated beside the cone — see [Data Quality](../data-quality/index.md).

!!! warning "The normal curve understates the tails"

    Real market returns produce extreme moves more often, and larger, than a normal distribution allows for. The
    *Normal curve (GBM)* mode therefore reports rare outcomes as rarer and milder than they have been, most confidently
    at the far end of the distribution — the part a risk simulation exists to describe.

    [Value at Risk](../value-at-risk/index.md) covers the same failure in its parametric form. The bootstrap keeps the
    window's own tails: no thinner, and no thicker.

!!! warning "Volatility clusters only as far as a block"

    In the normal curve, volatility is one number for the whole horizon, so a bad day does not make the next one more
    likely to be bad. The bootstrap keeps the window's clustering inside each block, a few days long, and loses it at
    the joins, unless a *Prolonged crisis* declares a longer spell.

    Real turbulent periods arrive in runs, and crises persist. A simulated worst stretch is not the same object as a
    historical crisis and should not be compared with one.

!!! warning "Correlations never break"

    The normal curve applies one correlation matrix to every future; the bootstrap carries the window's own
    co-movement, and the regimes leave it unchanged by design. Neither can produce, unless the window contains it, the
    event that most damages a diversified portfolio: correlations rising towards one exactly when markets fall.
    [Correlation](../correlation.md) covers the measured version.

!!! warning "Cash stands still, and nothing else happens"

    The cash portion neither grows nor varies over the horizon, and the composition is held without rebalancing.
    Costs, cash flows and inflation are left out too: the result lists them under *Left out of the cone*. The longer
    the horizon, the more these simplifications matter.

---

## 🔗 Related {: #related }

- 📊 **[Volatility](../volatility.md)** — the dispersion measure the normal curve takes as one of its two parameters
- 🔗 **[Correlation](../correlation.md)** — the co-movement structure the simulation holds fixed across every path
- 📅 **[Observed Annualization](../observed-annualization.md)** — the measured frequency that turns calendar days into steps, and the window's statistics into annual ones
- 📉 **[Value at Risk](../value-at-risk/index.md)** — the same tail question answered from observed returns instead of generated ones
- ⏮️ **[Historical Replay](../historical-replay/index.md)** — a real episode applied to the current portfolio, where nothing is generated
- 🧪 **[Data Quality](../data-quality/index.md)** — the window and observation count the parameters were estimated from
