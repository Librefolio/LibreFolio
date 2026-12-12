# 🔍 Filtered Views

In a view with only some brokers, a TRANSFER leg whose other leg is outside $S$ — or missing, or never linked — cannot form an internal pair.

- **Securities.** The leg is in-kind capital at market value on its own date, at that broker's share: $+\mathrm{MV}$ for securities received, $-\mathrm{MV}$ for securities sent. A security with no price at all counts at cost, as in [Special Cases](broker-lines.md#special-cases); one that cannot be valued that day counts nothing.
- **Capital, not result.** Unlike an internal flow, the leg moves the view's CapitalBaseline, so the view's TotalPnL, ROI, TWRR and MWRR treat it as capital, like an in-kind ADJUSTMENT.
- **Cash.** A CASH\_TRANSFER or FX\_CONVERSION leg in the same position is external cash at its amount, like a deposit or a withdrawal. It moves the [cash pools](../cash-pools.md#three-pool-cash-model) as that deposit or withdrawal would, so the split of the view's cash, and the funding of its later purchases, follow it.

When the broker holding the other leg is deleted, the remaining leg becomes what a split of the pair leaves. Securities become an ADJUSTMENT.

- A received leg is in-kind capital at cost when it carries a cost basis ([What Counts](index.md#what-counts)).
- A sent leg is an outgoing ADJUSTMENT without a value, which realizes the cost of its units as a loss ([Outgoing Adjustments](outgoing-adjustments.md#outgoing-adjustments)).
- Cash becomes a DEPOSIT or a WITHDRAWAL.

The converted rows follow the same rules in every view, the full one included.

??? info "Data from an earlier version"

    A broker deleted by an earlier version could leave the other leg of a pair without its partner. LibreFolio converts such a leg at startup, the same way as a deletion does today.

Comparing a broker's own view with the combined view:

- **The receiver alone matches its combined line.** In $B$'s own view the received securities are capital at their market value on $t_{arr}$, which is the $X$ of the combined view.
    - This holds with equal shares and a price that both views can see: a price that comes only from trades at $A$ is not visible in $B$'s own view.
- **The sender alone loses the moves in transit.** In $A$'s own view its capital drops on the departure day by $s_A \cdot V(t_{dep})$, while in the combined view the value stays with $A$ until it arrives.

Writing $\mathrm{PnL}_A^{(S)}$ for $A$'s line in the view of scope $S$, from the departure day on:

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$

---

## 🔗 Related

- 🔀 [Transfers in the Broker Lines](broker-lines.md) — a transfer between two selected brokers moves capital, not profit
- 💸 [Deposited Capital and Total PnL](index.md) — what counts as capital
- 📊 [Three-Pool Cash Model](../cash-pools.md) — where external cash goes
