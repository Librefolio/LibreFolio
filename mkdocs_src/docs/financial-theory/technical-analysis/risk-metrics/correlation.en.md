# 🔗 Correlation

Correlation measures **how two positions move in relation to each other**. It is the metric that decides whether a
portfolio is genuinely diversified or merely long: owning many things is not diversification if those things rise and
fall together.

---

## 🔢 Formula {: #formula }

For two return series $r_i$ and $r_j$ observed over the same $N$ periods, the Pearson correlation coefficient is their
covariance normalised by their standard deviations:

$$\rho_{i,j} = \frac{\mathrm{Cov}(r_i, r_j)}{\sigma_i \, \sigma_j}$$

with the unbiased ($N-1$) sample estimators:

$$\mathrm{Cov}(r_i, r_j) = \frac{1}{N-1} \sum_{t=1}^{N} (r_{i,t} - \bar{r_i})(r_{j,t} - \bar{r_j}) \qquad \sigma_i = \sqrt{\frac{1}{N-1} \sum_{t=1}^{N} (r_{i,t} - \bar{r_i})^2}$$

Dividing by the two standard deviations is what makes the result comparable: covariance is expressed in squared return
units and grows with the volatility of its inputs, while $\rho$ is a pure number bounded by $-1$ and $+1$ whatever the
assets are.

!!! info "Correlation is computed after currency conversion"

    Returns enter the calculation already converted into the target currency of the analysis — the same rule for a
    portfolio and for a set of assets. The figure describes what a holder measuring in that currency experienced,
    exchange-rate movements included, not what the instrument did in its home currency.

---

## 💡 Interpretation {: #interpretation }

The coefficient has three reference points, and only three that require no convention:

| Value | Meaning |
|---|---|
| $\rho = +1$ | The two series move in perfect lockstep: one is an exact positive linear function of the other |
| $\rho = 0$ | No **linear** relationship between the two series over the observed window |
| $\rho = -1$ | Perfect opposition: one series is an exact negative linear function of the other |

