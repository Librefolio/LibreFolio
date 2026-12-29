# 💸 Economic Stage — Income, FEE/TAX & Net Metrics

The **allocation** of asset-linked income (`DIVIDEND` / `INTEREST` / `REWARD`) and asset-linked costs (`FEE` / `TAX`)
happens **inside the engine** (see [Economic Allocation Stage](../fifo_lot_engine/economic-allocation.md)): income goes
to the lots held at the paying broker the day before (D-1) — for a dividend or interest paid after the position
closed, the lots of the last day held, within 90 days — and FEE / TAX follow a fixed matching ladder. The service
only **extracts** the per-lot accumulators and audit groups, and withholds what a missing rate leaves unknown, through
`financial_math/lots/economic_events.py`:

- `extract_income_outputs(engine_result, ...)` reads `engine_result.economic_accumulators_by_lot[*].gross_income`;
- `extract_cost_outputs(engine_result, ...)` reads `.allocated_fees` / `.allocated_taxes`;
- `map_economic_groups(...)` maps the three-level audit into `economic_allocation_groups`, kept on the model and left
  out of the answer (`exclude=True`);
- `withheld_economics(...)` finds the pools a missing rate degrades (see
  [Economic events and degraded pools](#degraded-economic-pools)).

The theory page
[FIFO Lot Analysis](../../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
gives the math in financial terms.

!!! info "Costs without an asset"

    A `FEE` / `TAX` with `asset_id = null` never enters the lots analysis: the Portfolio Engine handles it. Only
    asset-linked costs produce allocated net figures here.

---

## 🎁 Rewards in the Lots Analysis {: #reward-allocation }

A `REWARD` (units received with no cash) opens a lot and is also income in kind: `is_in_kind_income()` selects it, and
its value is `cost_basis_override × quantity` (`income_value()`). `reward_allocation` chooses how the analysis reads it:

| Value | Lot | Income |
|-------|-----|--------|
| `OWN_LOT` (default) | The reward opens a lot of its own, at the value on receipt | Joins the income events as a dividend would: shared among the lots held the day before. With none (an airdrop, a learning reward) it goes to the lot it opens, audit rule `REWARD_OWN_LOT`, never to orphan income |
| `MERGED` | The units join, pro rata, the lots the broker held at the close of the day before, at no cost and with no date of their own (engine event `REWARD_MERGE`) | None booked; the WAC lines read every reward at cost `0` (`_rewards_at_no_cost()`) |

The choice reaches the engine (`run_fifo_lot_engine(..., reward_allocation=...)`) and is kept in
`calculation_metadata.reward_allocation`, which the answer leaves out: the client knows what it asked.

A `FEE` or `TAX` linked to a reward goes where the reward's income goes: the lots held the day before, or its own lot,
in the `OWN_LOT` view; the lots that took its units in the `MERGED` view
([A charge linked to a reward](../fifo_lot_engine/economic-allocation.md#charge-linked-to-a-reward)).

---

## 📤 Extracted outputs

- `income_by_lot` → the cumulative income of `LotSummarySchema.asset_income`;
- `income_prefix_by_lot` → per-date cumulative prefixes for the value and return histories;
- `income_events` → chart markers with the source transaction and the lots it reached;
- `fees_by_lot` / `taxes_by_lot` → `allocated_fees` / `allocated_taxes`, plus per-date prefixes for the histories.

---

## 🧮 Net metrics (`LotSummarySchema`)

FEE / TAX are **positive magnitudes**, already in `target_currency`. Net metrics are derived only when they mean
something:

```text
net_total_pnl    = total_pnl - allocated_fees - allocated_taxes          # total_pnl INCLUDES income
net_total_return = net_total_pnl / original_cost       (original_cost > 0)
```

The histories carry their own net lines. `build_value_history()` computes `net_pnl = pnl - allocated_fees -
allocated_taxes`, kept on the point and left out of the answer, and **`pnl` excludes income**. `build_return_history()` emits an income-inclusive `net_total_return`.
The asymmetry is intended: each net line mirrors its gross counterpart minus costs.

!!! example "Net figures of one lot"

    Cost 1,000.00, value today 1,150.00, income 30.00, fees 5.00, taxes 10.00. `total_pnl` = 150 + 30 = 180.00;
    `net_total_pnl` = 165.00; `net_total_return` = 16.5 %. The value history's `net_pnl` is 150 − 15 = 135.00.

!!! note "`net_metrics_status`"

    A lot that a degraded economic pool reaches has `net_metrics_status = "UNAVAILABLE"` (`withheld.reaches(lot_id)`):
    its income, fees or taxes are unknown, and so are its net figures. Every other lot is `"AVAILABLE"`.

    The status speaks only for the economic pools. A net figure can also be `None` because its total P&L or its
    opening value needs a missing rate, with the status still `"AVAILABLE"`; every missing pair goes to
    `data_quality` (see [FX Conversion](fx-conversion.md)).

### 🫧 Value per unit with all its P&L

`total_unit_value` is the height of the lot's bubble on the price chart: the opening unit price grown by the total
return, income included. With no income the bubble sits on the current price.

```text
total_unit_value = opening_unit_price × (1 + total_return)      # = (original_cost + total_pnl) / original_quantity
```

It is `None` when either part is: a missing rate at the opening date, a cost at or below zero, an unknown income.

!!! example "A lot's bubble"

    10 units bought for 1,000.00, worth 113.00 each, 20.00 of income: `total_pnl` = 130 + 20 = 150.00, `total_return`
    = 15 %, `total_unit_value` = 100 × 1.15 = 115.00, the price plus 2.00 of income per unit.

---

## 🧺 Orphans & conservation

Income or FEE / TAX with no eligible lot (a cost after the position is fully closed, a dividend paid more than 90 days
after the last day held) is **not dropped**. It is kept
at asset level as `asset_orphan_income` / `asset_orphan_fees` / `asset_orphan_taxes`, which the answer leaves out, and
the client reads it in the `ASSET_INCOME_NO_ELIGIBLE_LOTS` / `ASSET_COST_NO_ELIGIBLE_LOTS` issue.

**Linked charges** have their own warnings:

- a charge whose trade is dated after `date_to` is an orphan with `ASSET_COST_LINKED_PARENT_AFTER_RANGE`
  (`dataQuality.assetCostLinkedParentAfterRange`);
- a charge linked to an income no lot earned is an orphan with that income, with
  `ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS` (`dataQuality.assetCostLinkedIncomeNoEligibleLots`), dated on the charge,
  with the income's `parent_transaction_id` and `parent_date`.

To tell a parent after the end from a parent it never replays, the service reads the parents of the loaded charges in
one query (`_load_linked_parents()`: scope brokers, no date limit; a parent of another asset is not used). It hands their date, type and broker to
`build_cost_economic_events()`.

**Conservation.** The engine keeps, per pool, `Σ allocated + orphan == converted pool total`. For a pool whose amount
has no rate it conserves the native placeholder instead: the response withholds that pool's target figures and, for an
orphan pool, the asset-level orphan total of its kind. The orphan issue then states the pool in its own currency.

---

## 🧾 Economic events and degraded pools {: #degraded-economic-pools }

An income, FEE or TAX event without a rate still enters the engine with its native amount, as a placeholder. The engine
places it — pools it, matches it, lets a TAX follow the income it taxes — exactly as a converted one.

- `_engine_target_amount()` hands that amount over, for the events and for the `BUY` / `SELL` amounts that weight the
  FEE / TAX split; the resolver records the miss.
- `unconvertible_ids()` collects the events (`unconvertible_event_ids`) and the trades (`unconvertible_trade_ids`)
  without a rate on their date.
- `withheld_economics()` finds the engine pools (`EconomicAllocationGroup`) they degrade:

| Pool | Degraded when | Unknown |
|------|---------------|---------|
| **Amount-degraded** | One of its source events is in `unconvertible_event_ids` | Its target amount, hence every target share of it |
| **Split-degraded** | A trade-weighted FEE / TAX rule (`SAME_DAY_TRADES`, `SAME_DAY_MIXED_TRADES`, `PREVIOUS_DAY_TRADES`), with a weighting trade in `unconvertible_trade_ids` and weighting trades in more than one currency | Its split: every operation weight and every per-lot share |

- When every weighting trade is in one currency, the pool is not split-degraded: the trades share one date, hence one
  rate, and their native placeholders keep the exact ratios.
- A `LINKED_TRADE` group (a charge linked to its trade) is never split-degraded: it has one trade and splits by
  quantity. A missing rate on the charge itself degrades its amount, and only its own group.
- A `LINKED_INCOME` group (a charge linked to its income) is the same: its weights are the quantities held the day
  before the income, or, for a reward, the units each lot took or the reward's own lot.

### 🙈 What the response withholds {: #what-the-response-withholds }

`WithheldEconomics` records, per lot, the date from which its income (`income_from`), fees (`fees_from`) and taxes
(`taxes_from`) are unknown: the date of the earliest degraded pool of that kind that reaches the lot. It also keeps the
degraded pool indexes (`amount_degraded`, `split_degraded`), `unconvertible_event_ids`, and the kinds whose orphan pool
is degraded (`orphan_unknown`).

- **Lot summary** (`_build_lot_summaries()`): on a lot a degraded pool reaches, that kind's `asset_income`,
  `allocated_fees` or `allocated_taxes` is `None`, and so is every figure that reads it. `total_pnl`, `cash_yield` and
  `total_return` and `total_unit_value` read the income; `net_total_pnl`, `net_total_return` and `annualized_return` read all three.
- **Value and return histories** (`_economics_on_date()`, `_known_prefix_on_date()`, `_lot_returns()`): each kind is
  `None` from its date on — `income`, `allocated_fees`, `allocated_taxes`, `net_pnl`, `total_return` (income),
  `net_total_return` (any of the three). An earlier date sums only earlier pools, all known.
- **Income events**: `LotIncomeEventSchema.amount` is `None` for an event in `unconvertible_event_ids`.
- **Orphans**: `asset_orphan_income`, `asset_orphan_fees` or `asset_orphan_taxes` is `None` when an orphan pool of that
  kind is degraded.
- **Audit** (`map_economic_groups()`): an amount-degraded pool has `target_pool_total`, `target_orphan` and each lot
  allocation's `target_amount` set to `None`. A split-degraded pool has each operation `weight` and each lot
  allocation's `native_amount` and `target_amount` set to `None`. The native pool total, the native orphan and each
  lot's `weight` inside an operation (a quantity ratio) stay.

**Orphan issues.** The engine builds an orphan pool's issue with the pool's `target_amount` and `target_currency` in its
params: `ASSET_INCOME_NO_ELIGIBLE_LOTS`, `ASSET_COST_NO_ELIGIBLE_LOTS`, and the linked charges'
`ASSET_COST_LINKED_PARENT_AFTER_RANGE` and `ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS`. `_build_data_quality_report()`
passes them through `_orphan_issue_params()`:

- an amount-degraded orphan pool — matched by the issue's `transaction_id`, the pool's first source — is stated in its
  own currency: `target_amount` = `native_pool_total`, `target_currency` = `native_currency`;
- a convertible orphan pool keeps its converted amount in the target currency.

The message keys keep their `target_` names, so summing `message_params.target_amount` across issues would mix
currencies. The native placeholder never reaches the response.

!!! example "An orphan dividend without a rate"

    A dividend of 70 VND has no eligible lot and no VND rate on its day. The banner shows "70 VND", never "70 EUR".
