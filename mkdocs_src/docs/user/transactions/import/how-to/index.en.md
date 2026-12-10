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

Four steps are always there; the others appear only when your files need them, and the progress
bar shows only the steps of the current import.

| Step | When you see it |
| :--- | :--- |
| 1 · **[Upload](upload.md){: #wrong-broker }** | Always |
| 2 · **[Select Files](select-files.md)** | Always |
| 3 · **[Parse](parse.md)** | Always |
| 🧬 **[Unify assets](extra-steps.md){: #only-when-needed }** | The same security appears under more than one name or code |
| 🔧 **[Corrections](extra-steps.md)** | The importer recorded rows it could not fully understand |
| 🧹 **[Duplicates](extra-steps.md)** | The same movement is in two of the files you import together |
| 4 · **[Review](review.md){: #review }** | Always |
| ⚖️ **[Align with the bank](review.md)** | Report sets only, when the bank's figures differ from LibreFolio's |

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
