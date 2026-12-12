# 🏦 4. Import Your First Statement (Create Broker & Assets On-the-Fly)

Your dashboard is still empty, whether you land there directly or after the welcome screens.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="empty-state" alt="The Dashboard of a new account, with no transactions yet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The fastest way to fill it is to import your transaction history. No need to set up brokers or assets first: the
Import Wizard creates them as it goes.

---

## 📋 Steps

1. **Open the Import Wizard**: on the **[Transactions](../transactions/index.md)** page, click **Import**
   (:material-file-upload:). A broker's detail page has the same button, with that broker already selected.

2. **Upload your statement**: drop your broker's report (`.csv`, `.xlsx` or `.xls`) into the wizard and assign it to
   its broker; **Create new** if the broker does not exist yet. Every report you upload is kept, in
   **[Files & Uploads](../files/index.md#broker-reports)**: next time, skip this step and tick the report in the next.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1" alt="Wizard Upload Step" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

3. **Select files and parse**: tick the reports to import. Each one gets its broker's parser; change it per file if
   needed, **Generic CSV** for an unknown layout. LibreFolio reads every row and sums up what it found:
   transactions, securities, issues and likely duplicates.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3" alt="Wizard Parse Step" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

4. **Review and import**: match each security to your asset library, or create it **on the fly** with the details
   read from the statement. Likely duplicates arrive unticked; rows dated before the broker's opening date are left
   out. More in **[Asset Mapping](../transactions/import/index.md#asset-mapping)**.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution" alt="Wizard Review Step: Asset Resolution" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

5. **Save from the bulk editor**: **Import N transactions** moves the ticked rows into the bulk editor, not saved
   yet. Give them a last look, then click **Save All**.

??? note "🧩 Extra steps — only when your files need them"

    The wizard adds a step only when your files call for it; a clean single-file report skips them
    all:

    - **Unify assets** — the same security appears under different names or codes.
    - **Corrections** — some rows could not be fully read.
    - **Duplicates** — the same movement is in two files you import together.
    - **[Align with the bank](../transactions/import/how-to/align-with-the-bank.md)** — after **Review**, for a bank
      whose files state its balances, such as Danske Bank or Crédit Agricole, when they differ from LibreFolio's.

    See **[Steps that appear only when needed](../transactions/import/how-to/extra-steps.md)**.

The first time you open the wizard, a guide walks you through the steps your files need; it never clicks or saves
for you (see **[Guided First Import](../transactions/import/how-to/index.md#guided-first-import)**).

For the full walkthrough see **[How to Import Transactions](../transactions/import/how-to/index.md)**; for the
supported brokers and file formats see **[Import from Broker](../transactions/import/index.md)**.

---

## 📈 Back to the Dashboard {: #5-back-to-the-dashboard }

Go back to the **Dashboard**: your portfolio value, your allocation (by type, sector and geography) and your
performance history are filled in.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="The Dashboard with a portfolio in it: the period cards at the top, Cash Balances, the Portfolio Growth chart and the Asset Allocation donut" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 Related

- 🧙 **[How to Import Transactions](../transactions/import/how-to/index.md)** — Every step of the wizard

<nav class="lf-step-nav" markdown>
[← 3. Welcome Setup & Quick Tour](welcome.md){ .lf-step-nav__prev }
[What's Next? →](index.md#6-whats-next){ .lf-step-nav__next }
</nav>
