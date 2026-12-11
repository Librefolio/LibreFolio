# 💶 The Native-Cash Function {: #compute-native-cash }

`financial_math/native_cash.py` is the single reconstruction of every broker's cash. It keeps each broker's cash in
the currencies it was recorded in, and the engine, the summary and the history endpoints all read it. Below, **T** is
`report_currency`.

```python
async def compute_native_cash(
    session: Any,
    movements: Sequence[CashMovement],
    *,
    report_currency: str,
    rates_until: date_type | None = None,
    in_kind_income: Sequence[CashMovement] = (),
) -> NativeCash:
```

---

## 📥 Movements and Shares

| Name | Meaning |
|------|---------|
| `CashMovement` | One change of a broker's cash, as stored: `movement_id`, `transaction_type`, `date`, `broker_id`, `asset_id` (`None` without a position), `currency`, the signed `amount`, and `share`, the part of the broker the caller counts (default 1). `native` is `amount × share` |
| `cash_movement_from_transaction(tx, *, share=1)` | The movement of a `Transaction`, or `None` when it records no amount or no currency. A zero amount is kept: it belongs to the broker's history but changes no balance |
| `in_kind_income_movement(tx, *, share=1)` | The income in kind of a `REWARD`, at its value on receipt, as a flow-only movement; `None` for any other row, or a `REWARD` whose value is unknown |
| `in_kind_income` | Those movements. They are converted with the cash and count in the flows, never in a balance, a value or an exchange result |
| `effective_share(role, share_percentage)` | The share a user counts: an `OWNER` its `share_percentage` (`None` counts the whole broker, a zero share is kept), any other role (editor, viewer) the whole broker |
| `broker_shares(accesses, *, apply_ownership_share=True)` | `effective_share()` for each broker of a list of accesses; with `apply_ownership_share=False` every broker counts whole, as the broker page reads it |
| `rates_until` | The last day the balances are valued on; `None` means each currency's last movement |

---

## 💱 Two Conversion Calls

The conversions go to the FX service in two calls:

- **Flows.** Every non-zero movement in a currency other than T, the income in kind included, at its own date, in one
  `convert_bulk(..., raise_on_error=False)` call.
