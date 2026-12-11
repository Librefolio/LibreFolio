# 🧙 How to Import Transactions

The **Import Wizard** turns the reports you download from your broker into transactions. You check
what it read and settle its doubts; nothing is saved until you press **Save All**.

---

## 🚀 Step-by-Step Guide

1. Export a transaction report from your broker: its page in **[Supported Brokers](../index.md)** says
   which file.
2. On the **[Transactions](../../index.md)** page, click **Import** (:material-file-upload:).
3. Drop the report into the wizard, assign it to its broker and follow the steps below.
4. Click **Import N transactions**: the rows open in the bulk workspace, not saved yet.
5. Give them a last look and click **Save All**.

---

## 🧙 The Import Wizard Steps

Four steps are always there; the others appear only when your files need them, and the progress bar shows only the
steps of the current import. Each step page ends with a bar to the step before and the step after.

### 📤 1 · Upload {: #wrong-broker }

Drop your reports and assign each to its broker; a report uploaded before can be reused without this step.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1"
         alt="Import Transactions at its Upload step, the first of Upload, Select Files, Parse and Review: the drop zone for the broker's reports and Next: Select Files">
</div>

→ **[Step 1: Upload](upload.md)**

### 🗂️ 2 · Select Files

Tick the reports to import, grouped by broker, and check the plugin that reads each one.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step2"
         alt="The Select Files step: one panel per broker, each with its uploaded report, the Plugin, Date and Status columns, and the Parse button">
</div>

→ **[Step 2: Select Files](select-files.md)**

### 🧠 3 · Parse

LibreFolio reads every row and sums up what it found: transactions, assets, issues and likely duplicates.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3"
         alt="The Parse step after one file: the progress bar, the file's row with its counts, and the summary of transactions, assets to resolve, issues, fields to fill and likely duplicates">
</div>

→ **[Step 3: Parse](parse.md)**

### 🧩 Steps Only When Needed {: #only-when-needed }

**Unify assets** when the same security appears under more than one name or code, **Corrections** when the importer
recorded rows it could not fully understand, **Duplicates** when the same movement is in two of the files you import
together.

<div class="lf-screenshot-carousel" data-carousel="import-extra-steps" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="brokers" data-name="import-wizard-assets-step" data-title="Unify assets"
         alt="Import wizard — Unify Assets step with a proposed group">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-fix-step" data-title="Corrections"
         alt="Import wizard — Corrections step with flagged rows">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-duplicates-step" data-title="Duplicates"
         alt="Import wizard — Duplicates step with a cross-file pair">
</div>

→ **[Steps that appear only when needed](extra-steps.md)**

### 📦 4 · Review {: #review }

Match each security to your asset library, tick the rows to import, then **Import N transactions**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution"
         alt="The Review step with Resolve Assets open, 1 asset unresolved: a card per security read from the report, AAPL, TSLA and NVDA matched to an asset of the library, UNETF with an empty search field">
</div>

→ **[Step 4: Review](review.md)**

### ⚖️ Align with the Bank, When Needed

For a bank whose files state its balances, LibreFolio compares them with what it will hold and proposes the
corrections.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step"
         alt="Align with the bank for a Danske Bank set: the Starting point, After the gap and End-of-period check cards above two gap_fix corrections, a Deposit and a Withdrawal">
</div>

→ **[Align with the bank](align-with-the-bank.md)**

---

## 🧭 Guided First Import {: #guided-first-import }

The first time you open the wizard, a guide bubble walks you through it:

- its **Step N of M** counts only the steps you see; the tips for optional steps wait for an import
  that needs them;
- it only points: it never clicks, uploads or edits for you;
- it ends by highlighting **Save All**, without pressing it;
- **X** skips only the current tip.

To see it again, choose **Replay at next trigger** for the **Import guide** in
**[Settings → Preferences → Onboarding and guides](../../../settings/preferences.md#onboarding-and-guides)**:
it starts with your next import.

---

## 🔗 Related

- 🏦 **[Supported Brokers](../index.md)** — which file to export
- 🛠️ **[Import Wizard internals](../../../../developer/frontend/components/features/import-wizard.md)** — for developers
