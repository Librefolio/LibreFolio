# ⏱️ TWRR (Time-Weighted Rate of Return)

## 💡 What is it?
TWRR measures the **"pure" performance** of your chosen assets and strategy (The Market), completely ignoring the timing and size of your deposits or withdrawals. 

LibreFolio detects external sub-period breaks from capital-baseline deltas. This includes priced in-kind ADJUSTMENT/TRANSFER capital, so seeded assets are treated as investor capital entering the portfolio, not as market return. An outgoing ADJUSTMENT has no value and is no flow ([Deposited Capital — Outgoing Adjustments](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)): the value of its units leaves the NAV, and the day's return reads it as a loss.

It is the standard metric used by mutual funds and ETFs because fund managers have no control over when clients deposit or withdraw capital; they must be evaluated solely on the returns of the underlying investments.

---

## 🧩 What is a Sub-Period?
To isolate asset performance from cash flow timing, TWRR breaks the evaluation timeline into smaller intervals called **sub-periods**. 

A **sub-period** is a continuous interval of time between two consecutive external cash flows (deposits or withdrawals). 

By definition:
* A new sub-period begins immediately after any external cash flow.
* During any given sub-period, **no external capital is added or removed** from the portfolio.
* Consequently, any changes in the portfolio's value during a sub-period are driven entirely by asset performance (price fluctuations, dividends, interest).

---

## 🧮 How it works
TWRR calculates the rate of return for each sub-period individually and then links (multiplies) them together.

$$
R_{\text{TWRR}} = \prod_{i=1}^{n} (1 + r_i) - 1 = (1 + r_1) \times (1 + r_2) \times \dots \times (1 + r_n) - 1
$$

**Variable Descriptions:**

* $r_i$ = The rate of return of sub-period $i$.
* $n$ = The total number of sub-periods.

---

## 🛒 A Day With New Money and a Purchase {: #new-money-day }

LibreFolio knows one value per day, at the close. When you deposit and buy on the same day, the price can move between
your purchase and the close. That move belongs to all the money at stake after the purchase, the new money included.

So the day is cut in two at the purchase, and the two returns are multiplied:

$$
r = \left(1 + \frac{V_1 - F - G - V_0}{V_0}\right) \times \frac{V_1}{V_1 - G} - 1
$$

* $V_0$, $V_1$ = the portfolio's value at yesterday's and today's close.
* $F$ = the day's net deposit.
* $G$ = what the day's purchases gained from the price you paid to the close, minus the day's costs: fees and
  taxes linked to those purchases, to a deposit or to nothing, and what a currency conversion lost against the day's rate.

!!! example "A large deposit beside a small balance"

    You hold 50 € in cash. Today you deposit 5,000 €, buy 50 shares at 100 €, and they close at 98 €: a loss of 100 €
    on 5,050 €. Then $V_1 = 4,950$, $G = -100$, and the day's return is $4,950 / 5,050 - 1 = -1.98\%$. Dividing the loss
    by the 50 € of the day before would give −200 %.

On a day without a net deposit, or whose purchases gained nothing by the close, $r$ is the plain
$(V_1 - F - V_0) / V_0$.

??? info "What one value per day cannot tell"

    - **Which money paid.** With a deposit and a purchase on the same day, the rule reads the purchase as made after the
      deposit, even if older cash paid for it.
    - **The path of the day.** What you already held is measured from close to close, before the purchase is counted. If
      you buy more of a share at yesterday's price and it closes 2 % down, the drop counts in both halves.
    - **An old cost.** A fee with no [link](../../../../user/transactions/linked-charges/index.md) counts on all the money,
      even when it was the old money's. You hold 1,000 €, deposit 10,000 € and pay a 10 € custody fee: the day reads
      −0.09 %. Without the deposit it reads −1 %.
    - **A cost linked to a sale or a dividend** counts with it, on the money that was there before the deposit.

### 🌱 A Day That Starts From Zero {: #zero-start-day }

The first day of a portfolio, or the day you fill an emptied one, has no «before». Only the second half counts:

$$
r = \frac{V_1}{V_1 - G} - 1
$$

!!! example "The first day"

    You deposit 5,000 € and buy 50 shares at 100 €; they close at 98 €. The day's return is $4,900 / 5,000 - 1 = -2\%$,
    and the TWRR line starts there, not at 0.

A day that starts below zero, a portfolio in debt, returns 0: a percentage of a debt has no meaning.

---

