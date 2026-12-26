# 📊 Three-Pool Cash Model {: #three-pool-cash-model }

The Growth Chart splits the cash a portfolio holds by where it came from: capital the user put in, or returns the portfolio earned. Three pools track that provenance:

$$
\mathrm{Cash}(t) \approx \sum_b K_b(t) + \sum_b R_b(t)
$$

| Pool | Scope | Meaning |
|------|-------|---------|
| $K_b$ | Per-broker | External capital still in broker $b$ as cash |
| $R_b$ | Per-broker | Generated returns still in broker $b$ as cash |
| $W$ | Global | Returns that left the system (hidden, restorable on re-deposit) |

```mermaid
flowchart LR
    DEP["DEPOSIT"] -->|"W first"| R["R_b returns"]
    DEP -->|"the rest"| K["K_b capital"]
    INC["DIVIDEND, INTEREST,<br>exchange gain"] --> R
    R -->|"1st"| OUT["BUY, FEE, TAX"]
    K -->|"2nd"| OUT
    K -->|"1st"| WD["WITHDRAWAL"]
    R -->|"2nd"| WD
    WD -->|"returns part"| W["W withdrawn returns"]
    W -.->|"restored by the next deposit"| R
```

Spending takes the returns first and the capital last; a withdrawal does the opposite. Returns taken out are remembered in $W$, and the next deposit restores them first.

