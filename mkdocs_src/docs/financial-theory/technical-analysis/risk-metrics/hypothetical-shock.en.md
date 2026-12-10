# ⚡ Hypothetical Shock

A hypothetical shock replaces the historical episode with a chosen one, which makes it possible to test a scenario
that the available history never contained.

[Historical Replay](historical-replay/index.md) asks *what would that episode do to me?* — the movements are real and
you only choose the dates. A hypothetical shock asks *what would happen if I decided this?* — you choose the movements.
Neither is a forecast; they differ in where the numbers come from.

---

## 🔢 How the Shock Is Computed {: #how-the-shock-is-computed }

You pick one **dimension** to shock along — asset class, sector or geography — and assign a return to its buckets:
*technology falls 30%, energy rises 5%*. The analysis then works in two steps.

First, each holding's shock is assembled from its exposures to those buckets:

$$
s_i = \sum_b e_{ib} \cdot \text{shock}_b
$$

where $e_{ib}$ is holding $i$'s exposure to bucket $b$. A holding is rarely *in* a single bucket: a diversified fund
spread across several sectors receives an **exposure-weighted blend** of the shocks you configured, not one of them.

Second, the portfolio impact is the weighted sum of those per-holding shocks, and each holding's contribution is its own term:

$$
r_{shock} = \sum_i w_i \, s_i, \qquad \text{contribution}_i = w_i \, s_i
$$

!!! example "A fund split between two sectors"

    A fund holds 60% technology and 40% energy, and weighs 25% of the portfolio. With technology at −30% and energy at
    +5%:

    $$
    s = 0.6 \times (-30\%) + 0.4 \times 5\% = -16\%, \qquad \text{contribution} = 0.25 \times (-16\%) = -4\%
    $$

There is no return history in this calculation. Unlike every other analytic in the section, a hypothetical shock does
not read a single past observation: it needs today's weights and today's classifications, and nothing else. The result
reports zero observations for that reason.

---

## 🧾 What Happens to What You Did Not Configure {: #what-you-did-not-configure }

A scenario is never complete. You shock technology, and the portfolio also holds bonds, gold and a fund you never
thought about. What the analysis does with the rest is the most important thing on this page — and it is **not the same
for every dimension**.

| Dimension | What happens to what you did not configure |
|---|---|
| **Sector**, **geography** | You cannot leave it undefined. The scenario is **refused** unless it includes an `Other` bucket, so the remainder moves by an amount **you chose** |
| **Asset class** | An unconfigured bucket receives a shock of **zero**, and the result records it with the rule `unconfigured_zero`; the app lists those buckets under the total |

The refusal in the first row happens at the door: a sector or geography scenario without an `Other` bucket is rejected
**before anything is computed**, so there is never a partial result built on an undeclared residual.

!!! warning "A zero shock is not neutrality — it is a prediction"

    Leaving a holding unshocked does not remove it from the scenario. It states that while equities fall 30%, that
    holding does **not move**. That is a claim about the world, and in a broad sell-off it is usually a generous one.

    The claim is at least **written down**: the scenario records, for every holding and every bucket, that a zero was
    applied because nothing was configured. The assumption is still an assumption, just not a hidden one.

On sector and geography you are **forced** to state the residual; on asset class you are not. So when you shock by
asset class, check whether anything came back as unconfigured.

---

## 🖥️ What the Result Shows {: #what-the-result-shows }

A hypothetical shock is offered on the **Risk** tab of the Dashboard and of a broker's page, as the second tool of
**What if…?**, and on the **Risk & Scenarios** tab of an asset's detail page, which mounts the same panel.

