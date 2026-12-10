# 🌦️ Prescribed Regimes {: #prescribed-regimes }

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

with $f$ the window's observed frequency and $m$ the number of steps the shock covers. The spans are converted into
steps the way the horizon is.

- **Prolonged crisis.** Over a year of steps, the shift compounds to a factor of $0.8$ — a level 20% lower each year
  than the history alone would give — on top of swings two and a half times as wide.
- **Shock and recovery.** Over its span the shift compounds to $0.65$, a 35% drop on top of the history, and always in
  full: on a horizon shorter than two months, the whole drop falls within the horizon.

!!! example "A shock on trading days"

    On a window of trading days, $f = 252$, the two months of the shock are $m = 42$ steps. Each of them shifts every
    holding by $\ln(0.65)/42 \approx -0.0103$: after the 42 steps the level is $e^{\ln 0.65} = 0.65$ of what the
    history alone would give.

A regime is **declared, never estimated**: these numbers are the hypothesis, written down, not something measured from
your data. Each step applies the same $k_s$ and the same $\delta_s$ to every holding, which leaves the correlations
between them those of the history.

When the horizon is shorter than a regime's span, the regime covers the horizon only, and the result says so. For a
crisis over a one-year horizon: *Declared over 426 days, applied over 365: the cone answers the shorter question.*
