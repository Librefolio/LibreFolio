# <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6m1.8 18H14v-2h1.8v2m0-3H14v-2h1.8v2m0-3H14V9.8h1.8v4.2M13 9V3.5L18.5 9H13M6 20V4h5v7h7v9H6z"/></svg> Generic CSV

The **Generic CSV** importer reads a CSV file you prepare yourself. Name its columns as in the
[column reference](#column-reference) — `date` and `type` at least — and LibreFolio recognises
them by their names: there is nothing to map by hand.

## 🎯 When to Use

- Your broker is not in the [supported list](index.md).
- Your broker changed its export and its importer does not read it yet.
- You keep your own spreadsheet, or a script writes the CSV for you.

## ⚙️ How to Import It

1. **Prepare the file.** Save it as `.csv` (from Excel, save a copy as CSV). Its first row names the
   columns, as in the [column reference](#column-reference); other columns are ignored.
2. **Upload it** in the **[Import Wizard](how-to/index.md)** and assign it to its broker.
3. **Check the plugin** in **Select Files**: if **Generic CSV** is not already chosen, pick it in
   the file's **Plugin** column.
4. **Parse and review.** Each row becomes a transaction.

!!! tip "One file per broker — not one file per currency"

    Every row of a file is imported into the broker you assign to that file, so never mix two
    brokers in one CSV. Rows in different currencies can share the same file, as each row carries
    its own `currency`; you can also split a broker's history into several files, one per year
    for example, and import them together.

!!! tip "Several date columns? Use the operation date"

    LibreFolio reads **one** date column per file, never two. If the header holds several columns
    with an accepted date name (for example `trade_date` and `settlement_date`, see the
    [column reference](#column-reference)), it takes the **first one, reading from left to right**,
    and ignores the others. A column with another name, such as `order date`, is not read at all.

    Put in the date column the **operation date**: the day the trade or the transaction was made, not
    the settlement or the booking day, which can come days later. This matters most when you write
    the CSV by hand or have another AI write it for you: tell it to use the operation date, and to
    leave the other dates out of the file.

### 🧯 If Something Goes Wrong

- **"required column 'date' not found"** (or `type`): the first row lacks that column, or names it
  differently. Add it, or rename the column to an accepted name, and upload the file again.
- **A row is missing**: rows LibreFolio cannot read — an unknown type, a date in an unknown format,
  an empty `currency` — are skipped and listed among the warnings of the **Parse** step; rows with
  a wrong sign appear as validation issues. Fix them in the file and upload it again.
- **The bulk workspace asks for a cost on an `ADJUSTMENT` row**: enter the cost of **one** unit,
  not the total value of the position. Only a row that adds units asks for it: one that removes
  units (a negative quantity) has no value. Write it in the file instead with the
  [`cost_basis` column](#cost-basis) and the question does not come.
- **The bulk workspace asks for a value on a `REWARD` row**: enter the value of **one** unit on the day you received
  it, not the total. Write it in the file with the `cost_basis` column to skip the question.

### 📅 Date format {: #day-month-order }

A date such as `03/04/2025` can mean 3 April or 4 March, and a year can be written with two digits
(`03/04/26`). LibreFolio lets you choose how the Generic CSV importer reads the dates of your files. The
choice is yours alone: other people of the same LibreFolio keep their own.

Open **Settings › Plugins**, find **Broker imports**, and set **Date format**. Each option shows the
shape of the date and a complete example:

| Option | Example |
|--------|---------|
| `dd/mm/yyyy` (the default) | `03/04/2025` = **3 April 2025** |
| `mm/dd/yyyy` | `03/04/2025` = **4 March 2025**, as written in the United States |
| `dd/mm/yy` | `03/04/26` = **3 April 2026** |
| `mm/dd/yy` | `03/04/26` = **4 March 2026** |
| `yy/mm/dd` | `26/04/03` = **3 April 2026** |
| `yyyy-mm-dd` | `2026-04-03` = **3 April 2026** |

`dd/mm/yyyy` is how LibreFolio always read the dates, so nothing changes if you never open the setting.
With `dd/mm/yyyy` and `mm/dd/yyyy`, a date that only one order can read is always read right: `25/12/2025`
is 25 December, because there is no month 25. With the two-digit-year options the order you chose is the
only one used, and `yy` follows the usual rule: `00`–`68` are 2000–2068, `69`–`99` are 1969–1999. Dates
written like `2025-12-25`, `20251225` or `25 Dec 2025` have a single meaning and never move.

A row whose date cannot be read in the chosen format is left out, and the analysis says so for each row
(*Row 4: 25/12/26 is not a valid date in the format mm/dd/yy…*), with where to fix it: correct the date
in the file, or change the **Date format** in **Settings › Plugins** and press **Re-parse all**. After the
twentieth such row one note counts the rest.

!!! tip "Parse the file again after changing it"

    A file you already parsed keeps the dates it was read with. After you change the setting, the file's
    status in the wizard reads **Stale**: press **Re-parse** (or **Re-parse all**), then review the rows.

---

## 💸 Fees and taxes {: #fees-and-taxes }

A fee or a tax can arrive already [linked](../form.md#linked-charges) to its operation, in one of two ways.

### ➕ In two more columns

Write the cost in the `fee` or `tax` column of the operation's row, and keep `amount` for the operation alone.

```csv
date,type,quantity,amount,currency,asset,fee,tax,description
2025-01-02,BUY,10,-1000.00,EUR,AAPL,2.00,1.00,Buy with its costs
2025-03-15,DIVIDEND,,20.00,EUR,AAPL,,5.20,Dividend with its withholding
```

The buy gets a 2.00 EUR **Fee** and a 1.00 EUR **Tax**, the dividend a 5.20 EUR **Tax**, each on the row's date,
currency and instrument. A minus sign in these two columns changes nothing: they are always costs.

!!! warning "Do not count a cost twice"

    `amount` must not include the fee or the tax. If your total includes them, take them out of it first.

### 🔗 In rows of their own

For a cost with another date or currency, write its own `fee` or `tax` row. Give the operation a name in the
`ref` column, and write the same name in the `parent_ref` column of the cost.

```csv
date,type,quantity,amount,currency,asset,ref,parent_ref,description
2025-01-02,BUY,5,-500.00,USD,MSFT,order-1,,Buy
2025-01-03,FEE,,-1.50,EUR,,,order-1,Order fee billed the next day
```

??? info "A cost that stays on its own"

    A cost is imported unlinked when its `parent_ref` names no row or two rows, a row that cannot have costs, or a
    row with another instrument. The **Parse** step warns you with the row number.

    It also warns you when a `fee` or `tax` cell is not a number, and when a `fee` or `tax` row fills those
    two columns: they are not read there.

---

## 💱 Currency exchange {: #currency-exchange }

A currency exchange is two rows of type `FX_CONVERSION`: the money that leaves and the money that arrives. Give
both the same text in the `link` column, anything you like.

```csv
date,type,amount,currency,link,description
2025-01-03,FX_CONVERSION,-1000.00,EUR,fx-1,Euros sold
2025-01-03,FX_CONVERSION,1090.00,USD,fx-1,Dollars bought
```

The two rows may be far apart in the file. A `link` that names one row, or three, imports none of them and says so
in the **Parse** step, with the rows it found.

??? info "A fee on a currency exchange"

    A fee for the exchange is a `FEE` row of its own, imported unlinked: a charge cannot belong to one of the two
    rows of a pair. A `parent_ref` that names such a row gets the same warning as any cost that stays on its own.

---

## 🧩 More columns {: #more-columns }

Each is optional, and its name is the only one read: there are no alternative names.

### 🏷️ Tags {: #tags }

Write the tags of a row in `tags`, separated by `|` (a comma works too): `growth|us`. They come after the two LibreFolio
always adds, `import` and `csv`, and the fee or tax written in the row's `fee` and `tax` columns carries them too.

### 📈 Cost basis {: #cost-basis }

For an `ADJUSTMENT` that adds units, or a `REWARD`, write the cost of **one** unit in `cost_basis`: the question in the
bulk workspace does not come. Its currency is `cost_basis_currency`, or the row's own `currency` when that is empty.
A cost of `0` is a cost: a gift received at 0.

`cost_basis_mode` is empty or `manual` to keep the cost you wrote. With `auto` or `auto-detail` LibreFolio computes the
cost itself when it saves. Any other word leaves the row out, and a `cost_basis` that is not a number does too.

### 🔎 The asset in three columns {: #asset-columns }

`asset` guesses whether its text is an ISIN, a symbol or a name. When you know which, say it:
`asset_isin`, `asset_symbol` and `asset_name` fill each field as written, so `VWCE.DE` stays a symbol. Rows with the same
ISIN, or else the same symbol, or else the same name, are one asset.

!!! example "A file using the new columns"

    ```csv
    date,type,quantity,amount,currency,asset_isin,asset_symbol,asset_name,tags,cost_basis,cost_basis_currency
    2025-01-10,BUY,10,-1500.00,USD,US0378331005,AAPL,Apple Inc.,growth|us,,
    2025-02-01,ADJUSTMENT,5,,EUR,,VWCE.DE,Vanguard FTSE All-World,gift,40.00,EUR
    ```

---

## 🔄 Converting a Custom Report

If your data comes from another tool, a short script can turn it into a Generic CSV. The
**[Generic CSV technical specification](../../../developer/backend/brim/generic_csv.md)** describes
the format in full — signs, which type to use when, worked examples. You can paste it into an AI
assistant (ChatGPT, Claude, Gemini…) with a few sample rows of your file and ask for the script.

---

## 📋 Column Reference {: #column-reference }

These are the columns LibreFolio recognises in a Generic CSV file. Column names are case-insensitive, and spaces around them are ignored.

| Column | Required? | Accepted aliases | Description |
|--------|-----------|-----------------|-------------|
| **`date`** | ✅ Always | `data`, `settlement_date`, `value_date`, `trade_date`, `fecha`, `datum`, `transaction_date`, `exec_date` | Transaction date |
| **`type`** | ✅ Always | `tipo`, `transaction_type`, `operation`, `operazione`, `action`, `azione`, `trans_type`, `op_type` | Transaction type — see values below |
| **`quantity`** | Required for BUY/SELL/ADJUSTMENT | `quantità`, `qty`, `shares`, `azioni`, `units`, `unità`, `amount_shares`, `num_shares` | Number of units. **Negative for SELL, positive for BUY.** |
| **`amount`** | Required for most types | `importo`, `value`, `cash`, `cash_amount`, `total`, `totale`, `net_amount`, `gross_amount`, `price` | Cash impact. **Negative when cash leaves, positive when cash enters.** Empty for ADJUSTMENT. |
| **`currency`** | Optional (defaults to EUR) | `valuta`, `ccy`, `curr`, `currency_code`, `divisa`, `währung` | ISO 4217 currency code. EUR applies only when the file has no currency column: if it has one, fill it on every row with an `amount`, or that row is skipped. |
| **`asset`** | Required for BUY/SELL/DIVIDEND/ADJUSTMENT/REWARD | `symbol`, `ticker`, `isin`, `asset_id`, `instrument`, `strumento`, `security`, `titolo`, `name`, `nome` | Ticker, ISIN, or a consistent name string for unlisted assets |
| **`description`** | Optional | `descrizione`, `notes`, `memo`, `note`, `details`, `dettagli`, `comment`, `commento` | Free text notes |
| **`fee`** | Optional | — | A fee paid for the row's operation ([Fees and taxes](#fees-and-taxes)) |
| **`tax`** | Optional | — | A tax paid for the row's operation |
| **`ref`** | Optional | — | A name you give to an operation |
| **`parent_ref`** | Optional | — | On a `fee` or `tax` row: the `ref` of its operation |
| **`link`** | On `FX_CONVERSION` | — | The same text on the two rows of one [currency exchange](#currency-exchange) |
| **`tags`** | Optional | — | [Tags](#tags) of the row, separated by `\|` |
| **`cost_basis`** | Optional | — | The cost of one unit of an incoming `ADJUSTMENT` or of a `REWARD` ([Cost basis](#cost-basis)) |
| **`cost_basis_currency`** | Optional | — | Its currency; the row's `currency` when empty |
| **`cost_basis_mode`** | Optional | — | `auto`, `auto-detail` or `manual` |
| **`asset_isin`**, **`asset_symbol`**, **`asset_name`** | Optional | — | The asset's identifiers, [read as written](#asset-columns) |

??? info "A text that starts with `=`, `+`, `-` or `@`"

    Write an apostrophe in front of it, so that a spreadsheet does not run it as a formula: `'=note`. The import takes
    one apostrophe away. The files of [Download my data](../../settings/profile/index.md#your-data) already have it.

### 🏷️ Valid `type` values

`BUY` · `SELL` · `DIVIDEND` · `INTEREST` · `DEPOSIT` · `WITHDRAWAL` · `FEE` · `TAX` · `ADJUSTMENT` · `REWARD` · `FX_CONVERSION`

A `REWARD` is a reward received in units of an asset (staking, an airdrop): a positive `quantity`, no `amount`. It is also
read as `reward`, `rewards`, `staking`, `staking reward`, `airdrop` or `premio`.

!!! warning "Not supported: TRANSFER and CASH_TRANSFER"

    Each is a pair of rows between two brokers, and a file is one broker: such rows are left out with a warning.
    Import the two sides as single rows, one in each broker (`ADJUSTMENT`, or `WITHDRAWAL` and `DEPOSIT`), and link them
    afterwards with the suggestions of the bulk workspace.

---

## 🔗 Related

- 🧙 **[How to Import](how-to/index.md)** — the Import Wizard, step by step
- 🏦 **[Supported Brokers](index.md)** — check first whether your broker has its own importer
- 🛠️ **[Generic CSV technical specification](../../../developer/backend/brim/generic_csv.md)** — the full format, for scripts and developers
