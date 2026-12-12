# 🧮 The Drift Is an Estimate {: #the-drift-is-an-estimate }

Whatever the mode, the centre of the cone rests on the window's average growth: the bootstrap draws every row with the
same probability, the normal curve sets its drift from the same mean. That average is a sample estimate, with a
standard error of its own.

The cone does not contain that error: it is the spread of the paths *given* the drift. So beside the result, a line
states how far that error alone moves the median.

---

## 📐 The 95% Factor {: #the-95-factor }

With $\hat{\sigma}$ the standard deviation of the portfolio's log return per observation over the $n$ observations the
simulation reads — cash counted at its weight, earning nothing — and $H$ the horizon in steps, the 95% factor is

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

The median $M$ of the last day is given the range $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$: *The drift
comes from … observations: that alone puts this median between … and ….*

When $\varphi$ exceeds the spread of the cone itself, $(1 + P_{95})/(1 + P_{5})$, the line becomes an amber warning:
the uncertainty about the drift alone is then wider than the band the simulation drew.

!!! example "One year of history, one year ahead"

    A portfolio moves $\hat{\sigma} = 1\%$ per observation; the simulation reads $n = 252$ observations and projects
    $H = 252$ steps. The exponent is $1.96 \times 252 \times 0.01 / \sqrt{252} \approx 0.311$, so $\varphi \approx 1.365$.

    With a median of +8.0%, the drift alone puts it between $1.08 / 1.365 - 1 \approx -20.9\%$ and
    $1.08 \times 1.365 - 1 \approx +47.4\%$. Four years of history ($n = 1\,008$) halve the exponent: $\varphi \approx 1.168$.

The exponent grows with $H$ and shrinks only with $\sqrt{n}$: doubling the horizon doubles it, while halving it takes
four times as much history. That is the [ratio between horizon and history](index.md#horizon-against-history), written
as a number.
