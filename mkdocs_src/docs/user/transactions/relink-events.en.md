# 🔁 Relink events {: #relink-events }

A dividend, an interest payment or an adjustment can be linked to the asset's **event**: the dividend the provider
announced, a split… **Relink events** finds the transactions that have no event and proposes the one to link.

A transaction loses its event when [changing an asset's currency](../assets/create-edit/edit.md#changing-the-currency)
deletes it. A dividend you booked before its event was downloaded never had one.

---

## 🔗 Link the events

1. On the **Transactions** page, click **Relink events** in the toolbar above the table.
2. Read the three groups (below): each row pairs a transaction with the event it could take.
3. **Link** a row, **Choose event** when there are several, or **Create event** when there is none.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="relink-events-modal" alt="The Relink events window with its three groups, With one event, Without an event and Several events: each row holds the transaction, its date and movement, the event found and the action, Link, Create event or Choose event" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The window lists your **dividends, interest payments and adjustments** that have an asset and no event, on the brokers
where you are at least an Editor, newest first. Nothing is linked until you click.

| Group | Meaning | What you can do |
|-------|---------|-----------------|
| **With one event** | Exactly one event of the same asset, on the same day, of the matching type | **Link** the row, or **Link all** |
| **Without an event** | The asset has no such event on that day | **Create event** (or **Create all**): enter its value; the event is created and the row linked |
| **Several events** | More than one candidate | **Choose event**: pick one from the list, then **Link** |

A group with no transaction is not shown. Each row's action is also in the menu of a right-click on the row (on a
phone, press and hold it).

!!! example "A dividend of 12 March"

    You booked a dividend of 25.00 EUR on 12 March. The asset has a dividend event dated 12 March: the row is in
    **With one event**, and **Link** joins them.

---

## ☑️ Act on several rows

- **Link all** and **Create all** act on the rows the group's filters leave, and say how many.
- To act on some rows only, tick them in the first two groups. The bar above the tables shows **Link** and
  **Create event**, each with the number of rows it takes.
- Linked rows leave the list. The other ticked rows stay ticked, so after **Link** the bar still offers
  **Create event** for the rest.

When you scroll the window down, the bar moves to the bottom; **Esc** there clears the selection and leaves the window
open.

??? info "When a link is refused"

    - **Link all** links its rows in a single save: if any is refused, none is linked.
    - After **Create event**, a row is linked only when its day then has exactly one event for it. A row that ends up
      with several waits for **Choose event**.
    - If the link is refused, the events stay created and the rows appear under **With one event**, ready for
      **Link**.

---

## 📅 The event must be on the same day

A candidate is proposed only if it is **on the same day** as the transaction, for the same asset, and of the matching
type: a dividend with a dividend, an interest payment with an interest or a maturity settlement, an adjustment with a price adjustment or
a split.

!!! example "A dividend credited two days later"

    Your broker credited the dividend on **12 March**; the event is dated **10 March**. The row is in **Without an
    event**, with the event *to create*. To use the event of 10 March instead, open the transaction and pick it yourself
    in **Linked Event** ([Transaction form](form.md)).

---

## 🔗 Related

- 💸 **[Transactions](index.md)** — the list, its filters and its actions
- ✏️ **[Changing the currency](../assets/create-edit/edit.md#changing-the-currency)** — what deletes an asset's events
