# 🎯 Benchmark Selection

Every relative figure carries an invisible passenger: the thing it was measured against. "The portfolio beat the
market by three points" is a statement about the portfolio **and** whatever was called "the market". Change the second
term and the verdict changes with it, without a single position having moved.

This page is about that second term. The choice of comparison is not a display preference applied after the analysis:
it is part of the result.

---

## 🔢 What "Relative" Means {: #what-relative-means }

Given a primary return series $r_p$ and a comparison series $r_b$ observed on the same dates, LibreFolio derives the relative figures from the pair.

**Active return** is the difference between the two holding-period returns, each compounded over the shared window:

$$\text{Active} = \left[ \prod_{t=1}^{N} (1 + r_{p,t}) - 1 \right] - \left[ \prod_{t=1}^{N} (1 + r_{b,t}) - 1 \right]$$

It is a difference of compounded returns over the window actually shared by the two series — not an annualised
figure, and not a ratio.

**Beta** measures how strongly the primary series responded to the comparison one:

$$\beta = \frac{\mathrm{Cov}(r_p, r_b)}{\mathrm{Var}(r_b)}$$

The denominator is the key to the whole page: beta is the covariance **divided by the variance of the benchmark**.
Everything the benchmark does — or fails to do — propagates into the figure.

**Correlation** is computed with the same estimator as the [correlation matrix](correlation.md), and answers whether
the comparison is even relevant: a beta measured against something the portfolio does not track describes a
relationship that is not there.

---

## 💡 Interpretation {: #interpretation }

The three figures answer different questions and are meant to be read together.

| Figure | Question it answers |
|---|---|
| Active return | Did the portfolio end the shared window ahead of or behind the comparison? |
| Beta | How amplified was the portfolio's response to the comparison's movements? |
| Correlation | Was the comparison a meaningful reference at all? |

Correlation comes first in practice. Active return and beta remain arithmetically well-defined against a comparison
the portfolio ignores completely, and they are meaningless there: a low correlation says the benchmark was the wrong
question, not that the portfolio was the wrong answer.

### 🧭 Why the Choice Is Already Half the Verdict {: #why-the-choice-is-already-half-the-verdict }

A single global equity portfolio compared against a broad world index, a domestic index and a bond fund produces
three different active returns, three different betas and three different impressions — from the same positions over
the same dates. None of the three is a measurement error: the question was chosen when the benchmark was chosen.

The practical consequence is a comparability rule: **two relative figures can be compared with each other only if they
were measured against the same benchmark**. A beta is a property of a portfolio *and* a reference, so LibreFolio
records the comparison asset in the result's own metadata.

---

## 🧮 What Can Serve as a Benchmark {: #what-can-serve-as-a-benchmark }

The comparison is not free-form. The analysis takes a **real asset that exists in your data** as its reference,
identified explicitly, and three things follow from that.

**It must exist.** A comparison against an unknown asset is not silently dropped or replaced by a default: the analytic
returns no value, reporting invalid parameters and naming the asset that was requested.

**It must have a usable price history.** The benchmark's series is prepared exactly like the positions under analysis,
on the same shared calendar and in the same target currency. If no usable series can be built for it, the result is
unavailable rather than approximate.

- The benchmark picker lists the assets with a usable price history of their own over the analysis period and in the
  target currency; it lists the others apart, read-only, each with its reasons.
- A benchmark chosen earlier that does not pass this check stays chosen and shown, but nothing is measured against it.
- If the check cannot be made, nothing is locked.

**It must move.** Beta divides by the variance of the comparison series, so a reference that never moves has no
variance to divide by: beta and correlation come back undefined, each with an explicit warning rather than a number.

A flat reference — a constant, a hypothetical fixed rate of return — therefore cannot serve as a benchmark here. The
constraint is the arithmetic of the ratio, not a policy that could be waived.

!!! info "A benchmark is not a threshold"

    The comparison answers "compared to what?", not "is this good?". A portfolio that lags a rising benchmark and one
    that falls less than a collapsing benchmark both produce a figure; neither figure knows whether the investor should
    be satisfied. That judgement needs the objective, which lives outside the metric.

---

## 📏 The Shared Window {: #the-shared-window }

Two series rarely cover exactly the same dates, so the comparison is computed on the **intersection** of the two
calendars. On each shared date, each series contributes its returns since the previous shared date — for the first,
since the primary's previous date — compounded into one.