Everything between those poles is a matter of degree. To make the matrix readable, LibreFolio reads each coefficient
in one of four bands, wherever it draws a correlation matrix — on the Risk tab of the Dashboard and of a broker's page,
and on the [Correlation tab](../../../user/assets/correlation.md#correlation) of the Assets page:

| Band | Range | Reading shown |
|---|---|---|
| High | $\rho > 0.7$ | they move together |
| Moderate | $0.3 \le \rho \le 0.7$ | they move together in part |
| Low | $-0.3 < \rho < 0.3$ | they move independently |
| Inverse | $\rho \le -0.3$ | they move in opposite directions |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="The Correlation box of the Assets page: the matrix of the selected assets ordered by similarity, with the sector and region chips above it, the colour scale from −1 to +1 below, and beside it the lists The most alike, with a near-identical pair, and The ones that offset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The band is the reading in each cell's tooltip and the cut of the two lists beside the matrix. The thresholds are
symmetric about zero, so a weak coefficient reads as independence whatever its sign: $\rho = -0.01$ is no evidence that
two assets offset each other.

- **The two lists keep only the clear cases**: *the most alike* the high band, *the ones that offset* the inverse
  band.
- **A pair with $\rho \ge 0.9$ is flagged *near-identical***: two instruments that are, for practical purposes, a
  single exposure.
- **A cell without a coefficient falls in no band**: an unknown correlation is never read as a low one.

The bands are reading aids, not verdicts. No level makes a pair "too correlated": the answer depends on how much of
the portfolio those two positions represent, which the matrix alone cannot say.

### 🧩 Why the Matrix Answers "Am I Diversified?" {: #why-the-matrix-answers-am-i-diversified }

The number of positions is a count; diversification is a behaviour. Ten holdings that all respond to the same driver
behave, in a bad month, like one position held ten times. The correlation matrix makes that visible: it is the map of
the relationships, not a verdict on them.

Read it for structure rather than for individual values — the clusters of positions that move together, the pairs that
genuinely do not, and whether a supposed diversifier actually behaves like one.

The diagonal carries no information: wherever it holds a value, that value is $+1$ by construction. A flat series' own
diagonal cell is `undefined`, and a matrix below the observation floor holds no values at all (see
[How Each Cell Is Computed](#how-each-cell-is-computed)).

The default order of the matrix, *By similarity*, serves that reading. It arranges the assets by agglomerative
clustering with average linkage on the distance

$$d_{ij} = 1 - |\rho_{ij}|$$

so that strongly linked pairs — in the same direction or in opposite ones — end up side by side, and clusters show as
blocks.

- **Average rather than single linkage**, because single linkage chains: two unrelated groups joined through one
  intermediate asset would be drawn as a single block.
- **A pair without a coefficient** is placed at the maximum distance, $d_{ij} = 1$, so a missing value can never pull
  two assets into the same block.
- **Ties are broken by position**, so the same matrix always produces the same order.

Correlation answers *how* the positions move together. It says nothing about **how much** of the portfolio each one
represents, which is why it is read alongside [Concentration](concentration.md) and
[Risk Contribution](risk-contribution.md): a strong correlation between two marginal positions matters far less than a
moderate one between the two largest.

---

## 🧮 How Each Cell Is Computed {: #how-each-cell-is-computed }

Every cell of the matrix comes back in one of three states, and every cell carries the observation count it was judged
on, together with the calendar coverage figure (see below).

| Cell status | When | What is published |
|---|---|---|
| `ok` | The shared calendar holds enough observations and neither series is flat | The coefficient, clamped to $[-1, +1]$ |
| `insufficient` | The shared calendar holds fewer observations than the required minimum — every cell of the matrix is then in this state | No value — the count is published without a coefficient |
| `undefined` | At least one of the two series has (numerically) zero variance | No value — a series that never moves has no direction to share |

The minimum is applied to the **matrix as a whole**, not pair by pair. Every series sits on the same shared calendar
(see below), so every pair is computed on the same dates and there is a single observation count: it either clears
the floor or every cell is reported as insufficient.

The default floor is 20 observations, and it is an adjustable parameter of the analysis (`min_observations`) rather
than a hard-coded rule.

Each non-`ok` state that occurs at least once raises a warning on the result, so a matrix that is wholly or partly
unusable says so instead of leaving blank cells to be interpreted:

| Warning | Raised when |
|---|---|
| `insufficient_pair_history` | The matrix is below the floor — despite its name, it always concerns the whole matrix |
| `flat_series` | A series is flat: it blanks only its own row and column, and leaves every other correlation untouched |
| `low_pair_coverage` | The shared calendar covers less of the requested period than `min_coverage` (default 0.6, i.e. 60%) |

The coverage is a single figure for the whole matrix — the calendar's observations over the requested period's — and
every cell carries it, since all pairs share the same dates.

Its threshold does not change a cell's status: the cells can still be `ok` while the warning tells you the window is
much shorter than requested, as a short history makes it.

!!! info "All series share one calendar"

    Every series in scope is aligned onto a single
    [shared calendar](data-quality/alignment.md#alignment-what-missing-data-actually-costs): a date enters the analysis
    only if **every** holding can be valued on it in the target currency. The cost is collective: a holding with a
    short history shortens the window for the whole matrix.

    A gap inside a history removes no dates: the last known price or exchange rate is carried forward, and only those
    held over beyond the [staleness threshold](data-quality/freshness.md#staleness-threshold) count against the result.

    On a set of assets picked directly, an asset with **no price series at all** is excluded from the scope before the
    calendar is built, with an `assets_excluded` warning and a `partial` result. It does not appear as a flat row, and
    it does not shorten the window for the other assets. See [Exclusions](data-quality/exclusions.md#exclusions).

---

## ⚠️ Limitations {: #limitations }

!!! warning "Correlation only sees the linear part of a relationship"

    $\rho$ measures how well the relationship between two series is described by a straight line. A dependency that is
    real but curved — one asset reacting only to large moves of another — can produce a coefficient near zero. A low
    correlation means "no linear link was detected in this window", never "these positions are unrelated".

!!! warning "One number for the whole window"

    A correlation is an average over the requested period. A pair that was unrelated for most of the window and moved
    together at the worst moment produces a reassuring average. Correlations observed in calm conditions are not a
    promise about behaviour under stress, when positions that looked independent frequently stop being so.

!!! warning "Correlation is not causation, and not magnitude"

    Two assets can be strongly correlated through a common driver with no relationship to each other. And correlation
    says nothing about size: a pair correlated at $+1$ where one asset moves violently and the other barely at all
    shares direction, not risk. Magnitude belongs to [Volatility](volatility.md), weight to
    [Risk Contribution](risk-contribution.md).

---

## 🔗 Related {: #related }

- 🧩 **[Concentration](concentration.md)** — how much of the portfolio each position actually represents
- ⚖️ **[Risk Contribution](risk-contribution.md)** — which positions drive portfolio risk once correlation and weight are combined
- 📊 **[Volatility](volatility.md)** — the magnitude that correlation deliberately normalises away
- 🧪 **[Data Quality](data-quality/index.md)** — the shared calendar, and what a missing date costs the whole matrix
