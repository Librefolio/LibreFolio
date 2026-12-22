# 💸 Transactions

Transactions are every movement in your portfolio: purchases, sales, dividends, fees, transfers, and cash in or out.
LibreFolio computes your positions, performance and costs from them, so a complete ledger keeps every figure right.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list"
         alt="The Transactions page: Relink events, Import and Add Transaction above the list, one row per transaction with its date, type, quantity, cash, unit price, links and asset, and the pages at the bottom">
</div>

The **Transactions** page lists the transactions of all the brokers you can access, newest first. Each broker also
shows its own in its [Transactions tab](../brokers/import.md).

---

## 🔎 Find and open a transaction

- **Sort**: click a column header.
- **Filter**: open the filter of a column (date, type, asset, broker, tags, description…). Your filters are kept in
  the page address, so a bookmark reopens the same view.
- **Open**: double-click a row (on a phone, press and hold it and choose **View**) to see it read-only; the pencil
  switches to editing.

In the date filter, a date in **From** only shows the transactions from that day on, and a date in **To** only those
up to that day. The two ends of a range must be different days.

The **Unit price** column, next to the amount, shows the price per unit a trade implies: the amount divided by the
quantity, per the asset's quote base. It is read-only, and empty for the legs of a linked pair or a row without a
quantity and an amount.

Without filters or sorting, the two rows of a linked pair (a transfer or a currency exchange) stay next to each other,
and the link icon jumps to the partner row.

---

## ➕ Add or import transactions

- **Add Transaction** opens the [bulk workspace](bulk-workspace.md) on a **New transaction** form: fill it in
  ([Transaction Form](form.md)), click **Apply**, then **Save All**.
- **Import** opens the workspace with the **Import Wizard**, which reads the files exported by your broker.

<div class="lf-screenshot-carousel" data-carousel="transactions-add" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title="Buy"
         alt="The New transaction form for a Buy">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="transactions" data-name="form-modal-dividend" data-title="Dividend"
         alt="The New transaction form for a Dividend">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="transactions" data-name="form-modal-transfer" data-title="Asset Transfer"
         alt="The New transaction form for an Asset Transfer">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-step1" data-title="Import"
         alt="Import Transactions at its Upload step: the drop zone for the broker's reports and Next: Select Files">
</div>

→ **[Transaction Form](form.md)** · **[Import from Broker](import/index.md)**

---

## ✏️ Edit, clone or delete transactions

- **One row**: right-click it (on a phone, press and hold it), or use its row actions: **View**, **Edit**, **Clone**,
  **Split pair** or **Delete**. The same menu opens the guide of the transaction's type, selects the row and copies
  the cell or the row.
- **Several rows**: tick them, then choose **Edit**, **Clone** or **Delete** in the selection bar above the table.
  When you scroll down, the bar moves to the bottom, above the pages.

You only see the actions your role on that broker allows. Each action says how many rows it acts on: **Edit** and
**Delete** leave out the rows of brokers where you are only a Viewer.

Each of these opens the bulk workspace, and nothing changes before **Save All**. Editing or deleting one side of a
linked pair brings its partner along. Deleting a transaction that has linked charges first asks what to do with them:
see [Linked charges](#linked-charges).

**Clone** keeps the original date: it is how you re-record a historical row, for example under another type. Cloning a
transaction copies its linked charges too ([Clone](linked-charges/list.md#clone)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="Bulk workspace with a cloned transaction row">
</div>

### 📋 Copy rows

Tick the rows and open **Copy** in the selection bar: **Copy N rows** or **Copy N rows with header**. It copies every
row you ticked, on other pages too, as text for a spreadsheet, with the values as the screen shows them, except
the numbers: the table shows them short (money with its currency's decimals, other numbers with 2, and the first 2
significant digits of a smaller number: 0.026 for 0.02600996), and **Copy** copies every digit.

On a phone **Copy** is in the bar at the bottom, and the menu of a ticked row offers it too.

---

## 🔗 Link or unlink a pair {: #link-pairs }

Some operations are two linked transactions: see [Paired transactions](form.md#composite-transactions). Both actions
ask for confirmation, then save at once, without the workspace.

- **Link**: tick two single rows that belong together and click **🔗 Promote pair**. Two **Adjustments** become an
  **Asset Transfer** (same asset, two brokers, opposite quantities); a **Withdrawal** and a **Deposit** become a **Currency Exchange** (same broker, two currencies)
  or a **Cash Transfer** (two brokers, same currency and amount).
- **Unlink**: **Split pair** on a linked row turns it back into two single rows.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="promote-merge-modal" alt="The Promote to Cash Transfer dialog: the descriptions of the two rows side by side, the combined text below with its count out of 500, and the All left, combine and All right buttons" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Where the two rows differ, the dialog asks what to keep; each row keeps its own date. **Confirm promotion** waits
until the description fits in 500 characters.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="action-modal" alt="The Unlink this pair? dialog: the Asset Transfer pair before, and the two Adjustments it becomes after, with their dates, quantities, brokers, tags and descriptions" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The two halves of a split **Asset Transfer** do not weigh the same. The receiving **Adjustment** keeps its cost; the
sending one takes the units out without a value, so their cost counts as a realized loss on its broker (see
[Outgoing Adjustments](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments)).

---

## 📎 Linked charges {: #linked-charges }

A **Fee** or a **Tax** can be linked to the transaction it was paid for. In the list a transaction's charges fold under
it, behind the badge **N charges**; the selection bar links, unlinks and deletes them.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open"
         alt="The Transactions list with a Buy's charges open under it: the 2 charges badge after its type, and the Fee and the Tax below, each marked ↳">
</div>

→ **[Linked charges](linked-charges/index.md)** · the list's gestures: **[In the list and the workspace](linked-charges/list.md)**

---

## 🔁 Relink events {: #relink-events }

Find the dividends, interest payments and adjustments that lost their event, and link them again.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="relink-events-modal"
         alt="The Relink events window with its three groups, With one event, Without an event and Several events: each row holds the transaction, its date and movement, the event found and the action">
</div>

→ **[Relink events](relink-events.md)**

---

## 🧰 The bulk workspace {: #bulk-workspace }

Prepare many changes in a grid of draft rows and save them together.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner"
         alt="Bulk workspace with the amber banner of fields to verify unfolded, one entry per row with its reason, above the imported rows">
</div>

→ **[The bulk workspace](bulk-workspace.md)**

---

## 🧭 Contextual guides

The Transactions page, the **Add Transaction** form, the bulk workspace and the
[Import Wizard](import/how-to/index.md#guided-first-import) each have a short guide. A guide starts only when its screen is
ready, and never edits a draft or presses a button for you. In the workspace it shows one notice at a time, closed
with **Got it**.

Replay any guide from [Settings → Preferences → Onboarding and guides](../settings/preferences.md#onboarding-and-guides).

---

## 🔗 Related

* 📝 **[Transaction Form](form.md)** — fields and transaction types
* 📥 **[Import from Broker](import/index.md)** — the BRIM import workflow
* 📖 **[Transaction Types](../../financial-theory/instruments/transaction-types/index.md)** — the financial theory behind each type
