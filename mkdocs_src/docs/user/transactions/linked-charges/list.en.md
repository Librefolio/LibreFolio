# 📋 Linked Charges in the List and the Workspace

The [Transactions list](../index.md), a broker's **Transactions** tab and the
[bulk workspace](../bulk-workspace.md) show the charges under their transaction, and link, unlink and delete
them from the selection bar. The gestures are the same; what changes is when they are saved:

| Gesture | Transactions list, broker's **Transactions** tab | Bulk workspace |
|---|---|---|
| **Link**, **Unlink** | At once, after a confirmation window | With **Save All** |
| **Delete** | Opens the workspace; saved with **Save All** | With **Save All** |

---

## 👁️ See the charges {: #see }

Click the **N charges** badge of a transaction to open or close its charges. The workspace groups them the same way.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open" alt="The Transactions list with a Buy's charges open under it: the 2 charges badge after its type, and the Fee and the Tax below, each marked ↳" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

In the list:

- the 🔗 of a charge takes you to its transaction;
- the button in the head of the **Type** column opens or closes the charges of every transaction on the page;
- open charges take no room on the page: a page of 10 rows always shows 10 transactions;
- sort the table, or filter it on the type, and each charge becomes a row of its own, still marked **↳**.

---

## 🔗 Link charges to a transaction {: #link }

1. Tick **one** transaction and the charges that belong to it.
2. Click **Link** in the selection bar.
3. Check what the rows become, and click **Link**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="charges-link-modal" alt="The Link window: the Buy and the free Fee as they are, and below the Buy with the Fee under it, as they will be after the link" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

When the selection cannot be linked, the button is greyed out. Tap it, or reach it with the keyboard, to read why: a
charge on another broker or with another asset, half of a pair, a charge already linked elsewhere, two transactions.

In the workspace you can also link rows not saved yet; the window names them by row, such as *row 3*.

---

## ✂️ Unlink charges {: #unlink }

1. Tick the charges to separate. Ticking a transaction does not tick its charges.
2. Click **Unlink** in the selection bar. Its number says how many of the ticked rows are linked charges.
3. In the list, a window shows each charge and its transaction: click **Unlink**. In the workspace the charges are
   unlinked at once, in the draft.

Each charge stays as a transaction of its own.

In the workspace a saved charge you unlink says **was under #id**: click it to jump to its old transaction. That
transaction's row says **loses N charges**.

---

## 🗑️ Delete a transaction with charges {: #delete }

When you delete a transaction whose charges are not all in your selection, a window asks first:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="charges-delete-modal" alt="The window asked before deleting a Buy with two charges: the Buy and its Fee and Tax, with Cancel, Keep the charges and Delete all (3)" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Keep the charges** — they stay, as transactions of their own;
- **Delete all (N)** — the charges go with it; N counts the transaction and its charges.

From the list either choice opens the workspace with the rows marked, and nothing changes before **Save All**.
**Cancel** opens nothing. In the workspace, **Restore** on the transaction brings its charges back too.

!!! example "Deleting a purchase entered twice"

    You recorded the same Buy of 1,000.00 EUR twice, each with a 2.00 EUR Fee. Delete the copy and choose
    **Delete all (2)**: the copy and its Fee go, the original and its Fee stay.

---

## 🧬 Clone a transaction with charges {: #clone }

**Clone** copies a transaction's charges too, linked to the copy. Cloning a charge alone gives a free copy, linked to
nothing. While the copy and its charges are all new, they share broker and asset: change one and the others follow.

---

## 🔗 Related

- 📎 **[Linked charges](index.md)** — what they are and why to link them
- 📝 **[In the form](form.md)** — the charges of one transaction
- ⚠️ **[When a change breaks a link](changes.md)** — what the workspace asks before a link is lost
