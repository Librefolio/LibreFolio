# 💸 Deposited Capital and Total PnL {: #deposited-capital-total-pnl-and-cash-pools }

## 💡 Concept Overview

**Capital Baseline** = cumulative economic capital contributed since inception:

$$
\mathrm{CapitalBaseline}(t)=
\sum_{\tau \leq t}\mathrm{ExternalCashFlow}(\tau)
+ \sum_{\tau \leq t}\mathrm{InKindCapital}(\tau)
$$

**Total PnL** = all value generated above external contributions:

$$
\boxed{\mathrm{TotalPnL}(t) = \mathrm{NAV}(t) - \mathrm{CapitalBaseline}(t)}
$$

<div class="screenshot-container chart-crop-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="Growth Chart — Absolute Mode: the Purchase Cost, Returns and Capital areas, the Net Asset Value line and the dashed Deposited Capital line">
</div>

On the Growth Chart the dashed line is the capital baseline: the gap between it and the Net Asset Value line is the Total PnL of that day.

`InKindCapital` covers the securities that enter or leave the scope without cash:

- incoming ADJUSTMENT rows carrying a cost basis (`cost_basis_override`, not linked to a split), **at cost**: the cost they add to the position; an outgoing row never counts: it has no value ([Outgoing Adjustments](outgoing-adjustments.md#outgoing-adjustments));
- TRANSFER legs whose other leg is not in the scope — it sits at a broker outside the view, is missing, or was never linked — **at market value** on their own date: $+$ for securities received, $-$ for securities sent (details below).

These rows move value without cash: they are capital, not profit or loss. An outgoing ADJUSTMENT is not capital: it realizes the average cost its position gives up as a loss.

??? info "A TRANSFER leg whose security has no market price"

    - **Cost as an estimate.** A received leg with a cost basis, for a security with no quote and no other operation on or before its date, gives the security its price: its own cost, as an [estimate](../price-resolution.md#transfer-cost-estimate). On its date its market value is that cost, so the leg is neutral.
    - **No price at all.** A security with no quote, no BUY or SELL and no such estimate on or before that date counts **at cost**: the cost a received leg adds, or the average cost a sent leg removes. An unknown cost counts as zero, as in the position's own cost.
    - **Complete or partial cost.** While the position's cost is complete, the NAV values the holding at that same cost and the leg is neutral. With part of the cost unknown, the holding has no value in the NAV, yet the leg still moves its known cost, so nothing is left in the capital once the units are gone.
    - **No exchange rate.** Nothing counts if the security has a price but cannot be valued that day because the exchange rate is missing.

---

## 🎯 What Counts

| Transaction | Effect on capital baseline |
|------------|-----------------|
| DEPOSIT / WITHDRAWAL (unlinked) | ✅ Yes |
| CASH\_TRANSFER / FX\_CONVERSION whose other leg is outside the view, missing, or never linked (orphan) | ✅ Yes, at its amount, like a deposit or a withdrawal |
| CASH\_TRANSFER / FX\_CONVERSION / TRANSFER with both legs in the view (internal pair) | ❌ No. Per broker, a pair across two brokers moves capital from the sender to the receiver on the arrival day, summing to zero ([Internal Transfers](broker-lines.md#internal-transfers-broker-lines)) |
| TRANSFER of securities whose other leg is outside the view, missing, or never linked (orphan) | ✅ Yes, in-kind capital at market value on its date, or at cost for a security with no price at all |
| Incoming ADJUSTMENT with `cost_basis_override`, not split-linked | ✅ Yes, in-kind capital at cost |
| Outgoing ADJUSTMENT | ❌ No: it has no value, and realizes the cost of its units as a loss ([Outgoing Adjustments](outgoing-adjustments.md#outgoing-adjustments)) |
| SPLIT-linked ADJUSTMENT | ❌ No, quantity rescale only |
| BUY, SELL, DIVIDEND, INTEREST, FEE, TAX | ❌ No |
| Exchange-rate move on cash held in another currency (no transaction) | ❌ No: a result, part of TotalPnL; the capital flows (deposits, withdrawals, orphan cash legs) entered the baseline at the rate of their own dates |

---

## 🔗 Related

- 📤 [Outgoing Adjustments](outgoing-adjustments.md) — units that leave with no value
- 🔀 [Transfers in the Broker Lines](broker-lines.md) — one capital and one PnL per broker
- 🔍 [Filtered Views](filtered-views.md) — a transfer leg whose other leg is outside the selected brokers
- 📊 [Three-Pool Cash Model](../cash-pools.md) — how much of the cash is capital, how much returns
- 💼 [NAV](../nav.md) — the other term in Total PnL
- 📊 [Period PnL](../period-pnl/index.md) — windowed version
- ⚙️ [Portfolio Engine](../index.md) — full mathematical model
- 📈 [Performance Metrics Overview](../../index.md) — all performance metrics at a glance
