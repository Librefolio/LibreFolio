# 📝 Transaction Form Modal

The Transaction Form Modal (`TransactionFormModal.svelte`, in `frontend/src/lib/features/transactions/form/`) creates,
edits or displays one transaction, or one linked pair shown as a single two-sided form. It adapts its fields to the
selected transaction type and validates against the backend while the user types. Then it either hands the result back
to the bulk workspace or commits it itself.

The modal owns the whole state: the draft, the validation, the handlers. It renders its sections through six components
in the same folder, which read that state as props, write back only what they bind, and call the modal's handlers:

| Component | Section |
|---|---|
| `TxFormBanners` | The inline banners: a failed commit, the validation result and its issues, the partner loading |
| `TxFormPairSection` | The two-sided form of a pair (FX, transfer of an asset, transfer of cash): the shared fields, then **From** and **To** |
| `TxFormSingleSection` | The one-row form: date, type, quantity and cash, asset, broker, and the cost basis of an adjustment |
| `TxFormChargesSection` | The linked charges of a parent (a BUY, SELL, DIVIDEND, INTEREST, DEPOSIT, WITHDRAWAL or REWARD): its FEE and TAX rows, «Open» on each, and the read-only total, «Total charged» or «Net received», one amount per currency |
| `TxFormParentSection` | «Linked to», in the form of a FEE or a TAX: the transaction it belongs to, with «Open» |
| `TxFormOptionalSection` | The optional fields: linked event, tags, description, link id, pair partner |

The header, the footer, the read-only footer and the stacked modals stay in the modal.

| Page | What it covers |
|---|---|
| 🗓️ **[Linked Event](transaction-form/linked-event.md)** | The **Linked Event** field and the mini modal that creates an event |
| 💱 **[Pairs and FX](transaction-form/pairs.md)** | The two-sided layouts, the FX legs, how a pair is checked and submitted |
| ✅ **[Client-Side Validation](transaction-form/validation.md)** | What the form checks without the server, and when it asks the server |
| 💰 **[Cost Basis](transaction-form/cost-basis.md)** | The WAC editor: Auto and Manual modes, what the backend computes |
| 💸 **[Linked Charges](transaction-form/linked-charges.md)** | The charges section, its pickers, the windows that guard a link |

---

## 🏗️ Architecture

The form works on a local copy of one row; nothing it holds is shared until the user presses the footer button.

