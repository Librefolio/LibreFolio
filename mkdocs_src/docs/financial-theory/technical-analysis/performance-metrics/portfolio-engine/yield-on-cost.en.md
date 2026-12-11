# 💸 Yield on Cost (YOC)

Yield on Cost (YOC) measures the **gross recorded income produced per current unit over the trailing 365 calendar dates**, relative to the open position's average purchase price per unit ([Weighted Average Cost, or WAC](../weighted-average-cost.md)). Each income amount counts with its sign, so a recorded correction lowers the income instead of adding to it.

LibreFolio computes it separately for every $(a,b)$ pair:

$$
(a,b) = (\text{asset},\ \text{broker})
$$

The same asset held at two brokers therefore has two independent YOC values.

!!! warning "Gross recorded income — not a tax-net return"

    YOC uses the cash amounts of asset-linked `DIVIDEND` and `INTEREST` transactions, each with its sign, and the value of asset-linked `REWARD` transactions (income in kind: `cost_basis_override` × quantity, in `cost_basis_currency`, converted at the reward date). A `REWARD` with no value or no currency makes the pair unavailable (`missing_fx`). A new negative amount is refused, but older rows can still hold one: such a correction lowers the income, as it does on the Dashboard. Separate `TAX` and `FEE` transactions are not subtracted, so the result must not be read as after-tax or net income performance.

---

## 🧭 Scope and trailing window

Let $T$ be the selected report end date. YOC always uses the inclusive window:

$$
\boxed{[T-364,\ T]}
$$

This window contains 365 calendar dates and is **independent of the report start date**. Moving the start of a dashboard report does not change YOC when $T$ remains unchanged.

Only asset-linked entries from the personal transaction ledger qualify:

| Included | Excluded |
|---|---|
| Asset-linked `Transaction` rows of type `DIVIDEND` or `INTEREST`, whatever the sign of their cash amount, and of type `REWARD`, counted at the value of the units received | Separate `TAX`, `FEE`, and `ADJUSTMENT` transactions |
| The signed cash amount, currency, date, asset, and paying broker | Provider or manual `AssetEvent` income |
| Income assigned to the exact $(a,b)$ pair | Income without an asset |

The transaction schema accepts an exact-zero `DIVIDEND` or `INTEREST` cash amount but refuses a new negative one. A negative row saved earlier still qualifies and counts with its sign. An `ADJUSTMENT` can affect replayed quantity, WAC, or linked-split inputs, but it never enters the YOC income numerator.

The calculation has no asset-class allowlist. It applies to every open long holding type represented by the portfolio engine, including crypto and manual assets, provided the required ledger, WAC, split, and FX inputs are valid.

---

## 🧮 Mathematical definition

For each qualifying income transaction $j$:

| Symbol | Meaning |
|---|---|
| $D_j$ | Transaction date |
| $I_j$ | Gross transaction cash amount in currency $c_j$, with its sign: $I_j<0$ for an older negative correction |
| $C^*$ | Selected report currency |
| $q_j$ | Eligible long quantity at the paying broker at end of day $D_j-1$ |
| $s_j$ | Product of linked split ratios dated from $D_j$ through $T$, inclusive |
| $w_{a,b,T}$ | Average purchase price per unit (WAC) of pair $(a,b)$ at $T$, kept in $C^*$ at historical rates |

### 💱 Income conversion

Each income amount is converted to the report currency at its own transaction date:

$$
I_j^* =
I_j \cdot \mathrm{fx}(c_j,C^*,D_j)
$$

### 🧬 Current-unit normalization

Income per unit is first allocated over the eligible prior-day quantity, then normalized for every valid linked split on or after the income date:

$$
g_{a,b,T}
=
\sum_{\substack{j \in (a,b)\\T-364 \leq D_j \leq T}}
\frac{I_j^*}{q_j \cdot s_j}
$$

For a 2-for-1 split, $s_j=2$: historical income per old unit is divided by two so it is comparable with current units. A linked split dated on $D_j$ is included as well.

### 📊 Average-purchase-price denominator

The denominator is the position's average purchase price per unit, **already expressed in the report currency**: when the average was built, each acquisition entered it at the rate of its own date (see the multi-currency section of [Weighted Average Cost](../weighted-average-cost.md)):

$$
w_{a,b,T}^*
=
\frac{C^{*}_{a,b,T}}{Q_{a,b,T}}
$$

