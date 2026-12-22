# 💱 Paired Layouts and FX Conversion {: #fx-conversion }

When the type requires a link (`requiresPair`, the backend's `requires_link`), the form switches to a two-sided layout
chosen by the type's `pairFormLayout`:

| Type | `pairFormLayout` |
|---|---|
| `TRANSFER` | `transfer_asset` |
| `CASH_TRANSFER` | `transfer_cash` |
| `FX_CONVERSION` | `fx` |

Each side, **From** and **To**, has its own date. **Swap sides** (`swapDualSides()`) exchanges the two dates and, for
the transfer layouts, the two brokers; for FX it exchanges the amounts instead (see below).

The **To** side lives in `dualTo`:

```typescript
interface DualDraftTo {
    broker_id: number;                                    // transfers: the receiving broker
    cash: {code: string; amount: string} | null;          // fx: the currency bought
    date: string;                                         // this leg's own date
    quantity?: string;                                    // transfer_asset: receiver quantity
    cost_basis_override?: {code: string; amount: string} | null; // transfer_asset: receiver cost basis
}
```

---

## 🧾 The two FX legs {: #fx-legs }

An `FX_CONVERSION` exchanges one currency for another inside **one broker**: one leg spends a currency, the other
receives a different one.

| Part | Fields | Notes |
|---|---|---|
| Shared | `type`, `broker_id` | One broker field for both legs. Outside `view` mode, `effectiveDualTo` always puts the To leg on the source broker, as the type's `pair_field_constraints` ask (`broker_id` equal, `cash_currency` different) |
| From | `date`, `cash` | The currency sold and its amount (`tx-form-cash-from`) |
| To | `dualTo.date`, `dualTo.cash` | The currency bought and its amount (`tx-form-cash-to`); its date may differ from the From date |
| Shared | `tags`, `description` | Copied onto both legs |

- Both amounts are typed as magnitudes; the signs are applied when the payload is built.
- The swap arrow (`tx-form-dual-swap`) exchanges the amounts and the dates of the two legs and keeps the broker.
- Once both amounts are set in two different currencies, a badge (`tx-form-fx-info`) shows the implied rate
  (To ÷ From), exact on the amounts typed, 15 significant digits, four decimals at least (`computeFxConversionInfo`).
- Its tooltip shows the market rate on the From date (`lookupFxRate` from `fxStoreRegistry`); ⚠️ marks a market rate
  carried over from an earlier day.
- The badge is `features/fx/FxImpliedRateBadge.svelte`, shared with the bulk editor's merge suggestion and the import
  preview.

!!! example "Selling 1,000 EUR for 1,100 USD"

    From *1000 EUR*, To *1100 USD*: the badge reads an implied rate of 1.1000. The payload sends −1000 EUR on the From
    leg and +1100 USD on the To leg.

---

## ✅ Pair validation {: #pair-validation }

- **Different currencies** — two FX legs in one currency are a format error of the pre-check (`same_currency`), which
  disables the footer button.
- `dualValidationError` says why in a warning banner (`tx-form-dual-error`): *Currencies must be different*
  (`transactions.form.sameCurrencyError`).
- **Different brokers** — transfers check the reverse: their two brokers must differ (`same_broker`; the banner says
  `sameBrokerError`).
- **Completeness** — `isFormComplete` needs the From fields the type requires, a destination broker and a destination
  date. For FX it also needs a currency and a finite, non-zero amount on both legs.
- It gates the automatic validation and, in the bulk workspace, **Apply**.
- **Sign** — a pair's cash is read with the `positive` rule, whatever the type says: a negative amount on either leg is
  a `wrong_sign` format error and disables the footer button.
- **Server** — both legs are validated together in one `POST /transactions/validate`. The issues the two halves share
  are shown once (`deduplicateIssues`, by issue code).

The pre-check itself is on [Client-Side Validation](validation.md).

---

## 📤 How the pair is submitted {: #pair-submission }

`collectDualCreates()` calls `buildDualCreatePayloads('fx', …)` (`lib/features/transactions/txPayloadHelpers.ts`),
which returns two `FX_CONVERSION` items:

| Field | From item | To item |
|---|---|---|
| `broker_id` | source broker | source broker |
| `date` | From date | To date (the From date when empty) |
| `quantity` | `'0'` | `'0'` |
| `cash` | sold currency, **negative** amount | bought currency, **positive** amount |
| `link_uuid` | shared | shared |
| `tags`, `description` | when set | same as From |

The signs are applied on the decimal strings (`applySign`), never through a float. The two items share one
`link_uuid`: `draft.link_uuid` when it is set, otherwise a fresh `generateUUID()`.

- **Apply** (bulk workspace) — the pushed payload carries `_dual: true` and `_items: [from, to]` (with
  `_partnerBrokerId`, `_partnerCash`, `_partnerDate`).
- `TransactionBulkModal` turns it into a visible row plus a hidden partner op that points to it through `pairedWith`;
  both keep the shared `link_uuid`.
- **Save** (standalone) — a new pair is sent as `{creates: [from, to]}`.
- **Save** (bulk workspace) — a saved pair is sent as one update per changed leg, which the workspace builds itself
  (`resolveOps`, `bulk/bulkPayloads.ts`).
- **Validation of a saved pair** — once its partner is loaded, the Form sends `{updates: …}`. `collectDualUpdates()`
  matches each leg to its original by the sign of its cash, or of its quantity for a `TRANSFER`.
- Each of those updates holds the leg's `id` and the fields that changed among `PATCHABLE_FIELDS` (`diffDualItem`), an
  emptied note or tag list included. A leg with no change is left out.
- A cost basis goes only with the receiving leg. In [Auto mode](cost-basis.md#auto-mode) that leg is in the list even
  when nothing else changed.

Opening an existing pair loads the partner (passed in `items[1]`, or read with `GET /transactions?ids=…`). It puts the
spending leg on **From**, and merges diverging descriptions and tags of the two legs.

---

## 🔗 Related

- 📝 **[Transaction Form](../transaction-form.md)** — the modal and its fields
- ✂️ **[Backend Split & Promote](../../../../backend/transactions/split_promote.md)** — Linking and unlinking pairs
