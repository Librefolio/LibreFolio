# 🧰 The bulk workspace {: #bulk-workspace }

The workspace is a grid of draft rows, marked **new**, **edit** or **del**, where you prepare changes before writing
them. Nothing is saved until **Save All**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="The workspace holding one new row, an Asset Transfer with its From and To halves, under the toolbar with Search & add, Max Δ days, Import and Add Row, and Validate now, valid and Save All at the bottom" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ✍️ Prepare and save

1. Add rows with **Add Row** or **Import**, bring saved ones in with **Search & add**, or edit the rows you opened
   from the list.
2. Fix the problems listed at the top under *Validation errors were found*: a click takes you to the row. With many
   rows, automatic checking pauses: press **⚡ Validate now**.
3. Click **Save All**: everything is written at once.

**Reset All** brings every edited row back to what is saved. **Cancel** closes the workspace, asking first if you have unsaved
changes.

### 🔍 Search & add {: #search-add }

**Search & add** opens your saved transactions, with the filters of the list, so you can change several rows found in
different places in one **Save All**. A pair comes in whole: tick one half and its partner follows.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="picker-modal" alt="The Select transactions to add window over the workspace: the saved transactions with their checkboxes and filters, and Add 0 at the bottom" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## ✏️ Act on one row

Each row has its own actions:

- **Edit row** and **Clone row**;
- **Mark for deletion**: a saved row is deleted at **Save All**, and **Restore** takes it back; a new row just leaves
  the workspace;
- on a saved row, **Remove from batch** takes it out of the workspace, and **Reset row** undoes your changes.

**Split pair** on a linked row splits the pair. On a saved pair the split waits for **Save All**: the workspace counts it
(*1 split queued*), and **Undo** on the row drops it.

A pair is one row in the workspace, and it is deleted whole. To delete one side only, split the pair first.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-delete-pair-modal" alt="The workspace with an Asset Transfer pair as one row marked del, its From and To halves stacked in each cell, and the notice To delete only one side, first use Split to unlink the pair" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## ☑️ Act on ticked rows

Tick rows to show the selection bar at the top of the table; it moves to the bottom when you scroll. It offers
**Reset selected**, **Link the charges**, **Unlink the charges**, **Delete selected** and, for a matching pair,
**🔗 Promote pair**, each with the number of rows it takes.

- An action that does not apply to the ticked rows is not shown.
- One that applies but is blocked is shown off, and says why: **Promote pair**, for instance, when one of the two
  rows still has linked charges.

---

## 🔀 Merge the two halves of a transfer

When two rows look like the two halves of one transfer or exchange, a green banner offers to **Merge** them. When it
proposes more than one pair, **Merge all (N)** merges them in one go.

The banner proposes two halves at most **Max Δ days** apart: the slider above the grid goes from 0 to 14 days, 3 at
first, and keeps your choice until you close the browser tab.

Where the two rows have a different description or different tags, one choice applies to every pair:

- **All left**: the description and tags of the first row, as the banner lists it;
- **All right**: those of the second row;
- **Combine** (default): both descriptions and the tags of both rows.

!!! example "Combine"

    The withdrawal reads *Monthly savings* with tag `pac`; the deposit reads *From bank* with tag `transfer`. With
    **Combine** the transfer keeps both descriptions and both tags.

When the other half is already saved but not in the workspace, the 💡 button, above the grid and in the row's menu,
offers to add it. Once it is in, the banner offers the pair.

??? info "A combined description longer than 500 characters"

    A description holds at most 500 characters. With **Combine**, a pair whose two descriptions together go past it
    is not merged, and a message says how many pairs were left. Merge them one by one with **Merge**, where you can
    shorten the description.

??? info "Suggestions you have not looked at"

    If you never opened the 💡 list or clicked the green banner, **Save All** asks first: **Show the suggestions**
    brings them into view, **Save anyway** goes on. Once you have looked, it does not ask again until you close the
    workspace.

---

## 🚦 Banners after an import

After an import, banners above the grid list what to check before **Save All**:

| Banner | What it means | What **Save All** does |
|---|---|---|
| **Red** | Rows the importer did not fully understand | Stays disabled until you complete them |
| **Amber** | Fields derived automatically, to verify | Asks you to **Review** them or **Save anyway** |
| **Amber, dates** | Rows dated before 1 January 1900, usually a typo. It lists rows you wrote by hand too | Asks once for all of them (*Yes, the dates are right*) |
| **Amber, splits** | Rows that may be stock splits (Revolut and Trading212) | Link a Split event to each, or create it from the banner ([Revolut](import/revolut.md#stock-splits)) |

Click a banner to unfold its list, then an entry: the grid turns to that row's page and highlights it. If your column
filters hide the row, a message tells you so.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner" alt="Bulk workspace with the amber banner of fields to verify unfolded, one entry per row with its reason, above the imported rows" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📎 Linked charges in the workspace {: #bulk-linked-charges }

A transaction's charges sit under it and are saved with it, in the same **Save All**. Linking, unlinking and deleting
work as in the list ([In the list and the workspace](linked-charges/list.md)). A change of type, broker or asset that
would break a link asks first ([When a change breaks a link](linked-charges/changes.md)).

---

## ↩️ After saving

After a save, a **Promote pair** or a **Split pair**, the Transactions page clears its selection, since those rows may
have changed; closing or cancelling keeps it. If a **Promote pair** or a **Split pair** is refused, nothing changes: an
error message says why, and the confirmation stays open.

---

## 🔗 Related

- 💸 **[Transactions](index.md)** — the list and its actions
- 🔗 **[Link or unlink a pair](index.md#link-pairs)** — promote or split a pair from the list
- 📥 **[How to import](import/how-to/index.md)** — the import wizard that fills the workspace