| `mode` | Footer button | Behaviour |
|---|---|---|
| `create` | **Apply** / **Save** | Blank form, or pre-filled from `items[0]` (e.g. a staged row) |
| `edit` | **Apply** / **Save** | Existing row; type and broker are locked unless `unlockImmutable` (then the type list is limited to the original type's swap group) |
| `view` | — | Read-only; the pencil switches to edit through `onSwitchToEdit`, shown only when `canEdit` |

`commitOnSave` decides where the result goes:

- **`commitOnSave={false}` — Apply.** `onPushDraft(payload)` hands a create-shaped payload back to the caller, and the
  modal closes. `TransactionBulkModal` mounts the form this way (with `unlockImmutable` in edit mode), so every row
  created or edited in the workspace goes through it.
- **`commitOnSave={true}` (default) — Save.** The form posts to `POST /transactions/commit` itself and reports
  `onCommitted`.
- The Transactions, broker-detail and dashboard pages mount the form in `view` mode only. On the Transactions page, the
  pencil reopens the row in the bulk workspace.

Closing the form with unsaved changes asks for confirmation (*Discard Changes?*).

### 🔀 Form State vs Staging State

Keep the single-item form state apart from the workspace's staging state:

- **Form state** — `draft: FormDraft`, plus `dualTo: DualDraftTo` for a pair, is local Svelte 5 `$state` inside the
  modal. It may be incomplete or invalid while the user types.
- It is rebuilt from `items` each time the modal opens. A new `openKey` forces a rebuild even when `open` never went
  back to `false`.
- **Staging state** — on **Apply**, `TransactionBulkModal` writes the pushed payload into the row's `DraftFields`
  (`applyFormPayload`) and keeps the row as a `PendingOp`.
- The payload is signed, as a create is sent. The workspace instead holds as a magnitude a value whose type rule demands
  a negative (a `SELL`'s quantity, a `BUY`'s cash). `applyFormPayload` ends by bringing the quantity and the cash back
  to that convention (`magnitudeForRule`), so an untouched **Apply** leaves them as the row held them.

Read more in the **[Transaction Staging State](../../state/transaction-draft.md)** guide.

---

## 🗄️ State Schema

Which fields are shown, required or forbidden comes from the type rules that `transactionTypeStore` loads from
`GET /transactions/types` (`assetField`, `cashField`, `quantityMode`, the quantity and cash sign rules,
`eventLinkable`). Changing the type clears the values the new type forbids.

### 📋 Common Fields

`FormDraft` (declared, with `DualDraftTo`, in `features/transactions/form/txFormTypes.ts`):

| Field | Type | Description |
|-------|------|-------------|
| `type` | `TransactionTypeCode` | Core discriminator (`BUY`, `SELL`, `DIVIDEND`, …) |
| `broker_id` | `number` | `0` until chosen; pre-filled from `forcedBroker` (locked), `defaultBrokerId`, or the only broker the user can edit. **Create new** in the broker select opens a stacked `BrokerModal` (`zIndex + 10`) |
| `date` | `string` | `YYYY-MM-DD`; today on a blank form |
| `cash` | `{code, amount} \| null` | ISO 4217 code and decimal string, edited with `CompactCashCell` |
| `tags` | `string[]` | Free tags, with suggestions from `availableTags` |
| `description` | `string` | Free-text memo |
| `asset_event_id` | `number \| null` | Linked asset event, for the event-linkable types (`DIVIDEND`, `INTEREST`, `ADJUSTMENT`): see [Linked Event](transaction-form/linked-event.md) |
| `cost_basis_override` | `{code, amount} \| null` | Manual cost basis: see [Cost Basis](transaction-form/cost-basis.md) |
| `link_uuid` | `string \| null` | Pairing UUID; shown read-only when set |

### 📦 Asset Operations (BUY / SELL / TRANSFER)

Shown when the type's rules allow them:

| Field | Type | Description |
|-------|------|-------------|
| `asset_id` | `number \| null` | Selected asset (`TxFormAssetField`, the shared `AssetPickerPanel` in single mode); **New asset**, at the foot of the list while the row can be edited, opens a stacked `AssetModal` |
| `quantity` | `string` | Exact decimal string, edited with `ExactQuantityInput` (built on `ExactDecimalInput`; at most 15 integer digits and 15 significant digits, every decimal place within them); `'0'` when the type forbids a quantity |

### 🔢 Digits in the form

The form holds a value with every digit it has, where the tables show it
[compact](../../i18n/numbers-and-dates.md#compact-table-numbers).

- The quantity and cash fields take every decimal place within 15 significant digits
  ([Client-Side Validation](transaction-form/validation.md#client-side-validation)).
- The **Total** / **Unit price** switch of a BUY or SELL (`form/txTradeAmount.ts`) computes the other value on the
  decimal text: exact up to 15 significant digits, rounded half-even at the 15th past them.
- The read-only amounts (the charges' total, the parent amount of a FEE or a TAX) show every digit
  (`formatExactCurrencyAmountPlain`).
- The derived line under the amount (`TxCashDerived`, *= 83.40 per unit*) shows at most 6 decimals for a total and 12
  for a unit price.

!!! example "A unit price from the amount"

    10 shares for 100.00 EUR give a unit price of exactly `10`. 3 shares for 100.00 EUR give `33.3333333333333`:
    100 ÷ 3, rounded half-even at its 15th significant digit.

---

## 🔗 Related

- 📝 **[Transaction Staging State](../../state/transaction-draft.md)** — Staging area and bulk operations
- 🧭 **[Import Wizard](import-wizard.md)** — Hands imported rows to the bulk workspace
- 🔒 **[Backend Balance Validation](../../../backend/transactions/balance_validation.md)** — Balance walk validation rules
- ⚖️ **[Backend WAC & Cost Basis](../../../backend/transactions/wac/index.md)** — Cost basis computation engine
- ✂️ **[Backend Split & Promote](../../../backend/transactions/split_promote.md)** — Linking and unlinking pairs
