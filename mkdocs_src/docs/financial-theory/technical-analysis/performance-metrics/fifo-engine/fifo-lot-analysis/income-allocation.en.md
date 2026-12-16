# 💸 Income Allocation Across Lots {: #income-allocation-across-lots }

Dividends and interest linked to an asset (and the value of a REWARD, income in kind, allocated like a dividend) are allocated **pro-rata across the LONG lots that are eligible as
of the day before the income date (D-1)**, and only across lots held **at the paying broker**.

Exact allocation rule:

$$
w_i(D) = \frac{\text{EligibleQty}_i(D)}{\sum_j \text{EligibleQty}_j(D)}, \qquad
\text{EligibleQty}_i(D) = \text{OpenQty}_i(D-1)
$$

$$
\text{Income}_i = \text{Convert}(I, ccy, D)\cdot w_i(D)
$$

Where:

- $I$ = income amount received on date $D$
- $\text{Convert}(I, ccy, D)$ = income converted into target currency on date $D$
- $\text{EligibleQty}_i(D)$ = quantity of lot $i$ open at the **paying broker** on $D-1$ (quantity that left
  that broker in transit still counts as originating there)
- only LONG lots participate in the denominator

The **D-1** rule keeps the day of record clean: a purchase made *on* the income date does not earn that
distribution, and a lot sold the day before does not either. Larger eligible lots receive a larger share;
lots held at other brokers, or not yet (or no longer) eligible, receive nothing.

Income keeps its sign: a negative correction of a dividend or interest payment lowers the lot's income, as it
does on the Dashboard.

**Paid after the position closed.** The right to a dividend belongs to whoever holds the asset at the ex-date, which
comes before the payment. When no lot is eligible on D-1, a dividend or interest goes to the lots the paying broker
held at the end of the **last day it held any**, with the same weights, if the payment comes at most 90 days after that
day. Further back it is more often a data error, such as a wrong asset, than a late payment.

!!! example "A dividend paid after the sale"

    Ex-date 10 March, everything sold on 20 March, 40.00 € paid on 5 April. On 4 April no lot is held. At the end of
    19 March lot A held 10 units and lot B 30: A receives 10.00 €, B 30.00 €.

!!! info "No lot is eligible"

    If no lot is eligible on D-1 at the paying broker, nor on a day in the 90 before the payment, the income is kept as **asset-level orphan income**: never
    dropped, never assigned to the wrong lot.

!!! tip "Conservation rule"

    The allocated lot amounts add back exactly to the converted income event total. Income is distributed, not created.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="Lot detail modal — Asset Income row shows the pro-rata dividend/interest allocated to this specific lot, alongside the Estimated-at-Cost badge when the lot's current value is estimated at cost">
</div>

The lot detail modal's **Asset Income** row is exactly $\text{Income}_i$ from the formula above — the pro-rata slice this specific lot received. When the lot's current value is estimated at cost — its asset has no price at all on the end date —, the same modal also shows the **Estimated-at-Cost** badge from the previous section.

