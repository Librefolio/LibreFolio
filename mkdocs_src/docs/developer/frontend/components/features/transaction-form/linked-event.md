# 🗓️ Linked Event

The **Linked Event** field (`AssetEventPicker`) fills `asset_event_id`, the asset event a transaction belongs to. It
exists for the event-linkable types (`DIVIDEND`, `INTEREST`, `ADJUSTMENT`) and shows once an asset and a date are set
(`canShowAssetEvent`).

Leaving the asset, for another one or for none, empties the field. The rows of a new group follow the same rule:
[An All-New Group Moves Together](../../../state/transaction-draft/charge-actions.md#group-sync).

---

## ➕ Create an event from the form

**+ New event** in the picker (not in `view` mode) opens a stacked `EventCreateMiniModal` (`zIndex + 10`), which sends
the new event with `mode: "create"`. The field then holds the id the response names (`results[0].event_ids[0]`).

The amount is handled as a decimal string, never a float:

- The suggestion (the form's cash) is prefilled whole: `0.2345` stays `0.2345`.
- Blur pads it to the currency's decimals at least (two for most, none for JPY) and keeps the typed ones; the event is
  sent with that string.
- An event value keeps every decimal place within 15 significant digits, and 12 digits before the decimal point
  (`EVENT_VALUE_INTEGER_DIGITS`), counted as the backend counts them. Past either limit
  `event-create-amount-digits-error` shows under the field, and the submit button (`event-create-submit`) is disabled.
- That message is `transactions.errors.integerDigitsExceeded` (`data-max="12"`) or
  `transactions.errors.significantDigitsExceeded` (`data-max="15"`). The value stays as typed: never rounded, never cut.

!!! example "A dividend of 0.2345 per share"

    The form's cash is *0.2345*: the mini modal suggests *0.2345*. Typing *0.5* and leaving the field gives *0.50*;
    typing *0.1234567* keeps all seven decimals. Typing *1.2345678901234567* (17 significant digits) shows the message
    and disables the submit.

## 🔁 The event already exists

On `EVENT_EXISTS` the mini modal shows `EventExistsPanel`:

- **Use this** writes nothing; the field takes that event's id.
- **Edit this**, for manual events only: the form saves that event by its `id`, with `mode: "upsert"`.
- **Cancel**.

## ⚠️ Other refusals

Any other refusal shows as one sentence in the modal's error banner (`eventSaveErrorMessage()`,
`lib/features/transactions/events/eventSaveError.ts`).

A 400 `EVENT_TOO_MANY_DIGITS` has its own sentence, `events.saveError.tooManyDigits`. It names the first event at fault
(date and type) and how many more there are. It also gives the two maxima of its `params`: significant digits and
digits before the decimal point (`max_significant_digits`, `max_integer_digits`).

## 🔄 After an event changes

The picker listens on the portfolio signal bus and reads the events again after a write to `/assets/events…`, so the
field never shows an edited event's old values: see
[Domain State, «The other listeners»](../../../state/domain-state/mutation-bus.md#the-other-listeners).

---

## 🔗 Related

- 📝 **[Transaction Form](../transaction-form.md)** — the modal and its fields
