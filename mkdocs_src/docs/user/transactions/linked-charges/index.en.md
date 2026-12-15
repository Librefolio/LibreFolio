# 📎 Linked Charges

A **linked charge** is a **Fee** or a **Tax** that says which transaction it was paid for: the commission on a
purchase, the tax withheld on a dividend. It stays a transaction of its own, with its own date, amount and currency;
the link only says what it belongs to.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open" alt="The Transactions list with a Buy's charges open under it: the 2 charges badge after its type, and the Fee and the Tax below, each marked ↳" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🎯 Why link a charge {: #why }

LibreFolio puts a linked charge where it belongs, whatever the charge's date:

- linked to a **Buy** or a **Sell**, on the lots that trade opened or closed;
- linked to a **Dividend** or an **Interest**, on the lots that earned it.

You see it in the lot's **Fees**, **Taxes** and **Net P&L** ([Positions](../../dashboard/positions/index.md)). On a
**Deposit** or a **Withdrawal**, which have no asset, the link keeps the charge with its transaction and adds it to
the form's total ([Read the total](form.md#total)).

A charge without a link is placed by its date: on the operations of that day or of the day before, or else spread over
the lots of that asset you hold on that broker.

!!! example "A commission charged two days later"

    You buy 10 shares on 3 March for 1,000.00 EUR. The broker charges the 2.00 EUR commission on 5 March.

    - **Linked** to the Buy: the 2.00 EUR goes on the lot of 3 March. Its net P&L is the gain minus 2.00 EUR.
    - **Not linked**: no trade on 4 or 5 March, so the 2.00 EUR is spread over every lot of that asset you hold
      on that broker.

---

## 🧩 What can be linked to what {: #what-fits }

| | |
|---|---|
| **Charges** | **Fee** and **Tax** |
| **Transactions that can have charges** | **Buy**, **Sell**, **Dividend**, **Interest**, **Deposit**, **Withdrawal**, **Reward** |
| **Must match** | The broker, and the asset (or no asset, when the transaction has none) |
| **Free** | The date, the currency, the amount and the note |

A transaction can have any number of charges, of both types. A charge belongs to one transaction only.

??? info "Rows that cannot be linked"

    - **A side of a transfer or an exchange** can neither have charges nor be one. Split the pair first
      ([Link or unlink a pair](../index.md#link-pairs)).
    - **A charge without an asset** cannot join a transaction that has one. Clone the charge with that asset, then
      link the copy.

---

## 📥 Charges from an import {: #import }

Most importers link each fee and tax to its trade, dividend or interest by themselves. In the import review a charge
shows **↳** before its type, and its transaction shows **N charges**
([How to import](../import/how-to/index.md)).

When the broker's file does not say which transaction a charge belongs to, the charge arrives on its own. Link it
from the list ([In the list and the workspace](list.md#link)). Each broker's page says what its importer links.

Importing a file again finds its saved rows as already imported, and adds no link to them: link those charges from
the list in the same way. When a pair cannot be linked, the greyed-out **Link** says why.

---

## 📚 In this section

- 📝 **[In the form](form.md)** — add, link and unlink the charges of one transaction, and read its total.
- 📋 **[In the list and the workspace](list.md)** — see the charges under their transaction, link, unlink, delete.
- ⚠️ **[When a change breaks a link](changes.md)** — the windows that ask before a change would leave a charge
  without its transaction.