- **Balances.** One unit of each foreign cash currency on every day from its first movement through `rates_until`, in
  one [`unit_rate_steps()`](../../fx/architecture/rate-reads.md#unit-rate-steps) call.

The windows of days of each currency come from `_unit_windows()`. They start on the currency's first movement, even
centuries back: the rates are read as steps, the days a stored rate changes, so the cost follows the stored rate rows,
not the calendar days.

`NativeCash.unit_rates` is a view on those steps (`AskedDayRates`, in `financial_math/fx_rates.py`). A key answers on
an asked day only; `_rate_at()` and the calendar of the days a rate changes read the steps, never every day.

When every non-zero amount is already in T, no call is made and `session` is not used: cash held only in the report
currency never needs a rate.

| Rule | Effect |
|------|--------|
| Latest rate | A balance is valued at the latest rate on or before the day, so foreign cash is revalued every day |
| Zero amount | Changes no figure and never needs a rate |
| Share | Scales every amount |
| Missing conversion | Never becomes a zero: the movement stays out of values and flows, its own-currency balance still counts it, and its pair is reported as `MissingCashConversion(pair, dates)` (`USD/EUR` for dollars with T = EUR) with every date it was needed on |

!!! warning "`rates_until` must reach every movement and every valued day"

    The engine passes the run's end date, on or after every movement it reads. The function does not check it: a day
    after `rates_until` is valued at the last rate requested, and `value_at()` raises `ValueError` when a non-zero
    foreign balance has no rate at all on or before the day.

---

## 📤 The `NativeCash` Result

A movement is **counted** when its amount is not zero and its conversion was made. Windows are `(date_from, date_to]`;
`None` leaves that side open.

| Member | Returns |
|--------|---------|
| `value_at(day)` | Each broker's cash on `day` in T, every foreign balance at that day's rate. Only brokers with a counted movement on or before `day` appear |
| `balances(as_of=None)` | Each broker's balance in each currency, in that currency; zero and unconverted movements included |
| `flows(date_from, date_to)` | `CashFlows`, the window's movements at their own dates (below) |
| `position_flow_steps(date_from, date_to)` | Each position's income and costs of the window as running totals (below) |
| `sums_by_date(date_from, date_to, transaction_types)` | Counted movements summed by date and type, dates ascending |
| `missing_conversions(date_from, date_to, transaction_types)` | One `MissingCashConversion` per pair |
| `exchange_results(date_from, date_to)` | Each foreign-cash broker's exchange result on cash, ascending by broker, zeros included; `{}` for an empty window |
| `rate_change_days(date_from, date_to)` | The days in `[date_from, date_to]` on which the rate of a held foreign currency changes; a currency's first rate counts |
| `foreign_cash_broker_ids` | Brokers with a counted movement outside T |

**`flows()`** returns `signed_by_type`, `absolute_by_type`, `income_by_position` and `costs_by_position` keyed
`(broker_id, asset_id)`, and `unallocated_income` and `unallocated_costs` by broker. Income (`DIVIDEND`, `INTEREST`,
and `REWARD`, income in kind at its value on receipt) keeps its sign; costs (`FEE`, `TAX`) are absolute.

**`position_flow_steps()`** returns `(broker_id, asset_id)` → `[(day, income, costs)]`, one entry per day with such a
movement, by the rules of `flows()`. It makes one pass where a daily series would call `flows()` every day. With the
movements in date order, as the engine loads them, each entry equals `flows(date_from, day)` for the position exactly.

### 📅 The days a rate changes

`rate_change_days()` takes its days from `change_days(read, currencies, days)` in `financial_math/change_days.py`, the
one home of «the day a rate changes». The portfolio engine calls it too, each caller with its own reading:

- the native cash reads the last rate known on or before the day, on the calendar of its rate points;
- the engine reads the exact day's rate in `fx_rate_map`, on every replayed day (see
  [The Days the Engine Recomputes](../../financial_math/recomputed_days.md#recomputed-days)).

### 💹 The exchange result on cash

The exchange result is what the rates did to the cash a broker held: the change in value of its foreign balances,
each at its day's rate, less the window's foreign movements converted at their own dates.

```text
result(b) = Σ over c ≠ T of [ N(b, c, t1) × r(c, t1) − N(b, c, t0) × r(c, t0) ]
          − Σ over b's counted movements m in (t0, t1], currency ≠ T, of converted(m) × share(m)
```

!!! example "Dollars held while the rate moves"

    A broker reporting in EUR holds 1,000 USD all month, with no movement. The rate goes from 0.90 to 0.95 EUR per
    USD: `result = 1,000 × 0.95 − 1,000 × 0.90 = 50 EUR`.

`CONVERSION_DUST` (`1e-9`): the same cash converted twice, at its movement's date and through the day's unit rate,
can differ in the last of `Decimal`'s 28 digits. `exchange_results()` returns the difference whole; a caller showing
an exchange result leaves out anything smaller.

---

## 🔌 Native-Cash Callers

### ⚙️ `PortfolioCalculationEngine.calculate()`

In `financial_math/portfolio/engine.py`, step 10c:

- builds the native cash once per run from the classified transactions dated up to the run's end, each at its
  broker's `effective_share()`, with `rates_until` = the run's end;
- hands it to `DailyStateBuilder(native_cash=...)`;
- exposes it as `PortfolioCalculationResult.native_cash`.

### 🔁 `DailyStateBuilder` (`financial_math/portfolio/daily_state.py`)

**`_revalue_foreign_cash()`** runs on every `rate_change_days()` day of the replay, those before `date_from`
included, after the day's cash movements and before its transactions. For each `foreign_cash_broker_ids` broker it
books `value_at(day)` minus the replayed cash into that broker's cash and `R_b`. A negative `R_b` drains into `K_b`,
like a `FEE`; nothing goes into the capital baseline. See
[Portfolio Engine — §6 Three-Pool Cash Model](../../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w).

**`_valuation_rate_change_days()`** calls `change_days()` with `_read_rate()`, the exact day's rate in `fx_rate_map`:

- for the non-report currencies of the assets and their quotes, from the replay's first day;
- for the departure currency of cash in transit, on the days of its transit.

It reads only on the days a rate can change and the day before each (`_reading_calendar()`: on the `AskedDayRates`
view, its steps and window bounds, `reading_change_days()`). That finds the same changes as every calendar day. The
days it returns are dirty days of the replay, like the `rate_change_days()` days (see
[The Days the Engine Recomputes](../../financial_math/recomputed_days.md#recomputed-days)).

### 📊 `PortfolioService` summary and histories

**`get_summary()`** reads the engine's native cash:

- broker card cash = `value_at(end)`;
- per-currency chips = `balances(end)`, summed over the cards for the headline chips;
- period and lifetime deposits, withdrawals, income, fees and taxes = `flows()`;
- missing pairs = `missing_conversions(None, end)`.

The headline cash is the engine's, revalued on the same days, so it matches the sum of the cards.

**`_signed_transaction_sums_by_date()`**, behind `get_income_history()`, `get_cost_history()` and
`get_deposit_history()`, reads `sums_by_date()` and `missing_conversions()`. The report passes the engine's native
cash; a standalone call builds its own with `rates_until` = `date_to`, or today.

**`get_positions_contribution()`** reads the engine's native cash for the period income and costs by position and
broker (`flows()`). When the period's Other can be computed, it adds after them:

- one **FX on cash** row per broker = `exchange_results(date_from, end)`, in broker access order; the reconciliation
  residual drops by the same amount;
- one **Transfers at market value** row per broker =
  `period.market_value_transfer_results(engine_result.market_value_transfers, date_from, end)`
  (`financial_math/portfolio/period.py`), in the same order, hidden below `CONVERSION_DUST`; the residual drops by
  the same amount.

With foreign cash in scope, neither a row nor the residual is shown below `CONVERSION_DUST`. A scope with cash only in
T shows any non-zero residual.

### 🧪 Tests

The tests are in `backend/test_scripts/test_services/test_financial_math/test_native_cash.py`. Run them from the
repository root with the layer's command:

```bash
./dev.py test services financial-math
```