??? note "Example of Unfolding TWRR"

    ### 🧾 1. The Scenario

    * **Day 0:** You start your portfolio with an initial deposit of **€1,000**.
    * **Day 10:** The market goes up. Your portfolio is now worth **€1,100**. On this same day, you deposit another **€500** cash.
    * **Day 20:** The market drops. Your portfolio ends at a final value of **€1,440**.
    
    ### 🧩 2. Breaking Down the Sub-Periods
    The timeline is split into two sub-periods because of the cash flow on Day 10:
    
    **Sub-Period 1 (Day 0 to Day 10):**

    * Start Value (\(V_{\text{start}}\)): **€1,000**
    * End Value (\(V_{\text{end}}\) before cash flow): **€1,100**
    * Sub-Period Return (\(r_1\)):

    \[
    r_1 = \frac{V_{\text{end}}}{V_{\text{start}}} - 1 = \frac{1,100}{1,000} - 1 = +10\%
    \]
    
    **Sub-Period 2 (Day 10 to Day 20):**

    * Start Value (\(V_{\text{start}}\) after cash flow): €1,100 + €500 deposit = **€1,600**
    * End Value (\(V_{\text{end}}\)): **€1,440**
    * Sub-Period Return (\(r_2\)):

    \[
    r_2 = \frac{V_{\text{end}}}{V_{\text{start}}} - 1 = \frac{1,440}{1,600} - 1 = -10\%
    \]
    
    ### 🧮 3. Unfolding the TWRR Calculation
    We link the returns of the sub-periods together:
    
    \[
    \begin{aligned}
    R_{\text{TWRR}} &= (1 + r_1) \times (1 + r_2) - 1 \\
    &= (1 + 0.10) \times (1 - 0.10) - 1 \\
    &= 1.10 \times 0.90 - 1 \\
    &= 0.99 - 1 \\
    &= -1\%
    \end{aligned}
    \]
    
    The assets you picked went up 10% and then down 10%, resulting in a net asset-level return of **-1%**.
    
    ### ⚖️ 4. TWRR vs. Simple ROI
    Let's calculate the **Simple ROI** for the exact same scenario to see the contrast:

    * Total net cash invested = €1,000 + €500 = **€1,500**
    * Final portfolio value = **€1,440**
    * Simple ROI:

    \[
    ROI = \frac{1,440 - 1,500}{1,500} = -4\%
    \]
    
    **Why are they different?**

    * **Simple ROI (-4%)** shows your actual, raw wallet performance. It is dragged down because you deposited €500 right before a -10% drop, making your loss heavier in absolute terms.
    * **TWRR (-1%)** isolates the asset's strategy performance. It shows what would have happened if you had just invested a single sum at the beginning and never touched it again.

---

## 🎯 When to use it
* To judge the quality of the **assets and strategy you chose**, independent of your personal savings rate or timing.
* To compare your portfolio performance directly against external benchmarks (like the S&P 500 or an index ETF).

---

## 🚫 When No TWRR Is Shown {: #when-no-twrr }

The KPI card and the TWRR line of the Dashboard chart follow the same rule: the card is the line's last point. A day has
no TWRR in five cases:

- **Your debts exceed what you hold**: the portfolio is worth less than zero, and a percentage of a debt has no meaning.
- **Everything was lost**: nothing is left to compound the next returns on.
- **The portfolio has been empty since the period opened**: nothing has made a return yet.
- **The period holds no deposit or withdrawal**: for example, it starts after your last one.
- **The value is not known**: an asset has neither a price nor a cost, and the rest is worth nothing.

On such a day the card shows `—` and the line has a gap. The [Timing Effect](timing-effect.md), which needs the TWRR, shows
`—` too. The line resumes when the value is above zero again.

!!! example "A day without a price"

    Your 1,000 € are all in one fund. It is replaced by a new one, which has no price for a day, then is worth 1,050 €. That
    day reads `—`, and the next one +5 %. Money you put in or take out on such a day counts on the next day with a value.

### 🏁 A Portfolio You Emptied {: #emptied }

When you sell everything and withdraw the cash, the money you took out says what the last day made. So that day has its
return, and the card and the line stay at that number until you deposit again. The days at zero add no gain and no loss.

!!! example "Sold below the last price"

    A year starts with a portfolio worth 1,000 €. In November it is worth 1,050 €; you sell everything for 980 € and
    withdraw it. The TWRR of the year is −2 %, and it is still −2 % in December.

The first point of the line is always 0, the point every return of the period starts from, unless the period opens on a
[day that starts from zero](#zero-start-day).

---

!!! tip "Analyzing the Performance Difference"

    To understand how your personal cash flows caused your actual returns to deviate from the pure strategy return (TWRR), refer to the [Timing Effect](timing-effect.md) page.
