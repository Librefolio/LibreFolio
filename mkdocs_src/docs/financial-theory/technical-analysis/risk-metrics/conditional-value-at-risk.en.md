# 🌊 Conditional Value at Risk

Conditional Value at Risk takes over exactly where Value at Risk stops: it measures the average loss in the cases where the Value at Risk threshold was in fact breached.

[Value at Risk](value-at-risk/index.md) says **where the tail begins**. This says **how deep it goes**. That is the whole difference, and it is why this is the figure the section leads with.

---

## 🔢 Formula {: #formula }

At confidence level $c$, Conditional Value at Risk is the expected loss **given** that the loss exceeded the Value at Risk:

$$
CVaR_c = E\left[\, L \mid L \ge VaR_c \,\right]
$$

Empirically, it is the average of the losses in the tail beyond the threshold — the mean of the bad cases, rather than the boundary of the bad cases.

Because it averages a region instead of reading a point, it carries information the quantile cannot: two portfolios with the **same** Value at Risk can have very different Conditional Values at Risk, one exceeding the threshold by a little and the other by a great deal. Nothing about the first figure distinguishes them; this one does.

!!! tip "It also rewards diversification consistently"

    There is a second, more technical reason risk practice moved towards tail averages. A quantile can behave perversely when portfolios are combined: it is possible for the Value at Risk of a combined portfolio to exceed the sum of the Values at Risk of its parts, which would say that diversifying increased risk. An average over the tail does not have that defect, which makes it the better-behaved figure when risk is compared across compositions.

---

## 🔬 How the Tail Average Is Taken {: #how-the-tail-average-is-taken }

The tail rarely contains a whole number of observations. At 95% confidence over a few hundred periods, the boundary of the tail falls **between** two observed losses, and the observation sitting on that boundary belongs to the tail only in part.

The average therefore weights that boundary observation by the fraction of it that actually lies beyond the threshold, instead of counting every tail observation equally. Treating a partially-included observation as fully included pulls the average towards the boundary — that is, towards the least severe loss in the tail — and therefore reports a tail that is shallower than it is.

---

## 📐 The Coherent Estimator {: #the-correction }

The computation is the coherent estimator of Acerbi and Tasche (Rockafellar and Uryasev). With the $T$ losses sorted
worst first, $m = (1 - c) \cdot T$ and $k = \lfloor m \rfloor$:

$$
CVaR_c = \frac{1}{m} \left( \sum_{j=1}^{k} L_{(j)} + (m - k)\, L_{(k+1)} \right)
$$

the sum of the $k$ worst losses plus the fraction $m - k$ of the next one, divided by $m$.

!!! example "250 days at 95%"

    $m = 12.5$ and $k = 12$: the twelve worst losses count in full, the 13th counts for half, and the total is divided
    by 12.5.

!!! warning "A uniform average reads the tail as shallower"

    Counting the boundary observation whole gives every tail observation the same weight, and that observation is the
    smallest loss of the tail. Across 2,000 simulated series the uniform average came out lower than the coherent one
    in every single series, by about 0.27% of its value on average: it reports the average bad case as milder than the data say.

The gap between the two grows with the confidence level: the higher the level, the fewer observations lie in the tail,
so the single partially included one carries a larger share of the average. At 99% a handful of observations decide
the figure.

The [Value at Risk](value-at-risk/index.md) beside this figure is the observation at position $\lceil m \rceil$ — see
[Which Observation Is the VaR](value-at-risk/order-statistic.md#what-the-correction-changes). The two answer different
questions: this one how the tail is averaged, that one where the tail starts.

---

## 💡 Interpretation {: #interpretation }

Read this figure as *how bad it gets when it goes bad* — the average outcome across the worst cases in the window, not the worst of them.

- It is always at least as severe as the Value at Risk at the same level, because it averages values that are all beyond that threshold.
- The gap between the two is itself informative: a Conditional Value at Risk far above its Value at Risk describes a portfolio whose bad cases, when they arrive, are much worse than the threshold suggests.
- Like the quantile it extends, it reads the **distribution** and not the sequence: reshuffling the order of the observed returns leaves it unchanged. The path-dependent view belongs to [Max Drawdown](max-drawdown.md) and [Current Drawdown](current-drawdown.md), and a complete picture needs both.

---

## ⚠️ Limitations {: #limitations }

!!! warning "The tail is estimated from few observations"

    By definition, only a small fraction of the window lies beyond the threshold, and at 99% that fraction is very small. The figure is therefore the least stable of the distributional measures: it can shift noticeably as new observations arrive, and two adjacent windows can disagree more than their length difference suggests.

!!! warning "It is still bounded by the history it was given"

    Averaging the tail does not conjure losses the portfolio never experienced. If the window contains no severe episode, the tail it averages is a mild one — the measure will report honestly on a history that simply has not been tested. A [Historical Replay](historical-replay/index.md) or a [Hypothetical Shock](hypothetical-shock.md) is how a scenario outside the window enters the analysis.

!!! warning "It describes severity, not likelihood"

    The figure is conditional on the tail being reached. It says nothing about how probable that is beyond the confidence level that defined it, and nothing about when — bad periods cluster, and no distributional summary carries that.

---

## 🔗 Related {: #related }

- 📉 **[Value at Risk](value-at-risk/index.md)** — the threshold this figure averages beyond
- 📉 **[Max Drawdown](max-drawdown.md)** — the worst cumulative fall along the path
- 📊 **[Volatility](volatility.md)** — dispersion in both directions, rather than the loss tail alone
- ⚡ **[Hypothetical Shock](hypothetical-shock.md)** — a scenario the observed history never contained
- 🧪 **[Data Quality](data-quality/index.md)** — the window the tail was drawn from
