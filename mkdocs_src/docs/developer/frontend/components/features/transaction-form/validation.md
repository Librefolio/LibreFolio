# ✅ Client-Side Validation {: #client-side-validation }

The form checks locally only what it can know without the ledger. Everything deeper — balances, pairing rules, access —
belongs to the backend's **[Balance Validation](../../../../backend/transactions/balance_validation.md)**.

---

## 📋 The pre-check

`computeTxFormChecks()` (`lib/features/transactions/form/txFormChecks.ts`) is pure: a snapshot of the form in, the list
of wrong cells out. It runs in two phases, and a cell keeps the first complaint (a missing value wins over its format):

1. **Required** — a date and a broker; the asset when the type requires one; a non-zero cash amount when cash is
   required; a non-zero quantity unless the type forbids it. For a pair: the destination date, the destination broker
   (transfers) or both FX legs ([Pair validation](pairs.md#pair-validation)).
2. **Format** — a typed date the picker refused, a quantity its input refuses, a cash sign the type's rule refuses
   (`wrong_sign`), a cash amount past 15 significant digits (`REAL_SIGNIFICANT_DIGITS`), two sides that must differ
   (`same_currency`, `same_broker`).

A **format** error keeps the server out (`hasLocalErrors`): no automatic validation, and the footer button is off
(`canCommit`). The payload would carry a corrected sign or the previous date, so the server's verdict would be about a
draft that is not the one on screen.

### ⚡ Validate now

**⚡ Validate now** (`tx-form-validate-now`) is always available outside the read-only form:

- It arms the marks (`checksArmed`). With anything wrong it marks every wrong cell, moves the focus to the first one and
  does not call the server.
- A marked cell is a `[data-cell]` wrapper with `data-cell-invalid`; the mark stays only while the cell is wrong.
- With nothing wrong it validates at once.

---

## 🔢 The fields' own checks

- **Quantity** — `ExactQuantityInput` checks the syntax, the type's sign rule, 15 integer digits and 15 significant
  digits (`REAL_SIGNIFICANT_DIGITS`). The decimal places have no limit of their own (`NO_DECIMAL_CAP`).
- Zeros that do not change the value are not counted: `0.10000000000` has one significant digit, `007` one integer
  digit.
- It reports its validity (`onvaliditychange`); an invalid quantity disables the footer button.
- Past 15 significant digits the form says so under the field (`tx-form-quantity-significant-error`,
  `transactions.errors.significantDigitsExceeded`), and the value stays as typed.
- **Cash sign** — for a type whose cash rule is `negative` the user types a magnitude and the payload builder negates
  it (`applySignRules`). An amount that still breaks the rule (`computeSignHint`) is a `wrong_sign` format error.

### 💡 Hints

- The single-layout cash editor always carries *💡 Total amount (not per share)* (`transactions.form.cashLabelTotal`).
- The quantity and cash editors also show the hint of the type's sign rule (`signHintText()` → `signHintKey()` in
  `lib/features/transactions/form/txFormFields.ts`): *must be > 0*, *enter positive — auto-negated on save*,
  *must be 0*, *must be ≠ 0*.
- Negative quantity rules are auto-flipped like cash (`effectiveQtyRule`), so a `SELL` quantity is typed as a positive
  number.

!!! example "A sale of 10 shares for 1,500.00 EUR"

    The user types *10* as quantity and *1500* as cash. The payload carries quantity −10 and cash +1,500.00 EUR: the
    `SELL` rule negates the quantity.

---

## 🌐 Server validation

- The automatic validation waits until the form is complete: `isDraftReadyForValidation()` (`transactionTypeStore`),
  plus a date and, for a pair, the destination side (`isFormComplete`).
- While the form is complete and holds no format error, every change schedules `POST /transactions/validate`
  (`createValidateScheduler`, debounced 500 ms by default).
- Inside the bulk workspace the request also carries the other staged rows (`getBulkContext()`), so the balance walk
  sees the whole batch.
- For a single-row layout the banner then keeps only this row's issues plus the global ones.

---

## 🔗 Related

- 📝 **[Transaction Form](../transaction-form.md)** — the modal and its fields
- 💱 **[Pairs and FX](pairs.md)** — the pair's own checks