!!! info "Key properties"

    - $\mathrm{CapitalBaseline}$ is the historical sum of cash and in-kind capital flows; $\sum K_b$ is how much of today's cash is external capital. They diverge after a BUY or a SELL.
    - A BUY on broker $b_1$ only consumes $R_{b_1}$, never $R_{b_2}$. Cash does not teleport between brokers: only explicit transfers move pool balances.
    - A transfer or conversion with both legs in the scope moves $R$ and $K$ from source to destination without touching $W$. Any gap between the two legs — another currency, another day's rate, another ownership share — is a result.
    - A cash leg whose other leg is outside the scope, or that has lost its pair, moves the pools as a DEPOSIT or a WITHDRAWAL of its amount ([example E](#e-cash-from-outside-the-view)).
    - An exchange result on foreign cash goes to $R_b$; a loss larger than $R_b$ comes out of $K_b$, as a FEE does. $\mathrm{CapitalBaseline}$ does not move ([below](#exchange-result-on-foreign-cash)).
    - What a **short sale** brings in goes to $K_b$: it is owed until the units are bought back. The buy-back takes it out of $K_b$, and only what it gained or lost goes to $R_b$.

---

## 📐 Update Rules per Broker {: #6-three-pool-cash-model-per-broker-k_b-r_b-w }

*§6 of the [Portfolio Engine](index.md) model.*

$K$ and $R$ are maintained **per broker** $b$; $W$ is global, since what it holds has left the system entirely.

### 🔁 One transaction at a time, in date order {: #update-rules-per-transaction-on-broker-b-chronological }

| Icon & Type | Update Formulas | Logic & Description |
|:---:|---|---|
| ![](../../../../static/icons/transactions/deposit.png){: width="24" }<br>**DEPOSIT**<br>$D > 0$ | $r = \min(D,\, W)$<br>$R_b \mathrel{+}= r$<br>$W \mathrel{-}= r$<br>$K_b \mathrel{+}= D - r$ | Restores previously withdrawn returns from the global tracker $W$ first, then adds the remainder to capital $K_b$. |
| ![](../../../../static/icons/transactions/withdrawal.png){: width="24" }<br>**WITHDRAWAL**<br>$X > 0$ | $k = \min(X,\, K_b)$<br>$K_b \mathrel{-}= k$<br>$\rho = \min(X - k,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$W \mathrel{+}= \rho$ | Consumes capital $K_b$ first, then moves remaining returns $\rho$ to the global tracker $W$. |
| ![](../../../../static/icons/transactions/dividend.png){: width="24" } ![](../../../../static/icons/transactions/interest.png){: width="24" }<br>**DIVIDEND / INTEREST**<br>$I > 0$ | $R_b \mathrel{+}= I$ | Yields directly increase the returns pool $R_b$. |
| ![](../../../../static/icons/transactions/fee.png){: width="24" } ![](../../../../static/icons/transactions/tax.png){: width="24" }<br>**FEE / TAX**<br>$F > 0$ | $R_b \mathrel{-}= F$<br>$\text{if } R_b < 0\text{: } K_b \mathrel{+}= R_b,\; R_b = 0$ | Consumes returns $R_b$ first; if $R_b$ becomes negative, it drains from capital $K_b$. |
| ![](../../../../static/icons/transactions/buy.png){: width="24" }<br>**BUY**<br>$B > 0$ | $\rho = \min(B,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$K_b \mathrel{-}= (B - \rho)$ | Consumes returns $R_b$ first, then drains the rest from capital $K_b$. |
| ![](../../../../static/icons/transactions/sell.png){: width="24" }<br>**SELL** | $G = P - C$<br>$K_b \mathrel{+}= C$<br>$R_b \mathrel{+}= G$<br>$\text{if } R_b < 0\text{: } K_b \mathrel{+}= R_b, \quad R_b = 0$ | Cost basis $C = |q_s| \cdot w_{\text{pre}}$ returns to capital $K_b$; gain $G$ goes to returns $R_b$ (if $G < 0$, it behaves like a fee).<br><br>!!! warning "Critical ordering"<br><br>    $C$ must be computed **before** the WAC pool is reduced (full-sell would give $C = 0$ otherwise). |
| ![](../../../../static/icons/transactions/cash-transfer.png){: width="24" } ![](../../../../static/icons/transactions/fx-conversion.png){: width="24" }<br>**CASH TRANSFER / FX CONVERSION**<br>(Internal, $s \to d$, $X > 0$ leaves, $Y > 0$ arrives) | **Departure Leg ($s$):**<br>$\rho = \min(X,\, R_s)$<br>$R_s \mathrel{-}= \rho$<br>$\kappa = X - \rho$<br>$K_s \mathrel{-}= \kappa$<br><br>**Arrival Leg ($d$):**<br>$K_d \mathrel{+}= \kappa$<br>$R_d \mathrel{+}= \rho + (Y - X)$<br>$\text{if } R_d < 0\text{: } K_d \mathrel{+}= R_d,\; R_d = 0$ | The departure takes returns $R_s$ first, then capital $K_s$. The arrival brings back what the departure took from each pool. $X$ and $Y$ are in $C^*$ at the rate of each leg's own date, each weighted by its broker's ownership share, so they can differ: a conversion's spread against the reference rate, the rate move while the cash travels, two brokers owned at different shares. Neither leg is an external flow, so the capital baseline does not move and Total P&L already counts the gap $Y - X$: it is a **result**, booked like the [exchange result on cash at rest](#exchange-result-on-foreign-cash) — a gain to the returns, a loss out of the returns first and then of the capital, as a FEE. With $Y = X$: $K_d \mathrel{+}= \kappa$, $R_d \mathrel{+}= \rho$.<br>An FX CONVERSION has both legs at the same broker ($s = d$), in two currencies.<br>The global tracker $W$ is **never** touched (capital remains inside the system). |
| ![](../../../../static/icons/transactions/cash-transfer.png){: width="24" } ![](../../../../static/icons/transactions/fx-conversion.png){: width="24" }<br>**CASH TRANSFER / FX CONVERSION**<br>(External or orphan leg on $b$: $Y > 0$ arrives, or $X > 0$ leaves) | **Incoming ($Y$), as a DEPOSIT:**<br>$r = \min(Y,\, W)$<br>$R_b \mathrel{+}= r$<br>$W \mathrel{-}= r$<br>$K_b \mathrel{+}= Y - r$<br><br>**Outgoing ($X$), as a WITHDRAWAL:**<br>$k = \min(X,\, K_b)$<br>$K_b \mathrel{-}= k$<br>$\rho = \min(X - k,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$W \mathrel{+}= \rho$ | A leg whose other leg sits at a broker outside $S$, or that has lost its pair — the link cleared, or the paired row gone — is an external flow: the capital baseline counts it at its amount, like a deposit or a withdrawal. Its pools move as that deposit or withdrawal would: an arrival first restores withdrawn returns $W$ into $R_b$, the rest is capital $K_b$; a departure takes capital $K_b$ first, then returns $R_b$, which go to $W$. Unlike an internal pair, this leg **does** touch $W$, and it records or takes up no split. |

!!! example "A conversion with a spread, and two shares"

    With $C^* = \mathrm{EUR}$, a broker with $K = 1000$, $R = 300$ converts 650 EUR into 715 USD at a reference rate of 0.92 EUR per USD ($Y = 657.80$). Afterwards $K = 1000$ and $R = 307.80$: the capital still equals what was deposited, and the 7.80 spread is a result.

    Between brokers owned at different shares, $A$ at 100 % sending 400 to $B$ at 50 % gives $X = 400$, $Y = 200$: a loss of 200, out of the returns first.

Each departure records its split $(\rho, X)$ until its arrival takes it up, once.

- **Unknown departure.** An arrival with no recorded split, or with $X = 0$, goes entirely to $K_d$.
- **Same day.** When both legs fall on the same day, the arrival is applied after that day's other movements, whatever their transaction ids, so it always finds its departure's split.
- **Not internal.** A transfer or conversion whose other leg is outside $S$, or that has lost its pair, does not follow this rule: it moves the pools as a DEPOSIT or a WITHDRAWAL (the last row of the table).

!!! example "Cash from outside the view of $B$"

    In a view of broker $B$ alone, $650$ arriving from a broker $A$ outside the view makes an empty $B$ hold $K_B = 650$, $R_B = 0$. A $B$ holding $K_B = 100$, $R_B = 100$ ends at $K_B = 750$, $R_B = 100$.

    If that $B$ sends $150$ out of the view instead, it keeps $K_B = 0$, $R_B = 50$, and $W = 50$.

    The next inflow — a deposit or another leg from outside — restores those $50$ into $R_B$ first, and a later BUY spends $R_B$ first, as usual. In the view of $A$ and $B$ together the same pair is internal and follows the rule above.

If departure and arrival dates differ, the transfer is in-transit: subtracted from $s$ at departure day, added to $d$ at arrival day. Between those dates, $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$ by the in-transit amount — the reconciliation below reads that cash with the pools' current mix until the arrival brings back the departure's split.

### 💱 Exchange Result on Foreign Cash {: #exchange-result-on-foreign-cash }

Each cash movement enters the broker's cash, and its pools, at the rate of its own date; the balance held afterwards follows the rate ([§5](portfolio-aggregation.md#5-portfolio-aggregation)).

On every day $t$ on which the rate of a foreign currency held as cash in $S$ changes, its first known rate included, each broker $b$ holding foreign cash is revalued. This happens after that day's cash movements and before that day's transactions update the pools:

$$
\varepsilon_b(t) = \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t) - \mathrm{Cash}^{\text{replay}}_b(t)
$$

$$
\mathrm{Cash}^{\text{replay}}_b \mathrel{+}= \varepsilon_b, \qquad
R_b \mathrel{+}= \varepsilon_b, \qquad
\text{if } R_b < 0\text{: } K_b \mathrel{+}= R_b,\; R_b = 0
$$

$\mathrm{Cash}^{\text{replay}}_b(t)$ is the cash the replay carries for $b$: its value at the previous revaluation plus every later movement at the rate of its own date. A gain goes to the returns; a loss consumes them first and then the capital, exactly like a FEE.

The capital baseline does not move. An exchange result is a result, not a contribution, so it is in NAV, Total P&L, ROI, TWRR and MWRR, never in the deposited capital.

### 🧮 Aggregation for output

$$
\mathrm{CashFromCapital}(t) = \sum_{b \in S} K_b(t)
$$

$$
\mathrm{CashFromReturns}(t) = \sum_{b \in S} R_b(t)
$$

### ⚖️ Reconciliation invariant

$$
\mathrm{Cash}_{\text{like}}(t) \approx \sum_{b \in S} K_b(t) + \sum_{b \in S} R_b(t)
$$

Both pools are first clamped at zero per broker. If the pools are not empty and the drift still exceeds $0.01$, the **summed** pools are scaled to $\mathrm{Cash}_{\text{like}}$, the cash plus the cash in transit — an aggregate scaling, not a per-broker one, each result floored at zero:

$$
\mathrm{CashFromCapital}(t) = \sum_{b \in S} K_b(t) \cdot \frac{\mathrm{Cash}_{\text{like}}(t)}{\sum_{b \in S} K_b(t) + \sum_{b \in S} R_b(t)}, \qquad
\mathrm{CashFromReturns}(t) = \mathrm{Cash}_{\text{like}}(t) - \mathrm{CashFromCapital}(t)
$$

Otherwise $\mathrm{CashFromCapital}(t) = \min\bigl(\sum_b K_b(t),\, \mathrm{Cash}_{\text{like}}(t)\bigr)$ and $\mathrm{CashFromReturns}$ is the rest, floored at zero. The exchange results on cash at rest are booked into the pools (above); the scaling absorbs two drifts:

- **Cash in transit.** The departure has left the pools, while $\mathrm{Cash}_{\text{like}}$ still counts the cash in transit, and the move of its exchange rate while it travels. So $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$, and until the arrival the scale reads that cash with the pools' current mix.
- **Negative cash (overdraft).** Both pools are clamped at zero per broker, so a broker whose cash goes below zero leaves pools that no longer sum to its cash — also on the following days, since the clamped values are kept.

!!! example "650 in transit"

    A broker with $K = 1000$, $R = 300$ sends $650$ in $C^*$ to an empty broker of $S$. It keeps $K = 650$, $R = 0$; the scale is $1300 / 650 = 2$, so during the transit $\mathrm{CashFromCapital} = 1300$ and $\mathrm{CashFromReturns} = 0$. On arrival the split comes back: $1000$ and $300$.

---

## 📝 Worked Examples

### 🧾 A — Deposit → Buy → Sell in Gain

| Step | Tx | $K$ | $R$ | Cash |
|------|----|-----|-----|------|
| 1 | DEPOSIT €1,000 | 1,000 | 0 | 1,000 |
| 2 | BUY €1,000 | 0 | 0 | 0 |
| 3 | SELL P=€1,200, C=€1,000 | 1,000 | 200 | 1,200 |

TotalPnL = 1,200 − 1,000 = **+€200** ✓

### 💸 B — Dividend then Withdrawal

| Step | Tx | $K$ | $R$ | $W$ | Cash |
|------|----|-----|-----|-----|------|
| 1 | DEPOSIT €1,000 | 1,000 | 0 | 0 | 1,000 |
| 2 | DIVIDEND €50 | 1,000 | 50 | 0 | 1,050 |
| 3 | WITHDRAWAL €100 (K first) | 900 | 50 | 0 | 950 |
| 4 | WITHDRAWAL €950 (K=900→0, R=50→0, W+=50) | 0 | 0 | 50 | 0 |
| 5 | RE-DEPOSIT €30 (restore min(30,W=50)=30) | 0 | 30 | 20 | 30 |

After step 5: Cash=30, K=0, R=30 ✓ (returns restored from W)

### 🧪 C — Selling Everything {: #c-full-sell-regression }

| Step | Tx | $K$ | $R$ | Cash |
|------|----|-----|-----|------|
| 1 | DEPOSIT €1,000, BUY 1@€1,000 | 0 | 0 | 0 |
| 2 | SELL 1@€1,005 (C=1000, G=5) | 1,000 | 5 | 1,005 |

Capital correctly returns to $K$; only €5 gain to $R$. **Not** all €1,005 to $R$.

### 💱 D — Dollars Held While the Rate Moves

One broker, report currency EUR, rates in EUR per USD; $\varepsilon$ is the [exchange result on cash](#exchange-result-on-foreign-cash).

| Step | Event | $\varepsilon$ | $K$ | $R$ | Cash | TotalPnL |
|------|-------|---------------|-----|-----|------|----------|
| 1 | DEPOSIT 1,000 USD at 0.90 | — | 900 | 0 | 900 | 0 |
| 2 | Rate rises to 0.95 | +50 | 900 | 50 | 950 | +50 |
| 3 | Rate falls to 0.85 ($R$ = 50 − 100, $K$ absorbs −50) | −100 | 850 | 0 | 850 | −50 |
| 4 | BUY for 1,000 USD at 0.85 (€850) | — | 0 | 0 | 0 | MV − 900 |

The CapitalBaseline stays €900 throughout: the exchange results are profit and loss, not capital. After step 4, TotalPnL is the security's market value MV less the €900 deposited — −50 on the purchase day if MV equals the €850 paid.

### 🔀 E — Cash From Outside the View {: #e-cash-from-outside-the-view }

The view of broker $B$ alone; broker $A$ is outside it, so each cash transfer between them is an external flow of the view, as in [Filtered Views](deposited-capital/filtered-views.md#filtered-views).

| Step | Tx at $B$ | $K$ | $R$ | $W$ | Cash |
|------|-----------|-----|-----|-----|------|
| 1 | DEPOSIT €100, INTEREST €100 | 100 | 100 | 0 | 200 |
| 2 | CASH\_TRANSFER €150 to $A$, as a WITHDRAWAL (K=100→0, R=100→50, W+=50) | 0 | 50 | 50 | 50 |
| 3 | CASH\_TRANSFER €100 from $A$, as a DEPOSIT (restore min(100,W=50)=50, the other 50 to K) | 50 | 100 | 0 | 150 |
| 4 | BUY €100 (R first) | 50 | 0 | 0 | 50 |

The purchase of step 4 is all reinvested returns, none of it new capital. The same holds for a transfer leg that has lost its pair, in every view. In the view of $A$ and $B$ together, both transfers are internal pairs instead and move the pools from one broker to the other, without touching $W$.

---

## ⚙️ Implementation

The 3-pool model runs in a **single per-transaction loop** (event-driven, not daily-delta):

1. Take the transaction's step of its position's average-cost pool, computed before the replay — for a SELL, the cost it removes ($C$ = pre-sale WAC × quantity sold, at historical rates)
2. Update K/R/W per transaction type rules, with that $C$ for a SELL

The ROI/TWRR/MWRR input series is derived from day-over-day changes in `cumulative_external_cash_flow`, the capital baseline. It is not derived from the cash-only `external_cash_flow` field.

