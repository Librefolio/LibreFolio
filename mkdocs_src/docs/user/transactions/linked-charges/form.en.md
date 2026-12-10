# 📝 Linked Charges in the Form

The [transaction form](../form.md) shows the links of a transaction and of a charge. You change them in the
[bulk workspace](../bulk-workspace.md); **Save All** writes them with the rest. A transaction opened from the list
is read-only: you see its links and move between them.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-charges" alt="The form of a Buy with its Fee and Tax listed under Linked charges, and the Total charged line that adds them to the amount" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💳 Add the charges of a transaction {: #add }

The form of a **Buy**, **Sell**, **Dividend**, **Interest**, **Deposit** or **Withdrawal** has a **Linked charges**
section.

1. Click **+ Fee** or **+ Tax**.
2. Type the amount. It is in the transaction's currency unless you pick another.
3. Add a note if you like, such as *Tobin tax*.
4. Click **Apply**, then **Save All**.

The new charge takes the transaction's broker, asset and date. A charge without an amount shows *Enter the amount of
this charge*, and **Apply** waits.

To attach a charge you already have, click **Link an existing charge…**. It lists the Fees and Taxes of the same broker
and asset that are not linked yet. In the workspace it also lists the unsaved rows, named by their row, and the charges
you unlinked there; it leaves out a row marked for deletion or linked to another transaction. Picking a row moves it
under this transaction: it is never copied.

!!! example "A purchase with a commission and a tax"

    You buy shares for 1,000.00 EUR. The broker charges a 2.00 EUR commission and a 1.00 EUR transaction tax.

    Add **+ Fee** with *2.00* and **+ Tax** with *1.00*. Under the list the form reads **Total charged 1,003.00 EUR**.

---

## 🧮 Read the total {: #total }

Under the charges, a read-only line adds them up:

| Transaction | Line | Sum |
|---|---|---|
| **Buy**, **Withdrawal** | **Total charged** | the amount plus its charges |
| **Sell**, **Dividend**, **Interest**, **Deposit** | **Net received** | the amount minus its charges |

There is one figure per currency: a charge in another currency is never converted. In the example above, a tax of
1.00 USD would show **1,002.00 EUR** and **1.00 USD**.

---

## 🔗 Link a charge to its transaction {: #link }

The form of a **Fee** or a **Tax** has a **Linked to** section: the transaction it belongs to, with its type, number,
date and amount.

- **Link to a transaction…** appears on a charge without a link. Pick a transaction of the same broker and asset. The
  section shows *Will be linked when saved*; **Undo** drops the choice.
- In the workspace the list also has the rows not saved yet, named by their row, such as *row 3*. It leaves out the
  transactions you marked for deletion or changed there. Once linked, the charge and that new transaction keep the
  same broker and asset.

---

## ✂️ Unlink or delete a charge {: #unlink }

- **Unlink** takes a charge out of its transaction. It stays a transaction of its own.
- **Delete** deletes it. A charge you are still typing has only **Delete**.

Both are in **Linked charges** on the transaction, and **Unlink** also in **Linked to** on the charge. Nothing is
saved before **Save All**.

---

## 👁️ Move between a transaction and its charges {: #open }

**Open** (the eye) on a charge, or on its transaction in **Linked to**, shows it in the same window. Going from a charge
to its transaction highlights the charge in the list. If you changed something, the form asks first whether to
discard it.

From the Transactions list the window stays read-only. In the workspace, **Open** also:

- brings that transaction in as a row, ready to edit. Bringing it in is not a change: closing the workspace afterwards
  asks nothing;
- asks first whether to restore a transaction marked for deletion;
- moves between rows not saved yet.

---

## 🔗 Related

- 📎 **[Linked charges](index.md)** — what they are and why to link them
- 📋 **[In the list and the workspace](list.md)** — link and unlink several rows at once
- ⚠️ **[When a change breaks a link](changes.md)** — changing the type, broker or asset of a linked row
