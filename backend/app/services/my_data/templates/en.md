# LibreFolio — the data of $username

Downloaded on $date (UTC). These are your data in files you can open anywhere, and import back into LibreFolio one by
one, on this instance or on another.

## What is here

| Folder or file | What it holds |
|---|---|
| `account/` | Your profile, your settings, your plugin settings and the asset data you corrected by hand. To read, not to import. |
| `brokers/<broker>/transactions.csv` | Every transaction of one broker you can see. |
| `brokers/<broker>/reports.zip` | The reports uploaded to that broker, as they were. Only for the brokers you own. |
| `assets/<asset>/prices.csv`, `events.csv` | The prices and the events (dividends, splits) of each asset in your transactions. |
| `fx/<pair>/rates.csv` | The exchange rates between the currencies of your data. |
| `files/` | The files you uploaded. |
| `MISSING.txt` | Only when a file was deleted during the download: the names of those not here. |

A folder without a file means there was nothing to write.

## How to import it back

Start from the transactions: they need their broker, and the import helps you create the assets.

**Transactions.** Create the broker, then open **Transactions**, **Import**, choose its `transactions.csv` and the
**Generic CSV** plugin. Fees and taxes come back linked to their operation, and currency exchanges as pairs.
Guide: https://librefolio.github.io/LibreFolio/user/transactions/import/generic-csv/

> Import either `transactions.csv` or the reports of the same broker, not both: they hold the same operations.

**Two assets with the same code.** When two assets of a file share the same ISIN or symbol, the first one keeps it. The
second one is written with its next code (`asset_symbol`), or with its name alone (`asset_name`): check which asset the
import proposes for it.

**Moves between two brokers.** A file is one broker, so each move is split in two: units leave one file and enter another
as `ADJUSTMENT`, cash as `WITHDRAWAL` and `DEPOSIT`. Import both brokers, then link the halves with the suggestions of the
bulk workspace.
Guide: https://librefolio.github.io/LibreFolio/user/transactions/bulk-workspace/

**Reports.** Extract `reports.zip` and import a report as you did the first time, with its broker's plugin.
Guide: https://librefolio.github.io/LibreFolio/user/transactions/import/

**Prices and events.** Open the asset, **Edit Prices & Events**, choose the tab, then **Import CSV**. When the asset has a
provider, the events that came from it are left out: a sync brings them back.
Guide: https://librefolio.github.io/LibreFolio/user/assets/detail/data-editor/

**Exchange rates.** Open the pair, then its data editor and **Import CSV**.
Guide: https://librefolio.github.io/LibreFolio/user/fx/detail/data-editor/

**Files.** Upload them again from the **Files** page.
Guide: https://librefolio.github.io/LibreFolio/user/files/

An apostrophe in front of a text that starts with `=`, `+`, `-` or `@` keeps a spreadsheet from running it as a formula.
The import takes it away.

## What is not here

- Other people's data: their brokers, files and settings.
- The reports of the brokers you can see but do not own.
- Your password and the keys you gave to the plugins: `plugin_settings.json` only says whether each one is set.
- The link between a dividend and the event of its asset.
- What lives only in your browser, such as the drafts of the AI Export and the settings of the charts.