where $Q_{a,b,T}$ is the quantity of the pair's average-cost pool at $T$ and $C^{*}_{a,b,T}$ its historical cost in $C^*$: each acquisition $i$ added $P_i \cdot \mathrm{fx}(\mathrm{ccy}(P_i), C^*, d_i)$ for the amount $P_i$ paid on date $d_i$, and each reduction removed its proportional share.

No conversion is applied at the report end date $T$: the denominator is what was paid, and it does not move with today's exchange rate.

LibreFolio then reports:

$$
\boxed{
\mathrm{YOC}_{a,b,T}
=
\frac{g_{a,b,T}}{w_{a,b,T}^*}
}
$$

The API value is a fraction, and the Holdings table renders it as a percentage. An available value may be positive or exactly zero. When $g_{a,b,T}<0$ — the window's corrections exceed its income — LibreFolio shows no YOC at all (see the availability rules below).

---

## 🔁 Quantity, custody, transfer, and split rules

The eligible quantity $q_j$ is deliberately evaluated at **end of day before payment**:

- only `LONG` quantity counts;
- a same-day **BUY is excluded**;
- a same-day **SELL is included**, because those units existed at end of day $D_j-1$;
- broker custody is respected throughout transfer replay;
- an in-transit fragment still counts for its source broker, never for the destination before arrival;
- units that arrive from a broker you cannot see — as a co-owner of the receiving broker, for example — count from their arrival: the other broker is never replayed, and their cost is the arriving transfer's own cost basis, part of the average purchase price (without one, YOC is unavailable).

Income remains attached to the broker that recorded it. Moving units from broker A to broker B does **not** automatically carry A's historical income into B's YOC. Later income recorded at B uses B's eligible prior-day quantity and B's average purchase price.

Subsequent and same-day linked splits rescale earlier per-unit income into the units that exist at $T$. LibreFolio uses explicit linked split rows; it does not infer an asset-wide restatement from a split recorded only at another broker. If a connected cross-broker replay contains a split but lacks a matching split row for the income/current broker, the normalization is ambiguous and YOC fails closed. An invalid, duplicated, mismatched, or non-positive linked split likewise makes the affected pair unavailable instead of producing an approximate result.

`ADJUSTMENT` transactions remain replay inputs only: they can change quantity or WAC and can carry a linked split, but their amounts never count as income.

??? example "Same-day trades and a later split"

    Assume a €20 dividend is recorded on June 30. The paying broker held 100 eligible long units at end of day June 29. A buy or sell on June 30 does not change that denominator.

    A linked 2-for-1 split occurs between June 30 and $T$, so:

    $$
    g = \frac{20}{100 \times 2} = 0.10\ \mathrm{EUR}
    $$

    If the average purchase price (WAC) at $T$ is €4.00 per current unit:

    $$
    \mathrm{YOC} =
    \frac{0.10\ \mathrm{EUR}}{4.00\ \mathrm{EUR}}
    = 2.50\%
    $$

---

## 🌍 FX resolution and provenance

YOC uses the portfolio's current historical FX policy:

- income requests FX for $D_j$;
- the average purchase price (WAC) needs no FX at $T$: each of its acquisitions was converted at its own date when the average was built;
- when the exact date is absent, the latest stored rate on or before that date is used;
- no forward rate is substituted.

Provenance preserves both the **requested date** and the **actual rate date** of each income conversion, plus the currency pair and days carried backward. The Holdings tooltip can therefore show, for example, that a June 30 income conversion used the most recent June 28 rate.

If any required income conversion cannot be resolved, the whole pair is unavailable. If an acquisition's cost cannot be converted — or a transfer or adjustment has no cost basis — the average purchase price itself is unavailable, and so is YOC. LibreFolio does not silently omit the affected transaction or reuse an unrelated value.

---

## 🚦 Availability and fail-closed behavior

YOC distinguishes a valid absence of income from a calculation that cannot be trusted.

| State | Meaning | Holdings cell |
|---|---|---|
| **Available** | At least one qualifying income transaction exists, every required input is valid, and the signed income per unit $g_{a,b,T}$ is zero or more. The result is positive when $g_{a,b,T}>0$; it is exactly zero when $g_{a,b,T}=0$ — for example when every qualifying row is recorded at amount zero, or a correction exactly offsets the income. Provenance marks that exact-zero case with `net_zero=true`. No minimum pair age applies. | Percentage with two decimals: for example, `2.50%` or `0.00%`. |
| **No income** | No qualifying income row exists in the window, and the pair has a full 365-date ledger history. The API value is zero, but this state is distinct from an available zero. | `-` with explanatory tooltip and no warning icon. |
| **Unavailable** | The no-income pair is too young, a required ledger/calculation input failed validation, or corrections leave the income per unit below zero. Its value is `null` and its reason identifies the cause. | `-` with an info icon and custom reason tooltip. |

