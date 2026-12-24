# 🧮 The Average-Cost Function {: #compute-average-costs }

`compute_average_costs()` in `backend/app/services/financial_math/average_cost.py` is the one implementation of the
average cost. It takes plain data, makes every conversion in one call, and folds each position's movements into a
pool.

```python
async def compute_average_costs(
    session: Any,
    positions: Sequence[CostPosition],
    *,
    report_currency: str,
    asset_leg: bool = True,
) -> dict[Hashable, AverageCost]:
```

Below, **T** is `report_currency` and **A** is a position's asset currency.

```mermaid
flowchart LR
    Tx["Transaction rows"] -->|"cost_movement_from_transaction()"| Mv["CostMovement"]
    Mv --> Pos["CostPosition"]
    Pos --> Fn["compute_average_costs()"]
    Fn -->|"one convert_bulk()"| FX["FX service"]
    Fn --> Out["AverageCost<br/>one CostStep per movement"]
```

---

## 📥 Input: plain data

| Type | Fields | Meaning |
|------|--------|---------|
| `CostPosition` | `key`, `asset_currency`, `movements` | One position. `key` is any hashable the caller chooses: `(asset_id, broker_id)`, a broker id, a string. A duplicate key raises `ValueError` |
| `CostMovement` | `movement_id`, `transaction_type`, `date`, `kind`, `quantity`, `cost_amount`, `cost_currency` | One movement of the position's quantity, in the order the caller recorded them |

`CostMovementKind` says what a movement does to the pool:

| Kind | Quantity | Cost |
|------|----------|------|
| `ACQUISITION` | `> 0` | `cost_amount` is the **total actually paid**, in `cost_currency`; `None` means the cost is not known, `0` a free acquisition |
| `REDUCTION` | `< 0` | `cost_amount` is what the units handed over, read only for those not held; `None` means it is not known. The pool decides what the units held cost |
| `SPLIT` | `> 0` or `< 0` | None: a split moves quantity, never cost |

`CostMovement` raises `ValueError` for:

- a zero quantity;
- an acquisition that removes quantity, or a reduction that adds it;
- a cost on a split;
- a cost without its currency.

---

## 💱 Conversions