The [Correlation tab](../../../user/assets/correlation.md#what-if) of the Assets page does not offer it: a selection has no
weights to shock.

A scenario is one click. Each named scenario — *Global risk-off*, *Equity crash*, *Banking crisis*, *European Union
shock* — runs as soon as it is chosen, along the dimension it is written for.

- **Show the shock per bucket** opens its buckets, each with its shock in whole percent.
- Changing one sets the named scenario aside, since the buckets on screen then describe a different one.
- **Run scenario** runs the edited one.

The result reads:

- the total, $r_{shock}$, as *This scenario would move the scope by …*, with the amount it stands for;
- a table with **one row per bucket of the scenario**, not one per holding, worst first:

    | Column | What it holds |
    |---|---|
    | **Return** | The shock applied to the bucket |
    | **Contribution** | Each holding's weight times the part of its shock that this bucket supplied, summed over the holdings — the rows add up to the total |
    | **Effect** | A bar of that contribution, on one scale shared by every row |

- when a held bucket was left out of the scenario, a note naming it: *Not in this scenario, so shocked by 0*, with the total counting it as untouched;
- when not every holding could be classified, a note giving the share that could — see [When the Classification Is Missing](#when-the-classification-is-missing).

The dimension is the one the chosen named scenario is written for; there is no separate dimension selector. On a single asset the asset-class scenarios are not offered, since one asset has no class mix to shock. The holding-by-holding view, with the rule behind every applied shock, is the audit below, which the app does not display.

---

## 🔍 Reading the Audit {: #reading-the-audit }

The app does not draw the audit, but the analysis returns it with the result (the `bucket_audit` of each holding in
the API output): it is where a scenario stops being something you believe and becomes something you verify. The app
reads it only to build the per-bucket rows and to name the unconfigured buckets. Each audit line reports:

| Column | What it tells you |
|---|---|
| Exposure bucket | Which bucket of the chosen dimension this row is about |
| Exposure | How much of the holding sits in that bucket |
| Applied bucket | Which bucket's shock was actually used — often, but not always, the same one |
| Shock | The return applied |
| Contribution | That shock scaled by the exposure |
| Rule | **How** the applied bucket was chosen |

The last column is the one to read first: two holdings can show the same shock for entirely different reasons, and
only the rule tells them apart. Six rules exist, named as the API returns them. On the geography dimension they form a
cascade tried in order:

```mermaid
flowchart TD
    H["A holding's country exposure"] --> M{"Classification<br/>available?"}
    M -- "no" --> MO["missing_metadata_other:<br/>Other at 100%"]
    M -- "yes" --> C{"That country<br/>configured?"}
    C -- "yes" --> CO["country"]
    C -- "no" --> G{"A configured group<br/>contains it?"}
    G -- "yes, one" --> GG["geography_group"]
    G -- "yes, two or more" --> X["Refused: the conflict is reported"]
    G -- "no" --> O["other: the residual"]
```

| Rule | When a row carries it |
|---|---|
| `direct` | The holding's own bucket is one you configured — the ordinary case on asset class and sector |
| `country` | Geography, first step: you configured **that country** itself |
| `geography_group` | Geography, second step: not the country, but a **group that contains it**, such as a regional bucket |
| `other` | Geography, last step — and the sector equivalent: nothing above matched, so the mandatory residual applied |
| `missing_metadata_other` | The holding's classification was unavailable, so it was treated as `Other` at 100% |
| `unconfigured_zero` | Asset class only: the bucket was never configured, and zero was applied |

Reading down that list tells you how far from your intention a shock travelled before it landed:

- a `country` row is the scenario you wrote;
- an `other` row is the residual catching something you did not name;
- a `missing_metadata_other` row is a classification problem wearing the same clothes.

!!! info "Ambiguity is refused, not resolved"

    A country can belong to more than one group you configured: a holding in a country covered by two overlapping
    regional buckets has no single correct shock. Rather than picking one, the analysis **stops and reports the
    conflict**, naming the country and the groups that collided. Where the scenario is genuinely undetermined, the
    answer is not a value.

---

## 🏷️ When the Classification Is Missing {: #when-the-classification-is-missing }

Sector and geography shocks depend on knowing what each holding is exposed to. When that metadata is unavailable, the
holding is not dropped and not guessed at: it is treated as **`Other` at 100%** — which is why those two dimensions
require the `Other` bucket. The holding is flagged, so the fallback is visible where it happened.

!!! info "The coverage figure on this analytic is not about data density"

    Elsewhere in the section, coverage describes how densely a period was sampled — see
    [Data Quality](data-quality/index.md). A hypothetical shock reads no history, so here the coverage figure is the
    share of the scope classified from **real metadata** rather than falling back to `Other`.

    A low figure does not mean thin prices: it means much of the scenario landed on the residual bucket instead of the
    buckets you configured.

---

## 💡 Interpretation {: #interpretation }

The result is a single-period, linear statement: *if these movements happened, at once, to a portfolio composed as it is today, the impact would be this.*

Each word in that sentence is load-bearing.

- **Single period.** There is no path. The arithmetic gives an endpoint, not a sequence, so nothing about the journey to it can be read from the result — no drawdown along the way, no [recovery time](max-drawdown.md#recovery-time), no order of events.
- **Linear.** The impact is exactly the weighted sum of what you specified. There are no second-order effects, no feedback, no contagion from one bucket into another.
- **No correlations.** This is the sharpest difference from the rest of the section. [Correlation](correlation.md) and
  [Risk Contribution](risk-contribution.md) derive how holdings move together from history; a hypothetical shock does
  not consult it. If you configure technology falling and bonds flat, they do exactly that: the co-movements in the
  scenario are the ones **you** asserted.

The cash share is not shocked: it contributes nothing to the impact, so a portfolio holding cash sees the result
scaled down by the invested fraction alone. For cash that is a far smaller assumption than for an unconfigured holding
— but it is the same mechanism.

Used well, this is the tool for a question history cannot answer, because the scenario you want to test never
happened. Used carelessly, it yields any number at all: nothing in the arithmetic will tell you a scenario is
implausible.

---

## ⚠️ Limitations {: #limitations }

!!! warning "It cannot contradict you"

    Every other metric in this section is constrained by data. This one is constrained by your judgement alone: it
    computes the impact of an internally inconsistent scenario — correlated assets moving in opposite directions, or a
    shock far outside anything that has ever occurred — without any signal that something is off.

!!! warning "It says nothing about likelihood"

    The impact is conditional on the scenario happening exactly as specified. The analysis assigns no probability to
    that, and a larger impact from a more extreme scenario is not evidence that it is more likely. Comparing two shocks
    compares two assumptions, not two risks.

!!! warning "The composition is today's"

    Like [Historical Replay](historical-replay/index.md), the shock is applied to the portfolio as it stands now. It is a statement about current exposure, not about anything that was held before.

---

## 🔗 Related {: #related }

- ⏮️ **[Historical Replay](historical-replay/index.md)** — the same structure with a real episode instead of a chosen one
- 🧩 **[Risk Contribution](risk-contribution.md)** — which holdings carry the risk, derived from history rather than asserted
- 🔗 **[Correlation](correlation.md)** — the co-movements a hypothetical shock deliberately does not use
- 📉 **[Max Drawdown](max-drawdown.md)** — the path-aware view a single-period shock cannot produce
- 🧪 **[Data Quality](data-quality/index.md)** — what coverage means on the analytics that do read history
