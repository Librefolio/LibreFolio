# 📥 Broker Transactions

The **Transactions** tab of a broker lists its transactions, newest first, for the date range chosen in the toolbar. To see the whole history, choose **All** there.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="transactions-tab" alt="Broker Transactions Tab">
</div>

Above the list you find **Uploaded Reports**, **View in Transactions** and the column picker. Owners and Editors also get **Import**, **Add Transaction** and, once you tick rows, the bar above the table to edit, clone or delete them. A Viewer sees the table without checkboxes, the uploaded reports and **View in Transactions**.

---

## ➕ Add a transaction

1. Click **Add Transaction**. The transaction workspace opens on a **New transaction** form, with this broker already selected.
2. Pick the **Type** and fill in the required fields — see [Transaction Form](../transactions/form.md).
3. Click **Apply** to place the row in the workspace, then **Save All** to write it.

Nothing is saved before **Save All**: until then you can add more rows, change them or cancel (see [The bulk workspace](../transactions/bulk-workspace.md)).

---

## 🔎 Open, edit or delete transactions

- **Double-click** a row to open it read-only (on a phone, press and hold it and choose **View**).
- Owners and Editors can edit, clone or delete rows here: use the actions of a row, or tick rows and use the bar above the table.
- **View in Transactions** opens the [Transactions](../transactions/index.md) page, filtered on this broker, on the period of the toolbar and on the column filters you set here.

---

## 🧙 Import a statement

**Import** opens the workspace together with the **Import Wizard** (BRIM, the Broker Report Import Module). The wizard reads the files exported by your broker, lets you check every row, and hands the result to the workspace: nothing is written until **Save All**.

- 📥 **[Import from Broker](../transactions/import/index.md)** — supported brokers and formats.
- 🧙 **[How to Import Transactions](../transactions/import/how-to/index.md)** — the wizard, step by step.

The same wizard opens from **Import** on the [Transactions](../transactions/index.md) page.

??? tip "🧩 Your broker is not supported yet — what you can do"

    - **Request a plugin**: open a [plugin request](https://github.com/Librefolio/LibreFolio/issues/new?template=plugin_request.yml) on GitHub and send a masked sample of the broker's export by email, as the form explains (never attach it in public).
    - **Write a plugin**: the [BRIM Plugin Guide](../../developer/architecture/patterns/brim_plugin_guide/index.md) explains the plugin contract, and [Contribute](../../community/contribute.md) the workflow.
    - If imported rows keep looking wrong, the wizard's **Corrections** step links to GitHub so you can report a possible importer bug.

---

## 🗂️ Uploaded reports

**Uploaded Reports** opens the report files stored for this broker:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-modal" alt="The Import Files window of a broker: one uploaded report with its uploader, status, size and upload date, and the Reload and Upload buttons" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>


- **Upload** CSV or Excel files: they are assigned to this broker and listed in the wizard's **Select Files** step. Files you upload together form one set — this is how banks that split an account across several exports, such as Danske Bank, are imported.
- **Preview** or **Delete** a file. Deleting a report never deletes the transactions imported from it.
- Tick several files to **Download** or **Delete** them together: the bar above the table shows each action with the
  number of files it takes. **Delete** counts only the files you may delete, and is not shown when you may delete none.
- Check each file's **Status** and **Report set** badges — see [Report sets](../files/index.md#report-sets).
- **Manage all files** opens the [Files & Uploads](../files/index.md#broker-reports) page, filtered on this broker.

Uploading and deleting reports needs Owner or Editor access to the broker.

??? info "Data from an earlier version"

    A report an earlier version of LibreFolio stored without a broker is not in this list: the person who uploaded it and the administrators find it on the [Files & Uploads](../files/index.md#broker-reports) page.
