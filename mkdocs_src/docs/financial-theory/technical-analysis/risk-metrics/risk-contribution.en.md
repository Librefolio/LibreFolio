# 🧩 Risk Contribution

Risk contribution attributes total portfolio risk back to the individual holdings, and what each position contributes
is generally not the same as how much of the portfolio it represents.

The weights are visible in the portfolio itself. Where the **risk** comes from is not: a position's contribution
depends on how volatile it is and on how it moves together with everything else it is held alongside.

---

## 🔢 Formula {: #formula }

The decomposition starts from the portfolio variance written through the covariance matrix $\Sigma$ of the asset returns and the vector of weights $w$:

$$
\sigma_p = \sqrt{w^{\top} \Sigma\, w}
$$

Three quantities are derived from it, in this order:

$$
MCTR_i = \frac{(\Sigma w)_i}{\sigma_p}, \qquad
CCTR_i = w_i \cdot MCTR_i, \qquad
PCTR_i = \frac{CCTR_i}{\sigma_p}
$$

| Quantity | Reads as | Answers |
|---|---|---|
| $MCTR_i$ — marginal | Sensitivity of portfolio volatility to the weight of $i$ | *If I add a little of this position, how much does total risk move?* |
| $CCTR_i$ — component | That sensitivity multiplied by the weight actually held | *How much of the total risk does this position bring, in volatility units?* |
| $PCTR_i$ — percentage | The component as a share of total volatility | *What fraction of the portfolio's risk is this position?* |

The marginal figure is the derivative $\partial \sigma_p / \partial w_i$: it describes the **next** unit of the
position, not the one held. The component figure describes the holding as it stands.

!!! example "Two holdings at half each"

    One asset swings 20% a year, the other 10%, with a correlation of 0.5, each at a weight of 50%. Then
    $(\Sigma w) = (0.025,\ 0.010)$ and $\sigma_p = \sqrt{0.0175} \approx 13.2\%$:

    | Holding | Weight | $MCTR$ | $CCTR$ | $PCTR$ |
    |---|---|---|---|---|
    | The 20% asset | 50% | 18.9% | 9.4% | **71%** |
    | The 10% asset | 50% | 7.6% | 3.8% | **29%** |

    Half the money, almost three quarters of the risk. The two components add up to the 13.2% of the portfolio.

!!! info "The annualization is applied to the covariance matrix"

    Every entry of $\Sigma$ is multiplied by the observed annualization factor $f$ before the decomposition runs, so
    the portfolio volatility and all three contribution figures come out on an annual basis.

    Scaling a covariance by $f$ is the matrix form of multiplying a standard deviation by $\sqrt{f}$ — the same
    operation, and the same measured factor, used by [Volatility](volatility.md). See
    [Observed Annualization](observed-annualization.md) for where $f$ comes from.

---

## ➗ Why the Parts Add Up {: #why-the-parts-add-up }

The component contributions sum to the portfolio volatility **exactly**, and the percentage contributions therefore sum to $1$:

$$
\sum_i CCTR_i = \sum_i w_i \frac{(\Sigma w)_i}{\sigma_p} = \frac{w^{\top} \Sigma\, w}{\sigma_p} = \frac{\sigma_p^{2}}{\sigma_p} = \sigma_p
\qquad\Longrightarrow\qquad
\sum_i PCTR_i = 1
$$

This is not an approximation, and not a normalisation applied afterwards to force a round total. It is Euler's
decomposition, and it holds because $\sigma_p$ is **homogeneous of degree 1** in the weights: doubling every weight
doubles the portfolio volatility. Any such function is recovered exactly by the sum of its arguments times its own
partial derivatives.

Because the shares are exact and add to one, **a percentage contribution can be compared directly against a weight**.
A position at 10% of the portfolio carrying 30% of the risk is a statement with no hidden scaling in it.

---

## ⚖️ Contribution Is Not Weight {: #contribution-is-not-weight }

The two numbers answer different questions, and they separate for two reasons that compound:

- **Volatility.** A position that moves twice as much as the rest brings more risk per unit of capital.
- **Correlation.** A position that moves *with* the others adds its volatility on top of theirs; one that moves
  against them partly cancels what the others do. The same holding, at the same weight, contributes differently
  depending on the company it keeps.

That second reason is why the contribution cannot be read off a single position in isolation: $(\Sigma w)_i$ contains
every covariance between asset $i$ and the rest of the portfolio, so changing an *unrelated* holding changes this one's
contribution.

!!! tip "Where the metric earns its place"

    A small position in something volatile and closely tied to the rest of the book can carry a share of risk several
    times its share of capital — and the portfolio view, which shows weights, will never show it. Conversely, a large
    holding that moves out of step with everything else can contribute far less risk than its size suggests.

    [Correlation](correlation.md) says which pairs move together; this says what that costs once the amounts held are
    taken into account.

