# 🚧 Refusals and Size Limits {: #limits }

A simulation is refused, rather than run badly, in the cases below. The refusal is itself the result — the simulation comes back unavailable — and the banner of **What if…?** says why:

| Refusal | When | On screen | What to change |
|---|---|---|---|
| Too little history | Fewer than 30 observations in the simulation's window | *Insufficient history for this calculation.* | No setting: the shared history grows with time, or a broker without the recently listed holding can be simulated from its own page |
| Block longer than the history | A requested block length spans more observations than the simulation reads | *Invalid calculation parameters.* | A shorter block |
| Path count | Quasi-Monte Carlo with a path count that is not a power of two | *Invalid calculation parameters.* | A power of two: 4 096, 8 192, 16 384… |
| Too large even at 1 024 paths | Any mode, when a request above the budgets would still exceed one at 1 024 paths — in practice 1 024 × horizon days × holdings above 200 000 000 | *This simulation is too large to run, even after lowering the simulation paths to 1,024. Use a shorter horizon.* | A shorter horizon (a request of fewer than 1 024 paths that fits as asked runs as asked) |
| Sequence too large | Normal curve with quasi-Monte Carlo, when holdings × horizon days exceeds 21 201 | *This quasi-Monte Carlo simulation is too large to run. Shorten the horizon or choose Monte Carlo sampling.* | A shorter horizon, or Monte Carlo sampling |
| Too many holdings | Any mode, when more than 100 holdings take part | *A simulation can include at most 100 holdings, and this portfolio has more. Simulate a broker with fewer holdings instead.* | No setting: a broker with fewer holdings, simulated from its own page |

A request beyond several limits meets them one at a time: each refusal names one, and the next appears once it is
cured. In every count below, the holdings are those the
simulation reads, so an [excluded](../data-quality/exclusions.md#exclusions) holding counts in none of them.

---

## 📦 The Path Budgets {: #the-path-budgets }

Two budgets bound every simulation:

| Budget | Ceiling |
|---|---|
| paths × (horizon days + 1) | 20 000 000 |
| paths × horizon days × holdings | 200 000 000 |

A request within both runs as asked. Above them the simulation is not refused: the path count falls to the largest
power of two that fits, never below 1 024. On the **What if…?** step the result says so — *… paths instead of …: as
many as fit the calculation for this portfolio and horizon.*

!!! example "Where the default 8 192 paths fall"

    - **365 days.** 66 holdings run 8 192 paths; 67 run 4 096, because 8 192 × 365 × 67 = 200 335 360.
    - **Beyond 2 440 days** the first budget binds at any number of holdings: at 3 650 days, 8 192 × 3 651 =
      29 908 992, so the count falls to 4 096 (14 954 496).
    - **3 650 days, many holdings.** The second budget binds too: 4 096 paths fit up to 13 holdings
      (4 096 × 3 650 × 13 = 194 355 200).

Only when even 1 024 paths do not fit is the simulation refused. Since 1 024 paths stay within the first budget at
every horizon offered, that happens only through the second: with 100 holdings, 1 024 paths fit up to 1 953 days
(1 024 × 1 953 × 100 = 199 987 200), and a longer horizon is refused.

Past 100 holdings no setting helps: the scope is refused before anything is resampled or estimated, and what remains
is to simulate a single broker with fewer holdings.

---

## 🔢 The Quasi-Monte Carlo Sequence {: #the-quasi-monte-carlo-sequence }

The Sobol refusal states the number of sequence dimensions it needs — one per holding and per day of the horizon — and
the limit, 21 201. The path count plays no part in it, and Monte Carlo sampling has no such limit.

| Horizon | Holdings admitted |
|---|---|
| 365 days (the default) | up to 58 |
| 3 650 days (the longest) | up to 5: five need 18 250 dimensions, six need 21 900 |

---

## 🧾 What a Refusal Carries {: #what-a-refusal-carries }

- **A size limit** answers `resource_limit` — too large to run, which is neither a failure nor a fault in the
  parameters. Its details name the limit met, the value reached and the ceiling.
- **Its `remedy`** names what brings the request back within reach, and chooses the sentence on screen. A size refusal
  that names no remedy, or one the banner has no sentence for, is shown with the general *This calculation is too
  large to run.*
- **The block-length refusal** is a refusal of a setting instead: invalid parameters rather than insufficient history.
  It states the length requested, the observations it spans and the observations the simulation reads. The remedy is
  a shorter block, since more history is not to be had.