The outer `yield_on_cost` field is required and non-null for every holding. An unavailable result is therefore represented by the result object's `unavailable` status and null `value`, not by a missing or null outer field.

Let $F_{a,b}$ be the first-ever asset-linked transaction date for the pair. A no-income result becomes valid only when:

$$
(T-F_{a,b})+1 \geq 365
$$

Equivalently, $F_{a,b} \leq T-364$. Closing and later reopening the position does **not** reset this age: the original first pair transaction remains the anchor.

This one-year gate is evaluated **only when the trailing window contains no qualifying income transactions**. It is not an annualization rule: a younger pair with valid recorded income can have an available YOC because the metric simply sums the income observed inside $[T-364,T]$.

The calculation fails closed for any of these conditions:

- a `DIVIDEND` or `INTEREST` has no eligible long quantity at end of day $D_j-1$ (a `REWARD` in that case, such as an airdrop or a learning reward, is skipped instead: it stays out of the numerator and does not make the pair unavailable, while its value still counts in the average cost);
- transaction or transfer replay is inconsistent;
- linked split data is invalid or inconsistent;
- required historical FX is missing;
- average purchase price (WAC) is missing or non-positive — missing includes an acquisition whose cost could not be converted or has no cost basis.

One bad required input makes the entire pair unavailable. There is no partial sum, asset-event substitute, provider-income fallback, or current-quantity approximation.

A negative income is not a bad input, but it leaves no yield to show. When every input is valid and $g_{a,b,T}<0$ — the corrections recorded in the window exceed its income — the pair is unavailable with reason `negative_net_income`, and the Holdings tooltip reads *Corrections exceed the income of the last year.* Its provenance keeps the negative income per unit (`gross_income_per_unit`). A sum of exactly zero is not this case: it stays available at `0.00%`, with `net_zero=true`.

---

## 🖥️ Reading YOC in LibreFolio

YOC appears in the shared **Holdings** table used by both the Dashboard Positions tab and each broker's Positions tab:

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-yoc" alt="Positions — Yield on Cost">
</div>

- visible by default immediately beside **Annualized**;
- available values, including exact zero, are fixed to two decimal places;
- positive values have no leading `+`;
- an available zero appears as `0.00%` and has `net_zero=true` in its provenance;
- a normal no-income dash has no warning icon;
- an unavailable dash has an info icon whose tooltip explains the specific reason and available provenance;
- show/hide choices are shared between Dashboard and broker views and persist across sessions.

Each row remains broker-specific. In the Dashboard's multi-broker scope, two rows for the same asset can therefore show different values. See [Positions & Analysis](../../../../user/dashboard/positions/index.md) for the user-facing table guide.

---

## ⚖️ What YOC is not

| Metric | Denominator and horizon | Why it differs from LibreFolio YOC |
|---|---|---|
| [**Market dividend yield**](../../../instruments/asset-events/dividend.md) | Annual dividend per share divided by current market price | Market/provider measure; YOC uses only recorded personal income and average purchase price (WAC). |
| **Cumulative cash yield** | Lifetime total income divided by current total cost basis | YOC uses only $[T-364,T]$, reconstructs income per eligible historical unit, and does not divide lifetime cash by today's aggregate basis. |
| [**Net annualized return / CAGR**](net-annualized-return.md) | Compounded net total return over the holding window | Includes market performance, income, fees, and taxes; YOC isolates gross recorded income and is not annualized from a cumulative return. |
| [**Bond current yield**](../../../instruments/asset-events/interest.md) | Annual coupon divided by current bond price | Security-level coupon/price measure; YOC uses the investor's recorded broker ledger and WAC. |
| [**Yield to maturity (YTM)**](../../../instruments/asset-events/interest.md) | Discount rate equating a bond's future coupons and redemption value to price | Forward-looking bond IRR; YOC is trailing, transaction-based, and applies to every holding type. |

---

## 🔗 Related

- 📊 [Weighted Average Cost](../weighted-average-cost.md) — average-purchase-price denominator
- 🖥️ [Dashboard Positions](../../../../user/dashboard/positions/index.md) — column states, formatting, and shared preference
- 💰 [Dividend & Interest Transactions](../../../instruments/transaction-types/dividend-interest.md) — qualifying personal ledger entries
- ⚙️ [Portfolio Engine](index.md) — position state and metric layer
