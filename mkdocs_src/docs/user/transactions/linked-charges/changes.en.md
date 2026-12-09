# ⚠️ When a Change Breaks a Link

A charge and its transaction share broker and asset, and only some types can be linked
([what can be linked](index.md#what-fits)). So changing the type, the broker or the asset of a linked
row can leave the link invalid. The bulk workspace then either moves the group together or asks you, at once, in a
window.

Whatever the window, nothing changes before the form's **Apply**, and nothing is saved before **Save All**.

---

## 🧭 What happens {: #overview }

| You change | On | Result |
|---|---|---|
| Date, currency, amount, note | Any row | The link stays |
| The type, to another that can be linked: Fee ↔ Tax, Buy ↔ Sell… | Any row (a saved row offers only these) | The link stays |
| Broker or asset | A new transaction whose charges are all new | [The group moves together](#group) |
| Broker or asset | A new row linked to a saved one | [«Unlink a saved transaction?»](#unlink-saved) |
| The type, to one that cannot be linked | A new row | [«This link cannot stay»](#cannot-stay) |
| Broker or asset | A saved row | Not possible: a saved row keeps its broker and asset |

---

## 🧩 The group moves together {: #group }

While a transaction and its charges are all new rows, they share broker and asset. Change either in the form of the
transaction or of one of its charges, and every row of the group changes too. Each keeps its own date. The form says so
under the broker.

!!! example "Correcting the asset of a new purchase"

    You add a new Buy of *ACME* for 1,000.00 EUR with a new 2.00 EUR Fee. You notice the asset is *ACME B*, not
    *ACME*. Change it on the Buy: the Fee becomes *ACME B* too.

A Buy that becomes a **Deposit** or a **Withdrawal**, which have no asset, takes the asset away from its new charges
too.

---

## 🔓 «Unlink a saved transaction?» {: #unlink-saved }

It opens when you change the broker or the asset of a **new** row linked to a **saved** one. A saved row cannot follow,
so the link would break.

- **Cancel** — the old value comes back.
- **Unlink** — the change applies; the saved rows are unlinked and stay as they are.

The window also gives the way to keep them together: clone the saved rows with the new values, then delete the
originals.

!!! example "A new commission under a saved purchase"

    Your saved Buy of *ACME* has a new 2.00 EUR Fee you just added. You change the Fee's asset to *BETA*. The window
    names the saved Buy: **Unlink** leaves the Buy as it is and keeps the Fee on *BETA*, as a row of its own.

---

## 🚫 «This link cannot stay» {: #cannot-stay }

It opens when a **new** row takes a type that ends the link:

- a linked charge becomes something other than a Fee or a Tax, such as a Deposit;
- a transaction with charges becomes a type that cannot have them, such as an Adjustment;
- a new charge gets an asset while its transaction, a Deposit or a Withdrawal, has none.

The choices:

- **Cancel** — the old type or asset comes back.
- **Unlink** — the change applies; the rows at the other end stay as rows of their own, with their broker, asset and
  date.
- **Delete…** — only when everything at the other end is new. The button names what it deletes, such as **Delete the
  buy** or **Delete the charges (2)**.

---

## 🔁 Transfers and exchanges {: #pairs }

A transaction with linked charges cannot become half of a transfer or an exchange. **Promote pair** and the merge
suggestions stay off for it, and say why. Unlink its charges, or mark them for deletion, and the offer comes back.

---

## 🔗 Related

- 📎 **[Linked charges](index.md)** — what can be linked to what
- 📋 **[In the list and the workspace](list.md)** — unlink and delete from the selection bar
- 🧰 **[The bulk workspace](../index.md#bulk-workspace)** — drafts, checks and **Save All**