On the **Risk** tab, the block **Am I as diversified as I think?** draws one bar per holding: the gap between its share
of the risk and its weight, red where it carries more risk than weight, green where less.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="The block Am I as diversified as I think? on the Dashboard: below three summary cards, one row per holding with a bar from the centre, red to the right for a holding that carries more risk than weight and green to the left for one that carries less, with its weight and risk contribution written under the bar" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 What the Inputs Must Satisfy {: #what-the-inputs-must-satisfy }

The decomposition refuses inputs it cannot honestly decompose. These are **declared boundaries** of the contract, not
gaps left by omission:

| Requirement | Behaviour when violated |
|---|---|
| Weights must be non-negative | Rejected — short positions are outside the contract |
| The composition must not be leveraged | Rejected upstream — asset weights above 100% of scope value are outside the contract |
| The covariance matrix must be symmetric | Rejected, within a numerical tolerance for floating-point noise |
| Matrix dimensions must match the weights | Rejected |
| All return series must share one common calendar | Rejected — the covariance matrix is built over a single observation calendar |

Negative weights are refused (`risk_contributions_from_covariance` raises on them), so every holding the decomposition
sees is long. That does **not** make every contribution positive.

The sign of a component contribution is the sign of $(\Sigma w)_i = \sum_j \sigma_{ij} w_j$, the covariance of asset
$i$ with the portfolio as a whole. A long position that tends to move **against** the rest of the book — a hedge — has
$(\Sigma w)_i < 0$, and therefore a negative marginal, component and percentage contribution, at a positive weight.

Such a negative share is published as computed: nothing floors it at zero. The position **removes** volatility from the
portfolio, and the shares still sum to exactly $1$, the others then summing to more than $1$ between them.

Cash is handled without appearing in the matrix at all. Asset weights sum to one minus the cash share, so the volatility
computed is already that of the **whole** portfolio, cash included. Cash never shows up as a contributor, because a
holding that does not move has a marginal contribution of zero; the cash share is published alongside the
contributions.

---

## 💡 Interpretation {: #interpretation }

Read the percentage contribution **against the weight**, not on its own:

- contribution ≈ weight — the position carries its own share, no more
- contribution > weight — it is a concentrated source of risk relative to the capital committed to it
- contribution < weight — it is diluting portfolio risk, either because it is calm or because it moves differently from the rest
- contribution < 0 — it is hedging: it moves against the portfolio as a whole, so holding it lowers total volatility, and every other position's share is correspondingly larger

The marginal figure answers a different question and is the one to use when thinking about a change: it says what the
**next** euro into that position does to total volatility. A position can carry a large component contribution simply
because it is large, while its marginal contribution is unremarkable.

---

## ⚠️ Limitations {: #limitations }

!!! warning "It decomposes volatility, not loss"

    Every figure on this page is a share of **portfolio volatility**. Volatility counts moves in both directions, so a
    position that contributes 30% of the risk is not thereby expected to produce 30% of any loss. Contributions to a
    downside figure are a different decomposition. For what fluctuation does and does not capture, see
    [Volatility](volatility.md).

!!! warning "It is a snapshot of the current composition"

    The weights are the ones held now, and the covariance matrix is estimated over the analysed window. The result
    describes today's portfolio measured against that history — not how the risk was distributed in the past, when the
    composition was different.

!!! warning "The matrix is an estimate, and it inherits its window"

    Covariances are estimated from a finite sample over one common calendar. A short window, a turbulent stretch, or an
    asset with a sparse price history produces an estimate that a different window would not reproduce, and every
    contribution derives from it. Correlations in particular move when markets are stressed.

    Each result publishes the observation count and the window it used — see [Data Quality](data-quality/index.md).

!!! warning "Zero volatility returns zeros, not an absent result"

    If the portfolio volatility is indistinguishable from zero, all three contribution figures are returned as exactly
    zero. That is the answer, not a placeholder: with no risk to attribute, every share of it is nothing.

    On [Beta and Active Return](beta-active-return.md), by contrast, a benchmark with no variance produces **no value
    at all**: there the quantity would be a division by zero; here it exists and equals zero.

---

## 🔗 Related {: #related }

- 🔗 **[Correlation](correlation.md)** — which holdings move together, before amounts are taken into account
- 📊 **[Volatility](volatility.md)** — the total being decomposed
- 🎯 **[Concentration](concentration.md)** — how much of the portfolio sits in how few positions
- 🗓️ **[Observed Annualization](observed-annualization.md)** — the factor applied to the covariance matrix
- 🧪 **[Data Quality](data-quality/index.md)** — the window and the observations the matrix was estimated on
