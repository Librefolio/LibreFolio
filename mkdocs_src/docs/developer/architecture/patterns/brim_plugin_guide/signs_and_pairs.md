# ➕ Signs and pairs

Which type, sign and cost basis a plugin gives each transaction — trades, crypto, bond maturities, tax refunds — and
how it emits the two legs of a currency conversion as one linked pair.

---

## ➕ Sign conventions (enforced by the test suite) {: #sign-conventions }

`TransactionType` (in `backend/app/db/models/enums.py`) fixes the sign of `quantity` and of the cash `amount`.
`test_all_transactions_are_schema_valid` fails the plugin if any emitted transaction breaks these rules, so flip
source signs as needed:

| Type | quantity | cash amount | asset |
|------|----------|-------------|-------|
| `BUY` | `> 0` | `< 0` | required |
| `SELL` | `< 0` | `> 0` | required |
| `DIVIDEND` | `= 0` | `> 0` | required |
| `INTEREST` | `= 0` | `> 0` | optional |
| `DEPOSIT` | `= 0` | `> 0` | none |
| `WITHDRAWAL` | `= 0` | `< 0` | none |
| `FEE` | `= 0` | `< 0` | optional |
| `TAX` | `= 0` | `< 0` | optional |
| `ADJUSTMENT` / `TRANSFER` | `+/-` | **must be `None`** | optional |
| `REWARD` | `> 0` | **must be `None`**; `cost_basis_override` = per-unit value at receipt | required |
| `FX_CONVERSION` | `= 0` | `+/-`, in a [linked pair](#linked-pairs) | none |
| `CASH_TRANSFER` | `= 0` | `+/-`, non-zero, in a linked pair | none |

- `DIVIDEND`/`INTEREST` carry **no** quantity: set `quantity=0` and discard any token amount with a warning (see
  coinbase).
- **A tax given back is `INTEREST`**, never a `DEPOSIT`: see [A tax refund is interest](#tax-refund-interest).
- Prefer **skipping a row with a notice** (`RowSkips`, [Rows left out](wizard.md#row-skips)) over
  emitting a schema-invalid transaction.

### 🪙 Crypto: the fiat leg decides the type {: #crypto-types }

| The row | Type |
|---|---|
| Buy crypto with fiat (your account currency) | `BUY` |
| Sell crypto for fiat | `SELL` |
| A reward paid out in fiat | `INTEREST` |
| A stock payout | `DIVIDEND` |
| Plain cash in/out | `DEPOSIT` / `WITHDRAWAL` |
| A reward paid in coins (staking, airdrop, earn interest, cashback) | `REWARD`: units with no cash, valued on receipt |
| No fiat leg: a crypto↔crypto trade, an on-chain transfer in/out, a crypto-denominated fee | Cashless `ADJUSTMENT` (`quantity` +/-, `cash=None`), so the position still updates |

- **A `REWARD`'s value.** When the file states the reward's total value, `reward_unit_value(total, quantity)`
  (`_brim_io.py`) turns it into the per-unit `cost_basis_override`. When it does not, the row gets the blocking todo
  `reward_value_todo(...)` (`reason_code` `reward_value`): the user writes the per-unit value on receipt.
- **Why cashless.** `ADJUSTMENT` and `REWARD` forbid a cash amount, which keeps every crypto row schema-valid.
- **References**: `broker_coinbase/plugin.py`, `broker_bitvavo/plugin.py`, `broker_cointracking/plugin.py` and
  `broker_cryptocom/plugin.py` (`INTEREST` for a fiat reward, `REWARD` for a coin reward); `broker_delta/plugin.py`
  for crypto↔crypto trades, transfers and crypto fees as `ADJUSTMENT`.

---

## 🧮 Cost basis is per unit {: #per-unit-cost-basis }

!!! warning "`cost_basis_override` is PER-UNIT, never a total"

    When a plugin freezes an inherited cost basis (WAC) on a `TRANSFER`/`ADJUSTMENT` seed (an opening *patrimonio*
    snapshot, a `TRANSFER_IN`), or values a `REWARD`, the value in `cost_basis_override` (and its
    `cost_basis_currency`) **must be the cost of a single unit**, not the position's total countervalue. The
    portfolio engine and the lot analysis both **multiply it by `quantity`**, so a total is multiplied again and
    blows the cost basis up by a factor of `quantity`.

If your source reports only a **total** (e.g. Intesa's *"Controvalore di carico fiscale €"*), divide it by the
quantity first, and round the quotient to the column ([Digits of a figure](import_rules.md#decimal-places)):

```python
unit_cost = round_computed_value(total_cost / qty, Transaction, "cost_basis_override")
cost_basis_override = Currency(code="EUR", amount=unit_cost)
```

- **Bonds.** `quantity` is the face value (e.g. `50000`) and the seed's per-unit cost lands near `1.0`: that is
  correct, the engine handles the /100 quote scaling elsewhere. Canonical example: `broker_intesa/plugin.py`
  (patrimonio seed).
- **Only on rows that take a cost basis.** On any other row (a `BUY`, a cash row, a `TRANSFER`'s giving leg)
  `_create_transaction()` refuses the row: a `costBasisNotAllowed` validation issue instead of a transaction (rule
  12b), or rule 12's `costBasisModeIncompatible` when the row names a `cost_basis_mode`.
- **An `ADJUSTMENT` taking units out** is refused the same way, since it has no value (see
  [Per-type rules](../../../backend/transactions/service/type_rules.md#per-type-rules)).

---

## 🎓 Matured bonds: close at par, surplus → INTEREST {: #bond-maturity }

A bond is **redeemed at par (100)** at maturity. When the bank credits *more* than par (e.g. a BTP Italia *premio
fedeltà* or a `FOI` inflation revaluation), that surplus is **reddito di capitale**, the same nature as a coupon:
book it as a separate **`INTEREST`** leg, *not* folded into the sale price. Folding it in would inflate the realised
gain and leave a residual position when `ctv/price` ≠ the true nominal.

!!! example "A redemption above par"

    You hold a nominal of 30,000 and the bank credits 30,105.00 at maturity. The plugin emits a `SELL` of -30000 for
    30,000.00 (par) and an `INTEREST` of 105.00.

**Working assumption (document it on the plugin's own page):** a maturity/redemption row is a bond quoted at par
100, so *anything above 100 is interest*.

- A plugin whose maturity causale is bond-specific (e.g. Crédit Agricole's `TITOLI SCADUTI`) can apply this
  unconditionally.
- A plugin whose causale is generic (e.g. Fineco's `Rimborso`, which also covers equities) must still gate on
  `io.looks_like_bond(name)`. Generalise only when a real counter-example appears.

The nominal to redeem comes from the **held position** (the BUY / succession / seed rows), never from the maturity
row itself, whose `quantity` is often `0`. Use the shared helper:

```python
from backend.app.services.brim_providers import _brim_io as io

if ctv is not None:                       # (+ io.looks_like_bond(name) if the causale is generic)
    model = io.model_bond_maturity(ctv=ctv, price=price, held_qty=held or None)
    sell_qty  = -model.nominal            # SELL closes the nominal at par, e.g. -30000
    sell_cash = model.principal_cash      # e.g. 30000.00 (nominal × par/100)
    if model.surplus_cash > 0:            # surplus over par → INTEREST income
        emit_interest(cash=model.surplus_cash)   # e.g. 105.00
```

| Case | `source` | What the plugin does |
|---|---|---|
| `held_qty > 0` (the normal case) | `source == "position"` | Exact close, **no verify flag**: the nominal lives in the position. If the file is not in date order, pre-compute the position in a first pass (see `broker_credit_agricole/plugin.py`) |
| No position (a partial download, e.g. a "last 3 months" export without the buy legs) | `source == "derived"` | The nominal is inferred from `ctv/price`, imprecise because the quoted price embeds the premium (`30105/100.40 = 29985` vs a true `30000`). Attach a `warning` `BRIMFieldTodo` (`reason_code="derived_quantity"`) so the user verifies it |
| Price **at or below par** | — | `surplus_cash == 0` → a single plain `SELL` (pass-through); never invent negative income |

- **Why the user verifies a derived nominal.** The plugin sees only the file, so it cannot confirm the close against
  the position already stored in LibreFolio: that reconciliation happens in the portfolio engine at compute time.
- **Keep the plugin's usual cash model**: if BUYs get a balancing `DEPOSIT` and SELLs a `WITHDRAWAL`, the par
  principal nets to zero and only the `INTEREST` surplus adds cash.

??? info "A cash-only maturity in an account export"

    Some exports carry the redemption only as a *cash* row, with no securities position and no reliable price (e.g.
    Crédit Agricole's account `TITOLI SCADUTI O ESTRATTI`, whose truncated securities export had already dropped
    the opening BUY). The row has just the total cash, so it cannot split par from premium on its own.

    - **Recover the nominal from another row of the same file**: the final coupon paid on the same date states the
      security's `ISIN` + `NOMINALE`. Match the two by security code in a first pass, then feed that nominal as
      `held_qty` to `model_bond_maturity` (`source == "position"`). This **never touches the database**: a plugin
      only reads its own file.
    - **No same-day companion row**: book the whole redemption as a `SELL` for the full cash (no premium split) plus
      a `warning`, never a plain cash `DEPOSIT`, so the proceeds reduce a position instead of inflating paid-in
      capital.
    - **No held position and no reported price**: assume a par (100) redemption, so the derived nominal equals the
      cash (`SELL` with `quantity < 0`, flagged for the user to verify).

    See `broker_credit_agricole/_booking.py` (`Booking.book_account_row`, `income_identity_by_date`) and
    `_classify.py` (`ACCT_MATURITY_CAUSALI`).

**Reference plugins**: `broker_credit_agricole/plugin.py` (`TITOLI SCADUTI` in the securities export, with the
position pre-computed from succession legs, **and** the account's cash-only `TITOLI SCADUTI O ESTRATTI`, with the
nominal recovered from the same-day coupon) and `broker_fineco/plugin.py` (`Rimborso` above par, nominal from the
row).

---

## 💸 A tax refund is interest {: #tax-refund-interest }

A tax the broker **gives back** (a positive tax column, a tax row with the sign of a credit, a tax optimisation
refund) is imported as an **`INTEREST`**, described `Tax refund`. It is money given back from the investment's gain,
so it belongs in the P&L; a `DEPOSIT` would count it as new capital and hide it from the returns. `TAX` cannot carry
it, since its cash is always negative.

- **Asset:** the refund of a trade's tax goes on the trade's asset; a refund on a cash row has none.
- **Verbatim:** the amount is the one the report gives, with its sign turned positive; nothing is netted against an
  earlier tax.
- **Say so:** one `severity="info"` notice per file that lists the rows (a `code`, `context.count`, the rows as
  evidence), so the user sees why a tax line became interest.
- **Rows already saved keep their type:** a plugin never migrates or rewrites rows already saved.

Plugins that follow it: `_scalable.py` (`scalable_tax_refund`) and `broker_traderepublic/_transactions_export.py`
(`traderepublic_tax_refund`). eToro's overnight-fee refund, money given back in the same spirit, is an `INTEREST`
too.

---

## 🔗 Linked pairs from a plugin {: #linked-pairs }

A currency conversion is two transactions that only exist together: the cash that leaves one currency and the cash
that arrives in another. A plugin emits both legs as `FX_CONVERSION` and gives them the same `link_uuid`; the batch
turns the shared id into reciprocal `related_transaction_id`s and never stores the id itself (see
[Transaction Service → Linked Pairs](../../../backend/transactions/service/pairs.md#linked-pairs)).

- **Who emits pairs:** `broker_degiro/plugin.py` (`_pair_fx_legs`, `_fx_pair`) and `broker_swissquote/plugin.py`
  (the two forex legs of one `Order #`, a credit and a debit in two currencies with no costs; any other forex leg is
  listed in the shared notice `rows_not_recognized`).
- **The Generic CSV refuses** `TRANSFER` and `FX_CONVERSION` rows, which need a pair.

### ✅ What the batch accepts

`resolve_create_links` in `batch_creates.py`, with `_validate_linked_pair` and `_validate_pair_description_tags` in
`validation.py` (all in `backend/app/services/transactions/`):

| Rule | Error code |
|---|---|
| Exactly **two** creates per `link_uuid` (a leg alone, or a third one, fails) | `linkUuidPairCount` |
| The **same type** on both legs | `pairTypeMismatch` |
| **Two distinct brokers** for a `TRANSFER` or a `CASH_TRANSFER` | `pairSameBroker` |
| **One broker** for an `FX_CONVERSION` | `pairBrokerMismatch` |
| For a `TRANSFER`, **one asset** on both legs | `pairAssetMismatch` |
| For a `TRANSFER`, **exactly opposite quantities** (compared as `Decimal`, no tolerance) | `pairQuantityMismatch` |
| An **identical description** | `pairDescriptionMismatch` |
| **Identical tags** | `pairTagsMismatch` |

- **Brokers.** Every row a plugin emits carries the one target `broker_id` that `parse()` receives: a transfer pair
  saved as the plugin emitted it is refused, an `FX_CONVERSION` pair passes.
- **Quantities.** What leaves one broker arrives at the other, so both legs of a `TRANSFER` carry the same quantity,
  rounded alike, with opposite signs.
- **Description.** Brokers word the two legs differently, so build one description for both: DEGIRO keeps the text
  when both legs read the same, and joins the two otherwise (`FX Credit / FX Debit`).
- **Each leg valid on its own:** an `FX_CONVERSION` has `quantity = 0`, a non-zero cash amount in its own currency,
  and no asset.

### 🎲 The `link_uuid` is deterministic

`test_parse_is_idempotent` compares two parses of each sample, and
`test_sample_parses_identically_when_saved_as_windows_1252` compares a non-ASCII sample with its Windows-1252 copy: a
`uuid4()` fails the first, an id hashed from the file's bytes fails the second.

- **DEGIRO** derives it with `uuid5` from a SHA-256 of the **decoded** rows of the whole file and the line numbers of
  the two legs: the same statement always gives the same ids, whatever its encoding, and two statements that differ
  give different ones.
- **Swissquote** derives it with `uuid5` from the order number and the date.

### 🔍 Recognise the legs without the rate

[No forex system](import_rules.md#import-philosophy-currency-rules) still holds: the report's exchange rate neither
converts nor matches anything.

- **DEGIRO** only asks whether a row's FX cell is filled: that makes the row a leg.
- **It finds the partner by structure**: the same order (same Order Id, or the same date and time when there is
  none), another currency, the opposite sign, and the adjacent row when several qualify.
- **A leg whose partner is missing or ambiguous** is listed in a notice (`degiro_unpaired_fx`) and not imported:
  never a guessed pair, and never a lone leg, which the batch would reject.

### 🧙 A pair in the import wizard

A pair is one row of the review step: the leg that pays (the negative amount; the first one the plugin emitted when
both legs have the same sign), with the leg that receives shown as its **To** and the rate the two amounts imply.

!!! example "A conversion of 1,000 USD"

    The plugin emits −1,000.00 USD and +900.00 EUR with one `link_uuid`. The wizard shows one row: **From**
    −1,000.00 USD, **To** +900.00 EUR, and the chip `USD → EUR @ 0.90`: the parse computed the rate, 0.9, from the
    two amounts, and the table shows it compact.

- **The receiving leg is not a row of its own** (`pairs.hidden`, `step4Rows`).
- **The cash cell** (`data-testid="import-tx-pair-cash"`) holds a **From** line and a **To** line in the bulk editor's
  markup (`renderFromToHtml`, `features/transactions/fromToCellHtml.ts`), then the chip of the rate, such as
  `USD → EUR @ 0.86` (`features/fx/FxImpliedRateBadge.svelte`, the same chip as the form's and the bulk editor's).
    - **The rate is the parse's, never divided in the browser.** The parse answers `pair_rates`, one entry per linked
      pair: `link_uuid`, `from_currency` (the paying leg; the first leg when both pay or both receive), `to_currency`
      and `implied_rate`, `|to| / |from|` at 15 significant digits half-even (`fx_rates.implied_rate`,
      `services/brim/pair_rates.py`). The cell finds the entry by the row's file and `link_uuid`
      (`parsedPairRate`, `pairCellHtml.ts`), and shows it only when its currencies are the cell's From and To; the
      chip keeps every digit in `data-rate` and to copy.
    - **Until the user changes an amount.** When a leg no longer holds the amount the parse read (`keepsParsedAmount`:
      same currency, same amount without its sign), for instance after splitting it into a trade and its charges in
      «Fix flagged rows», the chip computes the rate from the amounts in the table, exactly as the transaction form
      does: the rate shown always matches the amounts beside it.
    - **Its tooltip** shows the rate with every digit, the market rate of the day, the spread and ⚠️ when the market
      rate is older than the day. The market rate is asked only when the tooltip opens, once per pair and day
      (`fx/fxMarketLookup.ts`, the bulk editor's key `BASE-QUOTE-DATE`); until it arrives the tooltip says it is
      loading.
- **Selecting the row selects both legs** (`setPairSelected`): its tick shows the pair as selected only when both legs
  are, and select all, deselect all and select visible move both legs too.
- **Only complete pairs reach the bulk editor**, each with a fresh `link_uuid`, the same for both legs
  (`frontend/src/lib/features/transactions/import/importPairs.ts`, and `ImportPairCashCell.svelte` beside it for the cell). The
  plugin's ids repeat whenever the same statement is parsed again, so two uploads of one statement would share them.
- **Counters count transactions, not rows**: the counters and the `Import {n} transactions` button count a pair as
  two (`step4SelectedCount` and `step4TotalCount`, over `step4LegRows`). DEGIRO's English sample shows 17
  transactions in 15 rows.