A benchmark quoted on days the primary skips — a crypto-asset at the weekend, beside a portfolio read on its
[observation days](data-quality/alignment.md#coverage) — keeps those moves.

On the portfolio's observation days a benchmark that is not quoted counts at its last price, with the exchange rate of the
day. So the days compared do not depend on what you sold later.

One day may be added at the end: the [last move](data-quality/alignment.md#coverage) of the portfolio's value after its last
observation day. The benchmark's last price counts there too, if it is at most 7 days old.

Three consequences are published with the result.

**A minimum applies.** Below 20 shared observations the comparison is not computed: the result comes back unavailable
with an insufficient-history reason carrying the number of shared observations found and the number required.

**Coverage is reported.** The result records what fraction of the primary series' own dates survived the
intersection — on how many of your dates the chosen reference had a return of its own.

!!! example "A benchmark launched halfway"

    Your portfolio has 250 return dates in the window. The chosen index, launched midway, has a return of its own on
    only the last 125 of them. The comparison runs on those 125 dates and reports a coverage of $125/250 = 50\%$: it
    does not silently compare half a period as if it were the whole.

**The annualisation factor is re-measured on the shared window.** The intersection is generally shorter and sparser
than the full analysis window, so any annualised quantity in the comparison is scaled by a factor measured on the
common sample — the logic of [Observed Annualization](observed-annualization.md), applied to the overlap.

---

## 📈 The Risk/Return Line {: #the-risk-return-line }

On the **Risk** tab of the Dashboard and of a broker's page, the level **Am I being paid for this risk?** draws a
chart of risk against return — annualised volatility across, average annual return up. It shows:

- one dot per holding, sized by its weight in the portfolio;
- one for the portfolio itself, as composed today and replayed over the window;
- one for the benchmark, drawn as a diamond;
- a straight dashed line.

The line starts on the vertical axis at the **risk-free rate the page uses** and runs **through the benchmark**. That
rate is the one of its Sharpe and Sortino figures: you set it in the rate field beside the benchmark picker, it is 0%
until you set it, and every risk page shares it.

In theory this is the Capital Market Line, which runs through the *market portfolio*; here the benchmark stands in for
the market:

$$R = R_f + \frac{R_b - R_f}{\sigma_b}\,\sigma$$

where:

- $\sigma$ is an annualised volatility, and $R$ the average annual return the line reaches at that volatility;
- $R_f$ is the risk-free rate the page uses;
- $R_b$ and $\sigma_b$ are the benchmark's average annual return — its mean return per period, scaled to a year — and its annualised volatility.

**Reading it.** The slope, $(R_b - R_f)/\sigma_b$, is the benchmark's [Sharpe ratio](sharpe-ratio.md): its average
return over the risk-free rate per unit of volatility.

A dot above the line was better paid for its risk than the
benchmark — a higher Sharpe ratio; a dot below it was paid less. Like every relative figure on this page, that is a
comparison with the reference, not a grade.

!!! example "Above or below the line"

    With a risk-free rate of 2% and a benchmark at 8% return for 16% volatility, the slope is
    $(8\% - 2\%)/16\% = 0.375$. At 12% volatility the line reaches $2\% + 0.375 \times 12\% = 6.5\%$: a holding
    with 7% average return at that volatility sits above it, one with 5% below.

**Choosing the benchmark for it.** Because the benchmark stands for "the market", a **broad global index** — a tracker
of a world equity index, for example — is the most meaningful stand-in.

A domestic index, a sector index or a bond fund
still draws a line, but turns it into a comparison with that narrower reference: see
[Why the Choice Is Already Half the Verdict](#why-the-choice-is-already-half-the-verdict).

**With no benchmark chosen** — or one that could not be measured over the window — the line runs through **your own
portfolio** instead. Above it then means better paid than the portfolio as a whole, and the slope is the portfolio's
Sharpe ratio.

**A benchmark you hold** is drawn once, not as two dots: it is your holding's own dot, at its weight, in the benchmark's
style, and the line runs through it.

**On the Assets page.** Its [Correlation tab](../../../user/assets/correlation/paid.md) compares a
selection of assets you put together, and draws the same line when a benchmark is chosen and measured over the window:
from the same risk-free rate field, through the benchmark's diamond.

A benchmark that is one of the selected assets is
drawn once, as that asset's own dot in the benchmark's style.

With no benchmark, or one that could not be measured, the Assets page draws no line: a selection has no weights, and
so no whole of its own to run a line through. The chart shows the trade-off and leaves the judgement to you.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="What did each of these pay for its risk? on the Correlation tab, with S&P 500 as the benchmark: the table opened by its tinted row, and the chart with the asset circles, the benchmark's diamond and the dashed line from the risk-free rate through it" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "Prices only"

    The returns on this chart come from price series alone: coupons and dividends are not included. A holding that
    pays out a large share of its return as income sits lower than its total return would place it — and when the
    benchmark does, the line tilts down with it.

---

## ⚠️ Limitations {: #limitations }

!!! warning "The benchmark is a choice, and the choice is not neutral"

    Both the beta and the sign of the active return depend on the reference, so a comparison chosen after seeing the
    results is not a measurement — it is a narrative. Decide what the portfolio is trying to track *before* asking how
    it performed against it.

!!! warning "Relative figures do not stack"

    Betas and active returns measured against different references belong to different scales. One asset's beta
    against a domestic index and another's against a world index are two unrelated numbers that happen to share a
    name.

!!! warning "The two sides are not always the same kind of return"

    The comparison asset always contributes the return of its own price series, while the primary side keeps the
    return basis of what is being analysed — an asset or a whole portfolio. The result records which basis was used on
    the primary side: check it before reading a small active return as meaningful.

!!! warning "A shared calendar hides what it discards"

    Only dates present in both series are compared. If the reference is missing during the turbulent stretch that
    matters most, the comparison sees that stretch as a single compounded step — or not at all, before the reference's
    first shared date. The coverage figure makes that loss visible: read it before reading the beta.

---

## 🔗 Related {: #related }

- 📈 **[Beta & Active Return](beta-active-return.md)** — the two figures this choice determines
- 🔗 **[Correlation](correlation.md)** — whether the chosen reference is relevant at all
- 📅 **[Observed Annualization](observed-annualization.md)** — why the factor is re-measured on the overlap
- 🧪 **[Data Quality](data-quality/index.md)** — what the shared calendar drops, and how it is reported
- 📐 **[Sharpe Ratio](sharpe-ratio.md)** — the slope of the risk/return line
