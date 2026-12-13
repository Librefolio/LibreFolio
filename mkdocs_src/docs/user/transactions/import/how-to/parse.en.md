# 🧠 Step 3: Parse

LibreFolio reads each file, checks it and sums it up in a table:

| Column | What it counts |
| :--- | :--- |
| 📊 | Transactions read |
| 🏦 | Securities found |
| ✗ | Securities not matched to your assets yet — you match them in **Review** |
| 🔴 | Validation issues: rows that could not become transactions |
| 🔧 | Fields to fill in before saving (red when one blocks the save) |
| ⚠️ ℹ️ | Two numbers: warnings (amber) need a look, such as skipped rows; notes (blue) explain a choice the importer made, with nothing to fix |

The tiles below the table count what will really be imported; **View All**, or **View Detail** in
a row's **⋮** menu, opens the details, with the warnings and the notes listed apart.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3" alt="Wizard Step 3: Analysis" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Warnings and notes**: **Continue** lists the warnings first, then the notes; read them, then
  click **Continue anyway**. A warning about rows the importer left out, because it does not
  know or cannot read them, has a link to open an issue on GitHub.
- **A file failed**: a banner says why. Fix its plugin in **Select Files**, then parse again.
  **Re-parse all** is in the analysis only once at least one file was read; if none was, go back to
  **Select Files** and click **Parse (N)**.

<nav class="lf-step-nav" markdown>
[← Step 2: Select Files](select-files.md){ .lf-step-nav__prev }
[Steps that appear only when needed →](extra-steps.md){ .lf-step-nav__next }
</nav>
