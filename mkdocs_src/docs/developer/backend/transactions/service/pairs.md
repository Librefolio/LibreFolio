# 🔗 Linked Pairs

`TRANSFER`, `FX_CONVERSION`, and `CASH_TRANSFER` are two-row composite transactions. The durable relationship is
`A.related_transaction_id = B.id` and `B.related_transaction_id = A.id`; `Transaction` has no persisted `link_uuid`
column.

A create request uses `link_uuid` only as transient correlation:

1. `apply_creates()` records each flushed row by its create index in `context.created_by_index` (where the Auto cost
   finds it, see [Inline Batch Auto Modes](../wac/auto_modes.md#inline-batch-auto-modes)), and one carrying a
   `link_uuid` in `context.link_uuid_map` too;
2. `resolve_create_links()` validates each unconsumed two-row group;
3. the stage writes reciprocal `related_transaction_id` values.

---

## ✅ The pair rules

`_validate_linked_pair()` judges each group. These are the `pair_field_constraints` of `TX_TYPE_METADATA`;
`test_linked_cash_pair.py` fails when the table declares a constraint the function does not know.

| Pair | Rule | Code (params) |
|------|------|---------------|
| Any | Equal pair types | `pairTypeMismatch` |
| Any | A type that is a pair (`requires_link`): two `ADJUSTMENT`s | `pairAdjustmentNotAllowed` |
| Any | The same, for two rows of any other type (two `FEE`s, two `BUY`s) | `pairTypeNotLinkable` (`type`) |
| `TRANSFER`, `CASH_TRANSFER` | Distinct brokers | `pairSameBroker` |
| `FX_CONVERSION` | One broker for both legs | `pairBrokerMismatch` (`brokerA`, `brokerB`) |
| `TRANSFER` | One asset | `pairAssetMismatch` (`assetA`, `assetB`) |
| `TRANSFER` | Exactly opposite quantities, compared as `Decimal`: no unit is created or lost | `pairQuantityMismatch` (`qtyA`, `qtyB`) |
| `CASH_TRANSFER` | One currency | `pairCurrencyMismatch` (`currencyA`, `currencyB`) |
| `CASH_TRANSFER` | Exactly opposite amounts, compared as `Decimal` | `pairAmountMismatch` (`amountA`, `amountB`) |
| `FX_CONVERSION` | A change of currency | `pairCurrencySame` (`currency`) |

- A `link_uuid` that a `promotes[]` item consumes never reaches these rules.
- Only a pair being created is judged: a pair the database already holds is never read by them.
- The first rule that fails is the group's only issue, on operation `create` at the first leg's index, and the two rows
  stay unlinked.
- Pair description and tags are checked separately by `_validate_pair_description_tags()`.

---

## ⚠️ A pair in the wrong order

A pair in the wrong order is a warning, never an error. When the arrival leg of a linked `TRANSFER` or
`CASH_TRANSFER` is dated before its departure leg, the pair is saved as sent and `warnings` carries
`pairArrivalBeforeDeparture`:

- params `departureDate` and `arrivalDate`, ISO dates; the message is
  `transactions.errors.pairArrivalBeforeDeparture`;
- the departure is the leg with the negative quantity (the negative amount, for cash); equal dates are in order.

It is judged at the two places a pair gets its dates, on the final dates of both legs:

| Where | Stage | Issue on |
|-------|-------|----------|
| A create group | `resolve_create_links()` | The first create of the group, `ref_id` null |
| An update that really changes the `date` of a leg of a stored pair | `warn_inverted_updated_pairs()` | The first update that changed one, `ref_id` its id |

One warning per pair, none when both legs move to a normal order. A pair already stored in the wrong order is never
judged again, and an update carrying the stored date changes nothing.

!!! example "A transfer that arrives first"

    A `TRANSFER` leaves broker A on 10 March and arrives at broker B on 8 March. The batch saves it and warns:
    `pairArrivalBeforeDeparture`, `departureDate` 2026-03-10, `arrivalDate` 2026-03-08.

---

## ✂️ Split Type Map

The split stage re-types the negative (source) and positive (destination) legs deterministically:

| Paired type | From leg | To leg |
|-------------|----------|--------|
| `CASH_TRANSFER` | `WITHDRAWAL` | `DEPOSIT` |
| `TRANSFER` | `ADJUSTMENT` | `ADJUSTMENT` |
| `FX_CONVERSION` | `WITHDRAWAL` | `DEPOSIT` |

See [Split & Promote](../split_promote.md) for the in-place mutation rules. A promote runs inside the batch
(`promotes[]`); `POST /transactions/promote-suggest` only proposes the pairs to promote.
