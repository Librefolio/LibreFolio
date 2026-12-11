# 🧩 Steps that appear only when needed {: #only-when-needed }

Depending on what **Parse** finds, up to three steps can come before **Review**, in this order.
Open the one the wizard shows you:

??? abstract "🧬 Unify assets — when the same security appears under more than one name or code"

    Your files describe the same security more than once — under two names or codes, or in two files.
    Unify it here, or it becomes two assets with its transactions split between them.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-assets-step" alt="Import wizard — Unify Assets step with a proposed group">
    </div>

    Each card is one security: a **solid green** border means unified, **dashed amber** means to
    confirm, **grey** means nothing to decide.

    - **Confirm** or **Split** a proposal; merge or separate cards with **⋮** (**Merge with…**,
      **Remove from group**) or by drag and drop.
    - **Click a code badge** to make it the leading code (⭐) — pick the one prices are quoted on; the
      others stay as alternatives.
    - **Rename** with the pencil; a security already in your library (**in archive**) keeps its name.
    - **Continue** waits until no proposal is open: **Confirm all (N)** settles them at once, and
      **Restore automatic grouping** starts over.

??? warning "🔧 Corrections — when the importer recorded rows it could not fully understand"

    The importer recorded rows it could not fully understand — today, rows from
    [Crédit Agricole](../credit_agricole/index.md) and [Danske Bank](../danske-bank/index.md) reports.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-fix-step" alt="Import wizard — Corrections step with flagged rows">
    </div>

    Rows are grouped by question. Give each one an answer:

    - **Correct it**: pick the type and, where it applies, the security and the quantity, then
      **Apply correction**. A fee or tax may belong to **No instrument (broker charge)**.
    - **Split it**: separate the price from the commissions, taxes or accrued interest shown on your
      contract note. Each charge becomes a **Fee** or a **Tax** (accrued interest is a **Fee**)
      [linked to the trade](../../form.md#linked-charges): in the bulk editor it waits under the trade,
      in a closed group whose **N charges** chip opens it
      ([Linked charges in the workspace](../../bulk-workspace.md#bulk-linked-charges)), and it stays linked once
      saved. If you untick the trade in **Review**, or it is unticked there as a duplicate, its charges
      arrive as rows of their own. An import never links rows you saved before.
    - **Keep as recorded**: accept what the importer read.

    **Row N in the file** shows the original line, and **Restore** undoes an answer. **Continue** waits
    for every answer; **Keep the remaining N rows as read** answers all the open ones.

??? note "🧹 Duplicates — when the same movement is in two of the files you import together"

    The same movement is in two of the files you import together, such as a yearly and a quarterly
    statement. Matches with transactions already saved do not open this step: **Review** flags them.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-duplicates-step" alt="Import wizard — Duplicates step with a cross-file pair">
    </div>

    - **File priority**: drag the files into the order you trust and click **Recalculate by priority**.
      Each group keeps the copy from the highest file — never one already saved or waiting in the bulk
      workspace.
    - **Keep**: tick the copies to import, row by row; **Reset defaults** restores the automatic choice.
    - **Compare** shows the copies side by side, differences highlighted.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-nway-compare" alt="N-way compare modal with per-field differences highlighted">
    </div>

    Groups are listed under **Total overlap** (identical copies) and **Partial overlap** (something
    differs).

<nav class="lf-step-nav" markdown>
[← Step 3: Parse](parse.md){ .lf-step-nav__prev }
[Step 4: Review →](review.md){ .lf-step-nav__next }
</nav>
