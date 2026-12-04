# 🎲 Simulation Modes

The simulation projects a portfolio forward by generating a large number of possible futures and reading the distribution of where they arrive. It is the one place in this section where **nothing in the output happened**: every path is manufactured, and the way it is manufactured decides what the results can contain and what they cannot.

There are five ways of manufacturing them. The result names the one it used, with its settings, in a short block — *What this simulation assumed* — but not what those settings imply. This page states it.

---

## 🧭 The Five Modes {: #the-five-modes }

On the **Risk** tab of the Dashboard and of a broker's page, the simulation is the third tool of **What if…?**, after the historical replay and the hypothetical shock. It offers five modes, each with its assumption written under its name:

| Mode | How the paths are made | Assumption added to the history |
|---|---|---|
| **Reshuffled history** — *Recommended*, the default | [Joint block bootstrap](#block-bootstrap) | None: your own returns, reordered in blocks |
| **Calm market** | Joint block bootstrap with a [regime](#prescribed-regimes) | Swings reduced by 30% for the whole horizon |
| **Prolonged crisis** | Joint block bootstrap with a regime | Swings ×2.5 and a level falling 20% a year, for 14 months |
| **Shock and recovery** | Joint block bootstrap with a regime | A 35% drop over the first two months, then the history as it was |
| **Normal curve (GBM)** — *Advanced* | [Geometric Brownian motion](#the-process) | Gaussian returns with a constant drift, volatility and correlation |

The first four draw real returns from the simulation's [own window](#why-beta) and differ only in the regime they declare on top of them; the last one draws from a model fitted to that window. A regime cannot be combined with the normal curve, and the list offers no such pair.

Beside the mode, the step asks for a **Horizon (days)** — 365 by default, at most 3 650; write a number of days, or years, months and days (`2y3m5d`: 2 years, 3 months and 5 days), where a year counts 365 days and a month 30, so `2y3m5d` is 825 days; the field shows the days it comes to — and a number of **Simulation paths** — 8 192 by default, from 256 to 100 000, run as asked unless the request exceeds the [size budgets](#limits), where the count falls to the largest power of two that fits — and, for the normal curve only, a **Sampling strategy**. A **Random seed** fixes the draws — quasi-Monte Carlo needs none — so that the same inputs always give the same result. **Simulate** runs it. The answer gives the **Terminal mean return**, the **Probability of loss** — the share of paths that end below where they started — and the range from the 5th to the 95th percentile on the last day, above a cone that draws the 5th, 50th and 95th percentiles day by day.

The **Risk & Scenarios** tab of an asset's detail page shows the same panel as the Dashboard, for that one asset: its **What if…?** step offers the same five modes, with *Reshuffled history* as the default. The **Sampling strategy** appears there, as on the Dashboard, only for the normal curve.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="The Dashboard's What if…? Simulation box: the model warning, the five modes with Reshuffled history recommended, horizon, paths and seed, and after Simulate the terminal figures, the cone and What this simulation assumed" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧪 How Much History the Simulation Reads {: #why-beta }

The simulation does not read the period chosen on the page. Like the [historical replay](historical-replay.md), it prepares a window of its own: by default all the history the holdings share, from the day after the latest first price among them — the first day on which every holding has a price behind it — to today. Changing the page's period leaves that window unchanged. The step has its own choice, **Days drawn from**: *All the common history* (the default) or *A period I choose*, with a date picker. A chosen period narrows the window to that period inside the common history; a start earlier than the common history moves to it, with a warning, and a period that ends before the common history starts or starts after it ends is refused. Which holdings take part is still decided on all the available history, and the cone still starts where the available history ends, not where the chosen period does. Its start also moves no earlier than the price budget of one preparation allows, 1 000 000 days of prices across all the holdings: about 27 years of calendar days at 100 holdings, more with fewer.

How much of that window each mode uses depends on what it carries to the calculation:

- **The reshuffled-history modes** — the bootstrap and its regimes — carry the history itself, and keep its **most recent** observations that fit: at most 5 000, and at most 250 000 divided by the number of holdings. The first bound governs up to 50 holdings; the second beyond them, down to 2 500 observations, about ten years of trading days, at 100. A longer history is never refused: its oldest observations are left out.
- **The normal curve** carries only its estimates — drift, volatility, correlation — and fits them on the whole window.

On the **What if…?** step, the result states the history it rests on: *Estimated on … of history, from … to … (… observations), whatever the period chosen above.* When older observations were left out, it adds: *A longer common history exists: these are its most recent … observations, as many as the calculation can carry.* When a period was chosen, the result adds *(chosen period)*. The cone starts where that history ends. At the top of the simulation step, a warning stays for good, because a model stays a model: *This is the only rung that is a model rather than a measurement. Read it as a range of possibilities, not a forecast.*

What remains at work is the ratio between the horizon $H$, counted in steps, and the $n$ observations the simulation reads. A resampled path of $H$ steps reuses each observation $H/n$ times on average: from a quarter of history, a one-year horizon is that quarter, reshuffled and repeated about four times over, and whatever the quarter did — a rally, a calm spell, a slide — becomes the year. The normal curve does not escape it, because its drift and its volatility are the window's, carried forward unchanged however long the horizon. The shared history is short when one holding is: a holding listed recently would shorten it for all of them (see [Data Quality](data-quality.md#alignment-what-missing-data-actually-costs)). So a holding whose own history — from its first price, or from its first exchange rate into the page's currency when that comes later — is shorter than the horizon stays out of the simulation: its weight counts as cash earning nothing, and the result names it, with its history and the horizon; a shorter horizon brings it back. When no holding reaches the horizon, all of them take part, and the shared history grows only with time. When that history, counted in calendar days up to today, is shorter than the horizon, an amber line says so — *The simulation projects … days from … days of history: the band is only as wide as that history.* — without refusing the simulation and without marking the result partial. The [uncertainty of the drift](#the-drift-is-an-estimate), shown beside every result, is that ratio at work.

---

## 🔁 Reshuffled History: the Joint Block Bootstrap {: #block-bootstrap }

The default mode estimates nothing. It takes the simple returns of the holdings over the most recent observations of the simulation's [own window](#why-beta) that fit, aligned on one shared calendar — one row per observation date, one column per holding — turns them into log returns $x_{s,i} = \ln(1 + r_{s,i})$, and builds every future out of **blocks** of consecutive rows of that matrix.

With $n$ observations in the window and blocks of $b$ observations, a path of $H$ steps is assembled from $\lceil H/b \rceil$ blocks. Each block starts at a row drawn uniformly at random among the $n$ and takes the $b$ rows from there, wrapping round from the last row to the first; the blocks are laid end to end and cut at $H$ steps. Holding $i$ grows along the path by the compounded sum of its drawn log returns, and the portfolio is today's composition held without rebalancing, its cash share $c$ earning nothing:

$$
G_i(s) = \exp\Big(\sum_{u=1}^{s} x_{u,i}\Big), \qquad R(s) = c + \sum_i w_i \, G_i(s) - 1
$$

where $w_i$ are today's weights and $R(s)$ is the portfolio's return after $s$ steps. Three properties follow from the construction:

- **Whole rows are drawn.** Each holding's return of a date travels with every other holding's return of the same date, so their co-movement is carried by construction: no covariance is estimated, inverted or checked, and none can fail.
- **Consecutive returns stay together inside a block.** Short-range dependence — a turbulent week, a run of quiet days — survives within each block, and is broken only at the joins.
- **Without a regime, every step happened.** The tails are the window's own, not a bell curve's: a single step cannot move further than the largest move the window recorded, and a path holds nothing the window did not contain.

### 📏 Calendar Days and Steps {: #calendar-days-and-steps }

The horizon is stated in calendar days, but the history is a sequence of observations: a series quoted on trading days holds about 252 of them a year, not 365. A horizon of $D$ calendar days is therefore converted at the window's observed frequency $f$, the number of observations it holds per year (see [Observed Annualization](observed-annualization.md)):

$$
H = \max\Big(1,\ \operatorname{round}\Big(\frac{D \, f}{365}\Big)\Big)
$$

The $H$ steps are simulated and then read back one point per calendar day: day $d$ shows step $\lfloor d \, H / D \rfloor$, so a day that falls between two steps repeats the one before — no trading, no move.

### 🧱 The Block Length {: #block-length }

Unless a block length is requested, it follows the moving-block rule of thumb, proportional to the cube root of the sample:

$$
b = \min\big(n,\ \max(2,\ \operatorname{round}(n^{1/3}))\big)
$$

That gives 6 observations for a year of trading days, and 9 for three years: long enough to carry volatility clustering across a few consecutive days, short enough to leave many distinct blocks to draw from. The result reports the length it used, converted back into calendar days, as *Block length*.

The analysis also accepts a requested length, `block_length_days`, from 1 to 5 000 calendar days, converted into observations at the same frequency $f$. The **What if…?** step does not offer it and always uses the rule above, so only a request sent straight to the analysis can set it — and only such a request can meet the refusal described under [Limits](#limits).

---

## 🌦️ Prescribed Regimes {: #prescribed-regimes }

*Calm market*, *Prolonged crisis* and *Shock and recovery* resample exactly as above, then transform each drawn log return during the regime's span:

$$
\tilde{x}_{s,i} = \bar{x}_i + k_s \, (x_{s,i} - \bar{x}_i) + \delta_s
$$

where $\bar{x}_i$ is holding $i$'s mean log return over the window, $k_s$ scales the swings around it and $\delta_s$ shifts their level. Outside the span, $k_s = 1$ and $\delta_s = 0$: the history is drawn as it was.

| Mode | Span | $k_s$ | $\delta_s$, per step |
|---|---|---|---|
| Calm market | the whole horizon | $0.7$ | $0$ |
| Prolonged crisis | the first 426 calendar days (14 months) | $2.5$ | $\ln(0.8)/f$ |
| Shock and recovery | the first 61 calendar days (2 months) | $1$ | $\ln(0.65)/m$ |

with $f$ the window's observed frequency and $m$ the number of steps the shock covers. Over a year of steps, the crisis shift compounds to a factor of $0.8$ — a level 20% lower each year than the history alone would give — on top of swings two and a half times as wide. The shock compounds to $0.65$, a 35% drop on top of the history, over its span, and always in full: on a horizon shorter than two months, the whole drop falls within the horizon. The spans are converted into steps the way the horizon is.

A regime is **declared, never estimated**: these numbers are the hypothesis, written down, not something measured from your data. Each step applies the same $k_s$ and the same $\delta_s$ to every holding, which leaves the correlations between them those of the history.

When the horizon is shorter than a regime's span, the regime covers the horizon only, and the result says so — for a crisis over a one-year horizon: *Declared over 426 days, applied over 365: the cone answers the shorter question.*

---

## 📈 The Normal Curve: Geometric Brownian Motion {: #the-process }

In the *Normal curve (GBM)* mode, every path comes from a **geometric Brownian motion**. For a single asset, the value $S_t$ evolves as

$$
dS_t = \mu S_t \, dt + \sigma S_t \, dW_t
$$

where $\mu$ is the drift, $\sigma$ the volatility and $W_t$ a Brownian motion, which is where the randomness enters. Each simulated asset starts at 1.0, so its path is a growth factor rather than a price, and it is advanced one day at a time until the horizon is reached.

Assets are not simulated separately and added up afterwards. They are assembled into a single process whose shocks are tied together by **one correlation matrix**, so that a move in one asset arrives accompanied by the moves its measured co-movement implies.

Integrating the equation gives the path in closed form:

$$
S_t = S_0 \exp\left(\left(\mu - \frac{\sigma^{2}}{2}\right) t + \sigma W_t\right)
$$

Two properties of this model do most of the work, and both are restrictions:

- **$\mu$ and $\sigma$ are constants.** Each takes one value and keeps it for the whole horizon, and so does every entry of the correlation matrix. Nothing in the simulation changes its own volatility, or its own correlations, as it runs.
- **The randomness enters through $W_t$ alone**, so over any interval the log return is normally distributed. The shape of the simulated returns is settled before the first path is drawn, and that shape is the bell curve.

The second property is the one to carry into everything below: the normal distribution is **thinner in the tails** than the returns markets actually produce, and the tails are what a risk simulation is read for.

---

## 🎲 Two Ways of Drawing the Same Model {: #sampling-strategies }

The **Sampling strategy** offered with the normal curve — and only with it — is between **Monte Carlo** and **quasi-Monte Carlo**. It is a choice about how the random numbers are produced, and about nothing else. The bootstrap has no such choice: it always draws the starts of its blocks from a seeded pseudo-random generator.

!!! warning "Two entries are not two models"

    A menu with two items invites the reading that there are two models available, and that one of them might suit a portfolio better than the other. There are not two. Both entries drive the same geometric Brownian motion, with the same drift, the same volatility and the same correlation matrix, and both draw **Gaussian** numbers to do it.

    Quasi-Monte Carlo buys **convergence**, not realism. Its low-discrepancy sequence covers the sample space more evenly than pseudo-random draws, so the estimate settles down with fewer paths. It does not simulate a different market, and it repairs none of the assumptions on this page.

What does differ is what each needs in order to be reproducible, and what each demands of the path count:

| | Monte Carlo | Quasi-Monte Carlo |
|---|---|---|
| Numbers drawn from | a pseudo-random generator | a Sobol low-discrepancy sequence |
| Reproduced by | a random seed | a start index in the sequence |
| Path count | no further requirement | must be a **power of two** |
| Additional limit | — | holdings × horizon days at most 21 201 — see [Limits](#limits) |

Both are fully reproducible: the same seed, or the same start index, regenerates the same paths. Neither accepts the other's parameter — a seed and a Sobol start index are mutually exclusive. The interface offers no start index: the simulation step always enters the sequence at 0, on the Dashboard and on the asset page alike. Only the API accepts another one.

---

## 📐 Where the Parameters Come From {: #parameters }

In the normal curve, the model is supplied by measurement rather than by choice. The returns of the simulation's [whole window](#why-beta) are converted to log returns, and from those:

- the **covariance** is the sample covariance, symmetrised and scaled to annual terms. Every observation in the window carries the same weight — a return from the first day counts exactly as much as one from the last;
- the **volatilities** are the square roots of its diagonal, and the **correlation matrix** is what remains once that scale is divided out;
- the scaling to annual terms uses the measured observed-span factor described in [Observed Annualization](observed-annualization.md), not a fixed convention.

The drift is the one parameter that is not simply the measured average:

$$
\mu = \bar{r}_{\log} \cdot f + \frac{\sigma^{2}}{2}
$$

with $\bar{r}_{\log}$ the mean log return per observation, $f$ the annualization factor and $\sigma^{2}$ the annual variance. The half-variance term is the Itô convexity correction. The drift parameter of the process is an expected *simple* growth rate, while what was measured is an average *log* return, and the two differ by exactly half the variance; adding it back is what makes the expected log growth of the simulated paths equal the average log return of the window. Without it, the paths would grow more slowly than the data they came from.

Cash is carried differently from the holdings, in every mode. It enters the portfolio path at its weight and stays there: the cash sleeve **earns exactly zero** across the whole horizon and contributes no variation of its own.

---

## 🧮 The Drift Is an Estimate {: #the-drift-is-an-estimate }

Whatever the mode, the centre of the cone rests on the window's average growth — the bootstrap draws every row with the same probability, the normal curve sets its drift from the same mean — and that average is a sample estimate, with a standard error of its own. The cone does not contain that error: it is the spread of the paths *given* the drift. So beside the result, a line states how far that error alone moves the median.

With $\hat{\sigma}$ the standard deviation of the portfolio's log return per observation over the $n$ observations the simulation reads — cash counted at its weight, earning nothing — and $H$ the horizon in steps, the 95% factor is

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

and the median $M$ of the last day is given the range $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$: *The drift comes from … observations: that alone puts this median between … and ….* When $\varphi$ exceeds the spread of the cone itself, $(1 + P_{95})/(1 + P_{5})$, the line becomes an amber warning: the uncertainty about the drift alone is then wider than the band the simulation drew.

The exponent grows with $H$ and shrinks only with $\sqrt{n}$: doubling the horizon doubles it, while halving it takes four times as much history. That is the [ratio between horizon and history](#why-beta), written as a number.

---

## 🚧 Limits {: #limits }

A simulation is refused, rather than run badly, in the cases below. The refusal is itself the result — the simulation comes back unavailable — and the banner of **What if…?** says why:

| Refusal | When | On screen | What to change |
|---|---|---|---|
| Too little history | Fewer than 30 observations in the simulation's window | *Insufficient history for this calculation.* | No setting: the shared history grows with time, or a broker without the recently listed holding can be simulated from its own page |
| Block longer than the history | A requested block length spans more observations than the simulation reads | *Invalid calculation parameters.* | A shorter block |
| Path count | Quasi-Monte Carlo with a path count that is not a power of two | *Invalid calculation parameters.* | A power of two: 4 096, 8 192, 16 384… |
| Too large even at 1 024 paths | Any mode, when a request above the budgets would still exceed one at 1 024 paths — in practice 1 024 × horizon days × holdings above 200 000 000 | *This simulation is too large to run, even after lowering the simulation paths to 1,024. Use a shorter horizon.* | A shorter horizon (a request of fewer than 1 024 paths that fits as asked runs as asked) |
| Sequence too large | Normal curve with quasi-Monte Carlo, when holdings × horizon days exceeds 21 201 | *This quasi-Monte Carlo simulation is too large to run. Shorten the horizon or choose Monte Carlo sampling.* | A shorter horizon, or Monte Carlo sampling |
| Too many holdings | Any mode, when more than 100 holdings take part | *A simulation can include at most 100 holdings, and this portfolio has more. Simulate a broker with fewer holdings instead.* | No setting: a broker with fewer holdings, simulated from its own page |

Every size limit answers `resource_limit` — too large to run, which is neither a failure nor a fault in the parameters. Its details name the limit met, the value reached and the ceiling, and a `remedy` names what brings the request back within reach. The remedy chooses the sentence on screen, so each one says what to change; a size refusal that names no remedy, or one the banner has no sentence for, is shown with the general *This calculation is too large to run.* The block-length refusal is a refusal of a setting instead, and its code says so — invalid parameters rather than insufficient history. It states the length requested, the observations it spans and the observations the simulation reads: the remedy is a shorter block, since more history is not to be had. The Sobol refusal states the number of sequence dimensions it needs — one per holding and per day of the horizon — and the limit. At the default horizon of 365 days, the limit admits 58 holdings; at the longest, 3 650 days, it falls between five and six: five holdings need 18 250 dimensions, six need 21 900. The path count plays no part in it, and Monte Carlo sampling has no such limit.

Two path budgets bound every simulation: paths × (horizon days + 1) at most 20 000 000, and paths × horizon days × holdings at most 200 000 000. A request within both runs as asked. Above them the simulation is not refused: the path count falls to the largest power of two that fits, never below 1 024, and on the **What if…?** step the result says so — *… paths instead of …: as many as fit the calculation for this portfolio and horizon.* At the default 365 days and 8 192 paths, 66 holdings run 8 192 paths and 67 run 4 096: 8 192 × 365 × 67 = 200 335 360. At the default 8 192 paths, any horizon beyond 2 440 days exceeds the first budget — at the longest, 3 650 days, 8 192 × 3 651 = 29 908 992 — and falls to 4 096 paths, 14 954 496 — or fewer when the second budget binds too: at 3 650 days, 4 096 paths fit up to 13 holdings (4 096 × 3 650 × 13 = 194 355 200). Only when even 1 024 paths do not fit is the simulation refused, and since 1 024 paths stay within the first budget at every horizon offered, that happens only through the second: with 100 holdings, 1 024 paths fit up to 1 953 days (1 024 × 1 953 × 100 = 199 987 200), and a longer horizon is refused. Past 100 holdings no setting helps: the scope is refused before anything is resampled or estimated, whatever the settings, and what remains is to simulate a single broker with fewer holdings. In every count, the holdings are those the simulation reads, so an [excluded](data-quality.md#exclusions) holding counts in none of them. A request beyond several limits meets them one at a time: each refusal names one, and the next appears once it is cured.

---

## 💡 Interpretation {: #interpretation }

Read the output as what the mode implies, never as what is expected to happen:

- **Nothing in it is evidence.** A resampled path rearranges what the window contained; a model path is a consequence of the drift, the volatility and the correlations fed in. Neither carries information the window did not already hold, and a regime adds only the hypothesis it declares.
- **More paths reduce sampling error, not model error.** Raising the path count makes the result converge — to the answer *this mode* gives. No number of paths adds a crash the window did not contain, thickens a Gaussian tail or makes a fixed correlation move.
- **The centre of the distribution is an extrapolation.** It is the window's average growth carried forward unchanged — shifted, under a crisis or a shock, by the amount the regime declares. A window that rose produces futures that rise, for as long as the horizon runs, and how precisely that average is known is the [drift's uncertainty](#the-drift-is-an-estimate).
- **The spread is as wide as the window was, and no wider** — save for the factor a regime declares. A calm estimation period supplies calm swings and a comfortable co-movement, and the simulation then produces a calm future in perfectly good faith.

The figures that read what actually happened — [Value at Risk](value-at-risk.md), [Worst Realization](worst-realization.md), [Max Drawdown](max-drawdown.md) — are at least bounded by a history that occurred. A simulation is bounded only by its own assumptions. The normal curve can show a loss worse than anything on record, whose shape is the model's rather than the market's; a long resampled path can string bad blocks together into a fall the market never delivered in one stretch.

---

## ⚠️ Limitations {: #limitations }

!!! warning "The window is the only source"

    Every mode reads one window — the simulation's [own](#why-beta), all the history the holdings share or the period chosen inside it, not the page's period: the bootstrap reuses its most recent rows that fit, the normal curve fits its averages, and both weigh every observation equally, with no additional weight on recent ones. A window without a crash holds none to draw, and a window that rose is projected forward rising, however long the horizon. The window each result was computed on is published with it, its dates and its observation count stated beside the cone on the **What if…?** step — see [Data Quality](data-quality.md).

!!! warning "The normal curve understates the tails"

    Real market returns produce extreme moves more often, and larger, than a normal distribution allows for. The *Normal curve (GBM)* mode, built on Gaussian increments, therefore reports rare outcomes as rarer and milder than they have historically been, and it does so most confidently at the far end of the distribution — the part a risk simulation exists to describe. [Value at Risk](value-at-risk.md) covers the same failure in its parametric form. The bootstrap keeps the window's own tails: no thinner, and no thicker.

!!! warning "Volatility clusters only as far as a block"

    In the normal curve, volatility is a single number for the entire horizon, so a bad day does not make the following day any more likely to be bad. The bootstrap keeps the window's clustering inside each block, a few days long, and loses it at the joins: a resampled turbulent spell lasts about as long as a block, not as long as the one it came from, unless a *Prolonged crisis* declares one. Real markets behave otherwise: turbulent periods arrive in runs, and crises persist. A simulated worst stretch is not the same object as a historical crisis and should not be compared with one.

!!! warning "Correlations never break"

    The normal curve applies one correlation matrix to every future; the bootstrap carries the window's own co-movement, and the regimes leave it unchanged by design. Neither can produce, unless the window contains it, the event that most damages a diversified portfolio: correlations rising towards one exactly when markets fall, leaving holdings that had been offsetting each other to fall together instead. [Correlation](correlation.md) covers the measured version, and how much it depends on the window it was taken from.

!!! warning "Cash stands still, and nothing else happens"

    The cash portion of the portfolio neither grows nor varies over the horizon, whatever it might earn in reality, and the composition is held without rebalancing. Costs, cash flows and inflation are left out too: the result lists them under *Left out of the cone*. The longer the horizon, the more these simplifications matter.

---

## 🔗 Related {: #related }

- 📊 **[Volatility](volatility.md)** — the dispersion measure the normal curve takes as one of its two parameters
- 🔗 **[Correlation](correlation.md)** — the co-movement structure the simulation holds fixed across every path
- 📅 **[Observed Annualization](observed-annualization.md)** — the measured frequency that turns calendar days into steps, and the window's statistics into annual ones
- 📉 **[Value at Risk](value-at-risk.md)** — the same tail question answered from observed returns instead of generated ones
- ⏮️ **[Historical Replay](historical-replay.md)** — a real episode applied to the current portfolio, where nothing is generated
- 🧪 **[Data Quality](data-quality.md)** — the window and observation count the parameters were estimated from
