# 📊 Compound Growth

A compound growth benchmark represents **compound interest** — the value grows exponentially, meaning returns are reinvested.

---

## 💡 Financial Meaning

This is the natural growth model for most financial assets and the standard assumption in discounted cash flow (DCF) analysis. Compound growth produces an exponential curve that accelerates over time — the foundation of long-term wealth building.

---

## 🔢 Mathematical Formula

$$
y(t) = y_0 \cdot (1 + o) \cdot (1 + r)^t
$$

where:

- $y_0$ is the starting value (the first point of the base series shown on the chart),
- $o$ is the **Offset**, as a decimal (e.g. 0.05 for 5%): a vertical shift expressed as a fraction of $y_0$, applied once to the starting value,
- $r$ is the annual growth rate (decimal),
- $t$ is time in years from the first point, with one year counted as 365 calendar days (Actual/365 Fixed).

With $o = 0$ this is the **compound interest** formula $A = P(1 + r)^t$ with annual compounding. The generalised formula with $n$ compounding periods per year is:

$$
A = P \cdot \left(1 + \frac{r}{n}\right)^{n \cdot t}
$$

The Compound Growth benchmark has no compounding-frequency option: it uses the annual form $y_0(1+o)(1+r)^t$ above, stepped day by day (see below), so its only parameters are the annual rate and the offset.

When $n \to \infty$ (continuous compounding):

$$
A = P \cdot e^{r \cdot t}
$$

---

## 🔄 Iterative Computation (Daily Stepping)

In LibreFolio the compound curve is computed **iteratively**: each point is the previous value multiplied by the daily factor, raised to the number of days since the previous point:

$$
\text{dailyFactor} = (1 + r)^{1/365}
$$

The first point is $y_0(1+o)$ (the offset is applied once, to the start). Then, for each successive data point, with $\Delta d_i$ the calendar days since the previous point (1 on consecutive days, more across weekends and holidays):

$$
y_{i+1} = y_i \cdot \text{dailyFactor}^{\,\Delta d_i}
$$

The factor is computed once and each point is chained on the previous one. This is mathematically equivalent to the closed-form $y_0(1+o)(1+r)^t$, and it follows the same principle as banks accruing daily compound interest. Because dates can have gaps, each point still costs one power call, with the day gap as exponent.

!!! tip "Rule of 72"

    A quick mental shortcut: an investment growing at $r$% per year will approximately
    double in $72 / r$ years. At 7% → ~10.3 years.

---

## ⚙️ Parameters

| Parameter | Key | Default | Description |
|---|---|---|---|
| Annual Rate | `annualRate` | 8 | Compound growth rate in percent per year. |
| Offset | `offset` | 0 | Vertical shift as % of base value. |

---

## 🔍 Interpretation

The curve is straight on a **logarithmic** scale — this is the telltale sign of exponential growth. Overlaying a compound benchmark on a log-scale chart is the cleanest way to judge whether an asset is growing faster or slower than a target rate.

:material-link: [Compound Interest on Wikipedia](https://en.wikipedia.org/wiki/Compound_interest){ target="_blank" }


