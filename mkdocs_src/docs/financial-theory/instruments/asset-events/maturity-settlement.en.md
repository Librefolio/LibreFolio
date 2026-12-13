# 🏁 Maturity Settlement

A **maturity settlement** event marks the end of a fixed-term financial instrument — the issuer returns the principal (face value) to the investor, and no further price calculations occur.

---

## 📖 Definition

Maturity is the date on which a debt instrument (bond, note, certificate of deposit, term loan) reaches its contractual end. On this date:

1. The **principal** (face value / par value) is returned to the investor
2. Any **final interest payment** is made (if applicable)
3. The instrument **ceases to exist** — no further pricing or trading

### Instruments with Maturity Dates

| Instrument | Typical Maturity | Settlement |
|------------|-----------------|------------|
| **Treasury Bills** | 4 weeks – 1 year | Par value at maturity |
| **Government Bonds** | 2 – 30 years | Par value + final coupon |
| **Corporate Bonds** | 1 – 30 years | Par value + final coupon |
| **Certificates of Deposit** | 1 month – 5 years | Principal + accrued interest |
| **Term Deposits** | 1 month – 5 years | Principal + interest |
| **P2P Loans** | 1 – 5 years | Remaining principal |

---

## 📉 Impact on Market Price

As a bond approaches maturity, its market price converges toward the **face value** (par), regardless of whether it was trading at a premium or discount:

$$
\lim_{d \to \text{maturity}} P(d) = \text{Face Value}
$$

This phenomenon is called **pull to par**:

- **Premium bonds** (price > par): Price gradually decreases toward par
- **Discount bonds** (price < par): Price gradually increases toward par

!!! example "Example: Government Bond Maturity"

    A 10-year government bond with face value €1,000 and 3% annual coupon:

    - **At issuance** (2015): Price = €1,000 (par)
    - **Mid-life** (2020): Price = €1,050 (premium, because market rates dropped)
    - **Near maturity** (2024): Price = €1,005 (converging to par)
    - **At maturity** (2025-01-15): Investor receives:
        - €1,000 (face value return)
        - €30 (final annual coupon)
        - Total: €1,030

!!! example "Example: Zero-Coupon Bond"

    A zero-coupon bond with face value $1,000 purchased at $850:

    - **At purchase**: Price = $850 (discount)
    - **At maturity**: Investor receives $1,000
    - **Implied return**: $150 ($1,000 − $850)
    - No interim interest payments — all return comes from the maturity settlement

---

## 📊 After Maturity

Once a maturity settlement event is recorded in LibreFolio:

- The asset's **price series ends** at the maturity date
- The settlement amount represents the **final data point**
- The asset can remain in the system for historical analysis but won't receive new price data

!!! note "Exception: late interest after maturity"

    Assets priced by the **Scheduled Investment** provider can be configured with
    **Late Interest**: after the last scheduled period ends, a configurable grace
    period (in days) applies first, then a penalty rate keeps accruing beyond
    maturity. In that case the price series does not stop at maturity. The
    series ends only if the late-interest configuration has **generate interest**
    on: the provider then adds a `MATURITY_SETTLEMENT` on the last late
    maturation date and the series stops after it. Without it, accrual never
    ends — see [Scheduled Investment provider](../../../user/assets/providers/scheduled-investment.md#late-interest).

---

## 🧮 How LibreFolio Handles Maturity Settlement

In LibreFolio, a `MATURITY_SETTLEMENT` event is recorded with:

- **Date**: The maturity date
- **Amount**: The amount returned on that day (typically the face value / principal; see the Scheduled Investment note below for how the provider sets it)
- **Currency**: The currency of settlement
- **Notes**: Optional description (e.g., "10Y Treasury bond matured")

For the **Scheduled Investment** provider there is no separate maturity-date setting: the maturity date is the `end_date` of the **last schedule period**. The provider auto-creates a `MATURITY_SETTLEMENT` on that date only if the last period has **generate interest** on and **late interest** is off. Its amount is what is left after that day's coupon: the principal when the final coupon is paid on that day (the coupon is a separate `INTEREST` event), or the accrued value of that day when no coupon is paid. With a settlement in place, no further accrual occurs after maturity:

$$
\text{price}(d) = \begin{cases}
\text{initial\\_value} + \text{accrued}(d) - \Sigma\text{INT} + \Sigma\text{ADJ} & \text{if } d < \text{maturity} \\
\text{settlement\\_amount} & \text{if } d \geq \text{maturity}
\end{cases}
$$

Without that settlement (last period with generate interest off, or late interest on without its own generate interest), the formula does not apply and no settlement event exists.

---

## 🔗 Related

- 📅 **[Asset Events Overview](index.md)** — All event types
- 📈 **[Interest](interest.md)** — Periodic coupon payments before maturity
- 📆 **[Day Count Conventions](../../fundamentals/day-count.md)** — How accrual is calculated between coupon dates
- 📊 **[Price Adjustment](price-adjustment.md)** — Non-cash value changes before maturity

