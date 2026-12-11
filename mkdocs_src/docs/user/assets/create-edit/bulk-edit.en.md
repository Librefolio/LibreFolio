# 🧺 Edit several assets at once {: #bulk-edit }

To give the same type, status or link to a whole group of assets, select them instead of opening each one.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="bulk-edit-modal" alt="The Edit selected window open over the Assets table, with several assets ticked"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. On the **Assets** page, switch to the **table** view and tick the assets. They can sit in any of the three tables
   (yours, other users' and watched ones); the selection adds them up. The card view has no selection.
2. In the selection bar at the bottom of the screen, click **Edit selected (N)** (on a narrow screen, just
   **Edit**).
3. The **Edit N assets** window opens on the **Fields** step.

---

## 🧩 Step 1: Fields {: #bulk-edit-fields }

Every field starts on **Leave as is** and says what the selected assets hold now, with counts: the types as badges
(*ETF ×3*, *Equity ETF ×1*…), **Active** and **Benchmark** as *Yes ×4* and *No ×1*, how many have an icon.

| Zone | Fields |
|---|---|
| **Details and classification** | **Icon** (click the circle to pick one), **User URL** and **Type**, the same menu as in [the asset form](index.md#choosing-the-asset-type) |
| **Price and status** | **Units per single price** (a whole number from 1), **Active** and **Benchmark** (**Leave as is**, **Yes**, **No**) |

A field you touch gets a **modified** chip and a line telling for how many assets it changes (*Changes for 4 of 5 · 1
already have it*). Its **Undo** puts it back to **Leave as is**; **Undo All**, in the title bar, does it for every
field.

The value you choose is the same for all the assets, and **only what changes is sent**: an asset that already has it
is left out. **Continue to summary** turns on as soon as at least one asset would change.

??? info "Removing an icon or a link"

    An empty **User URL**, or no icon chosen, means **Leave as is**. To take an icon or a link away from the assets
    that have one, use **Remove icon** or **Remove URL**. Choosing an icon takes an icon removal back; for a link,
    press the button again or use **Undo**.

??? info "What is not in this window"

    The name, the currency, the identifiers, the provider, the description and the sector and country distributions:
    use the [asset's own form](edit.md).

## ⚡ Validate now {: #bulk-edit-validate }

**⚡ Validate now** is optional: it asks LibreFolio what would happen, without saving anything. The answer appears at
the top of the window; when there is nothing to report, nothing appears.

- 🟥 **Blocks** stop the save. The only block is **"Index" does not accept transactions**, with the assets that
  have them. The field gets a **blocked** chip.
- 🟧 **Warnings** never stop the save. The only warning is a **family change**, for example crowdfunding → ETF:
  allowed, but unusual.

Each banner offers **Remove from the edit**, which takes those assets out of this change. A warning also offers
**That's fine**, which closes it. Changing any field, or the assets, discards the answer.

## 📋 Step 2: Summary {: #bulk-edit-summary }

**Continue to summary** runs the same check by itself and shows what will change: how many assets, how many per
field, and a table with one row per asset, **before → after**. A warning still open turns its row amber; a block,
red, and turns **Save** off. On a phone each asset is a card.

1. Read the summary. **Back** returns to the fields as you left them.
2. Click **Save N assets**: everything is sent at once, and the save is **all or nothing**.

!!! example "A save that stops"

    You save 5 assets, but one was deleted meanwhile. **Nothing is saved**: a red banner says *no asset was changed*
    and names that asset. Take it out of the edit and save the other 4.

After a successful save, a message tells how many assets and fields were updated, and the list reloads. The window
stays open on the summary with a green **✓ Saved**, and your selection stays, so you can go **Back** and change the
same assets again. Closing the window without saving changes nothing and keeps your selection.

---

## 🔗 Related

- 🛠️ **[Edit an asset](edit.md)** — the fields this window does not have
- 🗂️ **[Choose the asset type](index.md#choosing-the-asset-type)** — the type menu
