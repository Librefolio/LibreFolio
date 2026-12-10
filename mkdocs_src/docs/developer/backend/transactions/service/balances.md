# ⚖️ Balance Queries

The service exposes one public query method (`TransactionBalancesMixin`, `balances.py`):

```python
cash, holdings = await svc.get_balances_at_end_of(broker_id, as_of, exclude_tx_ids=())
# cash: Dict[currency, Decimal], holdings: Dict[asset_id, Decimal]
```

It counts the broker's rows dated up to `as_of`, inclusive (`date.max` counts every row), leaving out the rows of
`exclude_tx_ids`. Both sums come from the financial-math layer:

- **Cash.** `cash_movement_from_transaction(tx)` turns each row with an amount and a currency into a movement at share
  1 (the broker's own cash, not a user's share). `financial_math.native_cash.native_balances()`, the function behind
  `NativeCash.balances()`, sums them by currency without any rate (see
  [The Native-Cash Function](../wac/native_cash.md#compute-native-cash)). A currency whose movements cancel out keeps
  its line, at zero.
- **Holdings.** `financial_math.ledger_totals.position_quantities()` sums the `quantity` of the broker's rows per
  asset, with the same date cut (see
  [Ledger Control Totals](../../financial_math/ledger_totals.md#ledger-totals)). It skips a row of quantity 0, so an
  asset whose rows all have quantity 0 has no line: read a missing line as zero.

---

## 🧮 Summed in Python, exactly

Both sums run in Python, exactly, over the rows the query returns; the query keeps only the filters. Never an SQL
`SUM`: SQLite stores these columns as doubles, and `SUM` adds the doubles, not the decimals.

!!! example "Three amounts that cancel out"

    Rows of 0.1, 0.2 and −0.3 EUR: an SQL `SUM` gives `2.8e-17`, the Python sum of the decimals exactly 0.

`get_balances_at_end_of()` goes through `_get_balances_before_date(..., through=True)`: the rows dated up to `as_of`
included, never the eve of `as_of` + 1 day, which the calendar's last day does not have. Before summing, it counts the
rows whose quantity or amount cannot be read and raises `UnreadableLedgerError` for any.

The same sums serve:

- the starting balances of the [end-of-day replay](../balance_validation.md);
- LibreFolio's side of the BRIM gap-fix, without its excluded ids;
- the asset list's set of held assets (`AssetCRUDService.list_assets()`, then `> QUANTITY_DUST_THRESHOLD`).

The broker page does not call these methods: its cash and its positions come from the portfolio report (see
[WAC & Cost Basis](../wac/callers.md#broker-summary)).

---

## 🧭 Valuation Boundary

`TransactionService` does **not** build market marks, portfolio NAV, or lot valuation. Its transaction prices are
persisted facts; valuation consumers later feed those facts into `build_asset_price_series()` together with
`price_history`.

```mermaid
flowchart LR
    TX[transaction_service.py<br/>CRUD + stored trade prices] --> FIFO["financial_math/fifo/<br/>realized matching from trades"]
    TX --> Resolver["financial_math/price_marks.py<br/>MARKET / TRADE_AVG / CARRIED / MISSING"]
    Prices[price_history] --> Resolver
    Resolver --> Lots[lots_analysis_service.py<br/>open-lot valuation + price history]
    Resolver --> Portfolio["portfolio_service / financial_math/portfolio/<br/>portfolio marks"]
```

So the transaction layer can affect marks only by storing transaction facts: the amounts and quantities of `BUY` and
`SELL` rows.

An `ADJUSTMENT`'s cost basis is a cost, never a mark. It reaches valuation only as the book cost of a holding the
resolver cannot mark at all (see [Price Resolver — No observation: valued at cost](../price_resolver.md#valued-at-cost)).
The layer never reads current prices and never performs estimated-at-cost valuation.