The function converts each acquisition itself, at the acquisition's own date `d`, and what a sale brought in only when
that sale opens a [short](#short):

| Leg | Rate needed when | Cost of the acquisition |
|-----|------------------|-------------------------|
| Report (T) | paid currency ≠ T | `c_T = paid × r(paid→T, d)`. An amount already in T is taken as it is, so a purchase paid in the report currency never needs a rate |
| Asset (A), only with `asset_leg=True` | A ≠ T and paid currency ≠ A | `c_A = c_T × r(T→A, d)`, the same day's rate. Paid in A: `c_A` is the amount paid. A = T: `c_A = c_T` |

Since `c_A` and `c_T` describe the same purchase at the same day's rate, a position's exchange-rate effect is zero on
the day it is bought.

All the conversions of all the positions go to the FX service in **one** `convert_bulk(..., raise_on_error=False)`
call, each requested once. When every amount is already in the currency it is needed in, no call is made and
`session` is not used.

`convert_bulk` backfills without limit: it takes the latest rate on or before the date. So a conversion is missing
only when the pair has no rate at all on or before that date, or no route.

!!! warning "A missing rate never becomes a zero"

    The acquisition's quantity still enters the pool, its cost does not. The pool is marked incomplete and the pair is
    reported as a `MissingConversion` with every date it was needed on.

    - A report-leg gap is named `FROM/TO` with `leg="report"`: `GBP/EUR` for a purchase paid in pounds, T = EUR.
    - An asset-leg gap is named `A/T` with `leg="asset"` (`USD/EUR`), whichever direction the rate was requested in.

---

## 🔁 Pool rules

The fold keeps, for each position, the quantity `Q` and the total cost `C` on each leg.

| Movement | Effect on the pool | `CostEffect` |
|----------|--------------------|--------------|
| Same-day ordering | Movements that add quantity first, then those that remove it; within each group the caller's order is kept | — |
| Acquisition with a known cost | `Q += q`, `C += c` | `ADD` |
| Acquisition at zero cost | `Q += q`, `C` unchanged, completeness unchanged | `ADD_ZERO_COST` |
| Acquisition of unknown cost | `Q += q`, `C` unchanged, pool incomplete on both legs; the id is listed in `unknown_cost_movement_ids` | `ADD_UNKNOWN_COST` |
| Acquisition whose rate is missing | `Q += q`, `C` unchanged, pool incomplete on the report leg (and on the asset leg, unless paid in A); pair and date reported | `ADD_MISSING_FX` |
| Reduction | Removes `C × q / Q` on both legs, or the **whole** `C` when it empties the pool, so cost is conserved exactly. Units beyond the pool open a [short](#short) | `REDUCE` |
| Split | `Q` changes, `C` is kept | `SPLIT_RESCALE` |
| Pool emptied | `C = 0` and the pool is complete again: a gap before a full closure does not follow later purchases | — |

!!! example "A reduction after two purchases"

    You buy 10 units for 1,000 EUR and 10 more for 1,400 EUR: `Q = 20`, `C = 2,400`, WAC 120. Selling 5 removes
    `2,400 × 5 / 20 = 600`: `Q = 15`, `C = 1,800`, and the WAC stays 120.

### Shorts {: #short }

Units sold beyond those held open a short: the pool's quantity and cost go **negative**, and the size of the cost is
the short's **basis**, what the movement that opened it handed over: for a sale, what those units brought in.

| Movement | Effect on the short |
|----------|---------------------|
| `SELL` beyond the units held | Takes the units held first, then adds the rest with their part of the proceeds |
| `ADJUSTMENT` out beyond the units held | Adds the rest with a basis of 0, since an outgoing adjustment has no value |
| `TRANSFER` out beyond the units held | Adds the rest with the cost its other leg receives, so the two brokers' costs add up to zero. Without that cost the basis is not known: the pool is incomplete until the short is closed |
| Any acquisition | Buys the short back first, releasing `basis × q / Q`; only the units left are held, with their part of the cost |
| Split | The quantity changes, the basis stays |

A sale past the units held by dust alone (`QUANTITY_DUST_THRESHOLD`) closes them and opens nothing. `_units_moved()` is
the one place that tells the units held from the short ones.

!!! example "A short sale bought back"

    You sell 10 units you don't have for 500 EUR: `Q = −10`, `C = −500`. You buy 15 at 45: 10 close the short, 450 against
    a basis of 500, a gain of 50. The other 5 are held: `Q = 5`, `C = 225`.

---

## 📤 Output

`compute_average_costs()` returns one `AverageCost` per key:

| Field | Meaning |
|-------|---------|
| `steps` | One `CostStep` per movement: the pool after it, in pool order |
| `missing` | `MissingConversion(pair, dates, leg)` for every conversion that could not be made |
| `unknown_cost_movement_ids` | Acquisitions with no known cost |
| `quantity`, `cost_report`, `cost_asset`, `report_complete`, `asset_complete`, `unit_cost_report`, `unit_cost_asset`, `has_missing_report_fx` | Properties that read the last step |
| `state_at(day)` | The pool after the last movement dated on or before `day`; `None` before the first one |
| `step_for(movement_id)` | The step of one movement |

| `CostStep` field | Meaning |
|------------------|---------|
| `movement`, `effect` | The movement and what it did to the pool |
| `quantity`, `cost_report`, `cost_asset` | The pool after the movement; `cost_asset` is `None` without the asset leg |
| `cost_report_change`, `cost_asset_change` | Cost of the units **held** this movement added (positive) or removed (negative); 0 for a pure short sale or buy-back |
| `short_opened` | `ShortOpened(quantity, proceeds_report, proceeds_asset)` when the movement sold units short, else `None` |
| `short_covered` | `ShortCovered(quantity, proceeds_report, cost_report, complete)` when it bought some back, else `None`: the basis released and what the units cost |
| `moved_cost_report` | The whole known cost the movement brought in or took out, the units that bought back or opened a short included |
| `report_complete`, `asset_complete` | `False` while part of the pool's cost is unknown on that leg |
| `conversion` | `CostConversion` of a converted acquisition: original amount and currency, converted amount, `rate` (converted / original), `rate_date`, `days_back` |
| `unit_cost_report`, `unit_cost_asset`, `cost_report_for(q)`, `cost_asset_for(q)` | Per-unit cost of the units held (0 with none), and the cost of `q` units of the pool |

!!! note "Known part vs. complete cost"

    While a pool is incomplete, `cost_report` holds only its known part: the unknown part counts at zero. Aggregates
    use it as it is, so the portfolio's open cost basis includes it. Per-position figures (a WAC, an unrealized P&L, a
    point of a lots-analysis WAC line) are withheld rather than shown as a partial average.

---

## 🔌 Adapters

`cost_movement_from_transaction(tx, *, asset_currency, split_linked, share=1, paired_tx=None)` maps a `Transaction` to
its movement:

| Transaction | Movement |
|-------------|----------|
| Quantity `None` or `0` (also once scaled by `share`) | `None`: not a movement |
| Split-linked (`ADJUSTMENT` linked to a `SPLIT` `AssetEvent`) | `SPLIT`, whatever its sign |
| `SELL` | `REDUCTION` that brought in `abs(amount) × share` in `tx.currency` (the asset currency when unset) |
| `ADJUSTMENT` removing quantity | `REDUCTION` that hands over 0 |
| `TRANSFER` removing quantity | `REDUCTION` that hands over the `cost_basis_override` of its other leg (`paired_tx`) `× quantity`; nothing known without it |
| `BUY` | `ACQUISITION` costing `abs(amount) × share` in its cash currency `tx.currency` (the asset currency when unset); no amount means a free acquisition |
| Any other type adding quantity (`TRANSFER`, `ADJUSTMENT`, `REWARD`) with `cost_basis_override` | `ACQUISITION` costing `cost_basis_override × quantity` in `cost_basis_currency` (the asset currency when unset) |
| The same without `cost_basis_override` | `ACQUISITION` of unknown cost |

`share`, the owner's share of the broker, scales quantity and cost alike. Only the engine passes
`paired_tx`: the facade and the lots analysis show the cost of units held, which a short's basis never touches.

`determine_target_currency(movements, asset_currency)` returns the currency of the most recent movement that adds
quantity; on a date tie the first one in input order wins. A split, an acquisition of unknown cost, or no addition at
all falls back to the asset currency.

---

## 🔗 Where It Is Read {: #average-cost-related }

- 🔌 **[Average-Cost Callers](callers.md)** — the engine, `PortfolioService`, the lots analysis
- 🧾 **[The WAC Facade](facade.md)** — one position's WAC for the batch and the PAC planner
