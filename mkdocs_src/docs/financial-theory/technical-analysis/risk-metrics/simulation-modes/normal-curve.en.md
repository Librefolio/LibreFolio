# 📈 The Normal Curve (GBM)

## 📈 Geometric Brownian Motion {: #the-process }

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

The **Sampling strategy** offered with the normal curve — and only with it — is between **Monte Carlo** and
**quasi-Monte Carlo**. It is a choice about how the random numbers are produced, and about nothing else. The bootstrap
has no such choice: it always draws the starts of its blocks from a seeded pseudo-random generator.

!!! warning "Two entries are not two models"

    A menu with two items invites the reading that there are two models available, and that one of them might suit a portfolio better than the other. There are not two. Both entries drive the same geometric Brownian motion, with the same drift, the same volatility and the same correlation matrix, and both draw **Gaussian** numbers to do it.

    Quasi-Monte Carlo buys **convergence**, not realism. Its low-discrepancy sequence covers the sample space more evenly than pseudo-random draws, so the estimate settles down with fewer paths. It does not simulate a different market, and it repairs none of the assumptions on this page.

What does differ is what each needs in order to be reproducible, and what each demands of the path count:

| | Monte Carlo | Quasi-Monte Carlo |
|---|---|---|
| Numbers drawn from | a pseudo-random generator | a Sobol low-discrepancy sequence |
| Reproduced by | a random seed | a start index in the sequence |
| Path count | no further requirement | must be a **power of two** |
| Additional limit | — | holdings × horizon days at most 21 201 — see [The Quasi-Monte Carlo Sequence](limits.md#the-quasi-monte-carlo-sequence) |

Both are fully reproducible: the same seed, or the same start index, regenerates the same paths. A seed and a Sobol
start index are mutually exclusive.

The interface offers no start index: the simulation step always enters the sequence at 0, on the Dashboard and on the
asset page alike. Only the API accepts another one.

---

## 📐 Where the Parameters Come From {: #parameters }

In the normal curve, the model is supplied by measurement rather than by choice. The returns of the simulation's [whole window](index.md#why-beta) are converted to log returns, and from those:

- the **covariance** is the sample covariance, symmetrised and scaled to annual terms. Every observation in the window carries the same weight — a return from the first day counts exactly as much as one from the last;
- the **volatilities** are the square roots of its diagonal, and the **correlation matrix** is what remains once that scale is divided out;
- the scaling to annual terms uses the measured observed-span factor described in [Observed Annualization](../observed-annualization.md), not a fixed convention.

```mermaid
flowchart LR
    W["the window's<br/>log returns"] --> C["covariance<br/>× f"]
    C --> V["volatilities"]
    C --> R["correlation matrix"]
    W --> M["mean × f<br/>+ σ²/2"]
    V --> G["one GBM<br/>for all holdings"]
    R --> G
    M --> G
    G --> P["paths: Monte Carlo<br/>or quasi-Monte Carlo"]
```

The drift is the one parameter that is not simply the measured average:

$$
\mu = \bar{r}_{\log} \cdot f + \frac{\sigma^{2}}{2}
$$

with $\bar{r}_{\log}$ the mean log return per observation, $f$ the annualization factor and $\sigma^{2}$ the annual
variance. The half-variance term is the Itô convexity correction.

The drift of the process is an expected *simple* growth rate, while what was measured is an average *log* return; the
two differ by exactly half the variance. Adding it back makes the expected log growth of the simulated paths equal the
average log return of the window. Without it, the paths would grow more slowly than the data they came from.

!!! example "A window that grew 6% a year in log terms"

    $\bar{r}_{\log} \cdot f = 0.06$ and $\sigma = 0.20$, so $\sigma^2 / 2 = 0.02$ and $\mu = 0.08$. The simulated
    paths then grow by $\mu - \sigma^2/2 = 0.06$ a year in log terms, as the window did.

Cash is carried differently from the holdings, in every mode. It enters the portfolio path at its weight and stays there: the cash sleeve **earns exactly zero** across the whole horizon and contributes no variation of its own.
