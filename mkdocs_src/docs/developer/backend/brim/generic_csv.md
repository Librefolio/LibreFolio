# 🔧 Generic CSV Provider

The **Generic CSV Provider** (`broker_generic_csv`) is the fallback import plugin for BRIM. It accepts any CSV file that follows the column conventions below — even if it does not come from a specifically supported broker.

!!! warning "One file per broker"

    Each Generic CSV file is assigned exactly one broker: never combine several brokers in one flat CSV, because the parser receives one `broker_id` per file.

    One import may still hold several files and brokers, and one broker's file may hold several currencies; several monthly files of one broker are fine too.

---

## 🤖 Tip: Use an LLM to write your conversion script

The fastest way to import data from an unsupported source is to **paste this entire page into an LLM** and ask it to write a Python script that transforms your data into the Generic CSV format.

!!! tip "Suggested prompt"

    ```
    Here is the LibreFolio Generic CSV format specification:
     
    [paste this page]

    I have data in this format: 
    
    [paste your file's header row and 2–3 sample rows]

    Write a Python script that reads my file and produces a valid LibreFolio Generic CSV.
    ```

    The LLM will produce a working script. Import the output CSV directly via BRIM.

    **Watch for sign convention errors** — this is the most common mistake. See [Sign Conventions](#sign-conventions) below.

---

## ⭐ Key Features

- **Header Auto-Detection**: Does not rely on fixed column names — maintains a dictionary of common synonyms per field.
- **Flexible Date Parsing**: Tries `YYYY-MM-DD`, `DD/MM/YYYY`, `MM/DD/YYYY`, and others automatically.
- **Date order**: which reading wins for an ambiguous date such as `03/04/2025` is the user-scoped plugin setting `date_order` (Settings > Plugins > Broker imports > Generic CSV > Date format): `day_first` (default), `month_first`, `day_first_short`, `month_first_short`, `year_first_short` or `year_first`. The `*_short` orders also enable two-digit-year formats (`03/04/26`).
- **Flexible Number Parsing**: Handles both US (`1,234.56`) and European (`1.234,56`) formats.
- **Transaction Type Mapping**: Maps keywords (`buy`, `acquisto`, `compra`, …) to the `TransactionType` enum.
- **Low Priority**: `detection_priority = 0`, so specific high-confidence plugins are always tried first.
- **Linked charges**: the `fee` / `tax` columns, or rows of their own tied by `ref` / `parent_ref` ([Fees and taxes](#fees-and-taxes)).
- **Currency exchange, tags, cost basis, asset columns**: `link`, `tags`, `cost_basis*` and `asset_isin` / `asset_symbol` / `asset_name` ([More columns](#more-columns)).
- **Version**: `plugin_version` `1.2.0`.

---

## 📋 Column Mapping Reference

| Column | Required | Description |
|--------|----------|-------------|
| **`date`** | ✅ Always | Transaction date. Accepts `2023-12-31`, `31/12/2023`, etc. |
| **`type`** | ✅ Always | One of: `BUY`, `SELL`, `DIVIDEND`, `INTEREST`, `DEPOSIT`, `WITHDRAWAL`, `FEE`, `TAX`, `ADJUSTMENT`, `REWARD` |
| **`quantity`** | Depends on type | Number of units. See [Sign Conventions](#sign-conventions). |
| **`amount`** | Depends on type | Net cash impact. See [Sign Conventions](#sign-conventions). |
| **`currency`** | Optional | ISO 4217 code (`EUR`, `USD`). Defaults to `EUR`. |
| **`asset`** | Depends on type | Asset identifier. See [Asset Identifier](#asset-identifier). |
| **`description`** | Optional | Free text. Stored as the transaction description and as the row context; it is never used to resolve the asset (an empty `asset` cell gets the `UNKNOWN_ROW_<n>` placeholder). |
| **`fee`**, **`tax`** | Optional | A cost of the row's operation. See [Fees and taxes](#fees-and-taxes). |
| **`ref`**, **`parent_ref`** | Optional | A name for an operation, and the name a `FEE` or `TAX` row points to. |
| **`link`** | On `FX_CONVERSION` | The same text on the two rows of a currency exchange. See [More columns](#more-columns). |
| **`tags`** | Optional | Tags separated by `\|` (or a comma), added to `import` and `csv`. |
| **`cost_basis`**, **`cost_basis_currency`**, **`cost_basis_mode`** | Optional | The per-unit cost of an incoming `ADJUSTMENT` or a `REWARD`, its currency (the row's when empty), `auto`, `auto-detail` or `manual`. |
| **`asset_isin`**, **`asset_symbol`**, **`asset_name`** | Optional | The asset's identifiers as written, no guessing. |

!!! warning "TRANSFER and CASH_TRANSFER are rejected"

    A `TRANSFER` or a `CASH_TRANSFER` is a pair **between two brokers**, and a file is one broker. Each such row is left
    out with the coded notice `generic_pair_between_brokers`: import the two sides as single rows in their own broker
    (`ADJUSTMENT`, or `WITHDRAWAL` and `DEPOSIT`) and link them afterwards with the bulk workspace suggestions.
    `FX_CONVERSION` is read: see [More columns](#more-columns).

---

## 🔢 Sign Conventions

!!! danger "This is the most common mistake when writing conversion scripts"

    LibreFolio uses an **investor perspective** for signs:

    - **`quantity`**: positive when you **receive** units, negative when you **deliver** units
    - **`amount`**: positive when cash **enters** your account, negative when cash **leaves** your account

### 📋 Per-type quick reference

| Type | `quantity` sign | `amount` sign | Notes |
|------|----------------|--------------|-------|
| `BUY` | `+` (receive units) | `−` (pay cash) | e.g. `quantity=10`, `amount=-1500.00` |
| `SELL` | `−` (deliver units) | `+` (receive cash) | e.g. `quantity=-1`, `amount=+62.36` |
| `DIVIDEND` | none (0 or empty) | `+` | Cash distribution received |
| `INTEREST` | none | `+` | Interest income received |
| `DEPOSIT` | none | `+` | Cash entering the broker account |
| `WITHDRAWAL` | none | `−` | Cash leaving the broker account |
| `FEE` | none | `−` | Commission or fee paid |
| `TAX` | none | `−` | Tax or withholding paid |
| `ADJUSTMENT` | `+` or `−` | **must be empty** | Quantity-only correction (splits, gifts, inheritance seeding). **No cash movement.** |
| `REWARD` | `+` | **must be empty** | Units received as a reward in kind (staking, airdrop), income at their value on receipt. Also read as `reward`, `rewards`, `staking`, `staking reward`, `staking_reward`, `airdrop`, `premio`. **No cash movement.** The file has no value column, so every row gets a blocking todo (`reward_value`): the user types the value of one unit on the day it was received. |

---

!!! warning "Inherited cost basis (WAC) is PER-UNIT"

    An `ADJUSTMENT` row that seeds an **inherited or transferred** position
    (you owned it before, with a known purchase cost) carries a *frozen cost basis*. The
    generic CSV reads it from the `cost_basis` column; without one, the import wizard **prompts you to fill it**
    ("Missing inherited per-unit cost basis (WAC)", `needs_cost_basis_todo`).

    - Only a row with a positive quantity is flagged: an `ADJUSTMENT` taking units out has no value, so it takes no
      cost basis.
    - Enter the **cost per single unit** (e.g. `40.00` for a share bought at 40.00 EUR), **not** the position's total
      value. The engine multiplies it by `quantity`: a total entered here inflates the cost basis by a factor of
      `quantity`.
    - For bonds, `quantity` is the face value and the per-unit cost is near `1.0`.

---

## 🏷️ Asset Identifier

The `asset` column accepts:

- **Ticker** (e.g. `AAPL`, `VWCE`) — for exchange-listed securities
- **ISIN** (e.g. `US0378331005`) — preferred when available; unambiguous across exchanges
- **Name / description** (e.g. `PROJECT ALPHA`, `PROJECT BETA`) — for non-listed assets such as P2P loans, real estate, or anything without a market code

!!! info "First import and asset matching"

    CSV import does not create assets or choose a provider automatically. Create a missing asset explicitly (a provider is optional); an existing asset can be selected manually or matched automatically when its saved identifiers give a unique match.

    An issuance/CUM ISIN can differ from the traded ISIN, and tickers can be ambiguous. Keep the appropriate primary and alternate identifiers on the asset so later imports can recognize it.

!!! tip "Non-listed assets (P2P loans, crowdfunding, real estate)"

    Use a consistent name string as the identifier (e.g. the project name). During BRIM import review you will be asked to map it — choose asset type **OTHER** since these are not exchange-traded instruments.

    If the BUY transaction has no obvious identifier in a dedicated column, extract the project name from the `description` field in your conversion script.

---

## 🔀 When to Use Each Transaction Type

### 🔀 Multi-leg broker rows

Some broker events are one source row but several LibreFolio transactions. The correct model is to emit multiple `TXCreateItem`s on the same date rather than hiding economics inside one row:

| Broker event | LibreFolio transactions |
|--------------|------------------------|
| Securities-only cash buy | `DEPOSIT` for funding + `BUY` for the security |
| Securities-only sale/redemption | `SELL` for the security + `WITHDRAWAL` for cash swept away |
| Bond maturity above par | `SELL` at par principal + `INTEREST` for the above-par premium/FOI amount |
| Portfolio snapshot seed | `DEPOSIT` for cash when present + one cashless `ADJUSTMENT` per holding |

This mirrors shipped broker plugins such as Intesa Sanpaolo (snapshot seed) and Crédit Agricole (automatic cash counter-entries and bond maturity split).

### 🤝 P2P lending / crowdfunding patterns

P2P platforms often issue a single report row that bundles capital repayment and interest. You need to **split this into two transactions** for LibreFolio:

| Platform event | LibreFolio transactions |
|----------------|------------------------|
| Principal repayment only | `SELL` (quantity=−fraction, amount=+principal) |
| Interest only | `INTEREST` (amount=+interest) |
| Principal + interest on same row | Two rows: `SELL` at exact cost basis + `INTEREST` for the earnings |
| Tax on interest | `TAX` (amount=−tax, same date as interest) |

!!! example "Example: P2P project repayment"

    Project "PROJECT ALPHA": bought 1 unit at 2,000.00 EUR. Partial repayment of 200.00 EUR capital + 10.00 EUR interest.

    ```csv
    date,type,quantity,amount,currency,asset,description
    2024-06-01,SELL,-0.100000,200.00,EUR,PROJECT ALPHA,Partial capital repayment
    2024-06-01,INTEREST,,10.00,EUR,PROJECT ALPHA,Interest of project ALPHA
    ```

    The SELL quantity is `−200.00 / 2000 = −0.100000` — the fraction of the 1-unit position being returned.

### ↩️ Storno / reversal of a broker error

When a broker incorrectly credits an amount and then reverses it, you have two options:

**Option A — Clean history (recommended when the error and reversal are close in time)**

Delete both the erroneous credit and the reversal from your CSV. If they were on the same day, just net the amounts: record only the true net value as a single transaction.

> This keeps your portfolio charts clean with no artificial spikes.

**Option B — Exact ledger (when the two events are weeks or months apart)**

Record the reversal as the **opposite transaction** of the original:
- If the error was a `SELL` (cash in), the reversal is a `WITHDRAWAL` (cash out, same amount negative)
- If the error was a `DEPOSIT`, the reversal is a `WITHDRAWAL`

!!! warning "Do NOT use ADJUSTMENT for cash reversals"

    `ADJUSTMENT` must have an **empty amount** — it is strictly for quantity-only corrections (stock splits, share gifts). Using ADJUSTMENT for a cash reversal will leave the cash balance wrong.

### 💸 Fees and taxes {: #fees-and-taxes }

`FEE` and `TAX` are cash-only transactions (no quantity, no asset required). Each is a row of its own, and can be
[linked](architecture/parse_contract.md#linked-charges) to the operation it was paid for. Never put a fee inside
the operation's `amount`.

**Columns on the operation's row.** A non-zero `fee` or `tax` cell gives one `FEE` or `TAX`, linked to the row:
same date, currency, asset and description, with the cell's absolute value as money paid.

```csv
date,type,quantity,amount,currency,asset,fee,tax,description
2025-01-02,BUY,10,-1000.00,EUR,AAPL,2.00,1.00,Buy with its costs
2025-03-15,DIVIDEND,,20.00,EUR,AAPL,,5.20,Dividend with its withholding
```

**Rows of their own**, for a cost with another date or currency. `ref` names the operation; `parent_ref` on the
`FEE` or `TAX` row repeats the name. The order of the rows does not matter.

```csv
date,type,quantity,amount,currency,asset,ref,parent_ref,description
2025-01-02,BUY,5,-500.00,USD,MSFT,order-1,,Buy
2025-01-03,FEE,,-1.50,EUR,,,order-1,Order fee billed the next day
```

- A cost with no `asset` takes the operation's.
- It stays unlinked when its `parent_ref` names no row or several, a row refused or of a type that cannot have
  charges, or a row of another asset (notice `cost_ref_unlinked`).
- On a `FEE` or `TAX` row the `fee` and `tax` columns are not read (`cost_column_not_read`). A cell that is not a
  number gives no charge (`cost_unreadable`).

### 🧩 More columns {: #more-columns }

Each has one name, no synonym: `isin`, `symbol`, `ticker` and `name` stay aliases of `asset`, guessed by
`_classify_asset_identifier`, so a file written before is read as it was.

- **`link`** on an `FX_CONVERSION` row: both rows of a conversion carry the same text; `link_uuid` is
  `uuid5(_LINK_NAMESPACE, text)`. After the last row the legs are counted by link: a link whose created rows are not
  exactly two loses them all (`generic_fx_link_not_a_pair`, which also covers a pair whose other leg failed
  validation), and the todos and the `ref` names that pointed past them move up. A row with no `link` is left out
  (`generic_fx_link_missing`). On any other type `link` is ignored (`generic_link_ignored`). A `FEE` that points with
  `parent_ref` at a leg stays free (`cost_ref_unlinked`): rule 8 of `charges.py`.
- **`tags`**: split on `|` and on commas, appended to `import` and `csv` without repeats, and carried by the `fee` /
  `tax` charges of the row.
- **`cost_basis`**: per unit, read with `parse_decimal`; `0` is a cost. A mode other than `auto`, `auto-detail` or
  `manual` leaves the row out (`generic_cost_basis_mode_unknown`), as does a cell that is not a number
  (`generic_cost_basis_unreadable`). A row with a cost raises no todo.
- **`asset_isin`, `asset_symbol`, `asset_name`**: fill the three fields directly (ISIN and symbol in capitals). The
  asset is the same by ISIN, else symbol, else name; a later row only fills what was empty. The `asset` cell, when
  present, fills what these leave.

---

## 🔍 How It Works: A Deeper Look

### 1️⃣ Column Detection (`_detect_columns`)

Maps the CSV's header row to LibreFolio's standard fields using a synonym dictionary:

```python
HEADER_MAPPINGS = {
    "date": ["date", "data", "settlement_date", ...],
    "type": ["type", "tipo", "operation", ...],
    "asset": ["asset", "symbol", "ticker", "isin", ...],
    # ...
}
```

Each header is trimmed and lower-cased before the lookup (`csv_col.lower().strip()`). Headers that
match no synonym are ignored, and when two headers map to the same field the leftmost wins. `fee`, `tax`,
`ref` and `parent_ref` have no synonym: a column of an existing file is not read by chance.

The same map drives detection: `can_parse` — through `cannot_parse_reason` — accepts a `.csv`
only when both `date` and `type` are mapped, so the wizard offers the plugin only for such files.

- If the user forces it on another file, `parse_file` refuses it with
  `Plugin 'Generic CSV' cannot parse file '<file name>': required column 'date' not found in the CSV header`
  (HTTP 400), and the file moves to failed.
- Each refusal also has a code the import wizard translates — `csv_only`, `file_unreadable`, `no_header_row`,
  `missing_columns` (see
  [Saying why with a code](../../architecture/patterns/brim_plugin_guide/refusals.md#cannot-parse-detail)).

### 2️⃣ Row Parsing (`_parse_row`)

1. **Extract Values** via `column_map`
2. **Parse Date** — tries the `strptime` formats of the chosen `date_order` setting (`parse_date(value, order)`)
3. **Parse Type** — looks up lowercase string in `TYPE_MAPPINGS`
4. **Parse Numbers** — handles US and European decimal formats
5. **Handle Assets** — classifies identifier as ticker/ISIN/name; assigns consistent fake asset IDs for batch mapping in BRIM review
6. **Charges** — the `fee` / `tax` cells become linked rows at once; `parent_ref` rows are linked after the last row
   (`_link_existing_charge`). The user's `ref` is only a matching key, never the row's `ref` in the output

**Errors.**

- A row the plugin refuses becomes a coded notice, worded by the wizard as `importWizard.brimNotice.<code>`, and the
  row is skipped (the header is row 1). A `CodedRowRefusal` names its own reason: an empty date (`generic_date_empty`),
  an empty type (`generic_type_empty`), an unknown type (`generic_type_unknown`), a pair between two brokers, an
  `FX_CONVERSION` with no `link`, an unreadable `cost_basis`, an unknown mode. Any other exception raised for a row,
  such as a currency code that fails the ISO 4217 check, is `generic_row_refused`, with the reason as its `value` (a
  schema error gives its own sentences). No notice is plain text, and none is a `RowSkips` notice: the user writes
  this file, so there is no broker format to report.
- A non-empty date that no format of the chosen `date_order` reads raises `UnreadableDateError` and becomes a
  structured `BRIMNotice` with code `date_unreadable` (the row is skipped too). Only the first 20 such rows
  (`MAX_UNREADABLE_DATE_NOTICES`) get their own notice; one `date_unreadable_more` notice then counts the rest.
- A row that parses but breaks a business rule (signs, missing cash; see `validate_transaction_business_rules`)
  is not created either: `_create_transaction` records it in `validation_issues`.
- An asset-required type with an empty `asset` gets the placeholder identifier `UNKNOWN_ROW_<n>`, to be mapped in
  the review.
- The `EUR` default applies only when no `currency` column is mapped: with the column present, an empty cell on a
  row with an `amount` fails the ISO 4217 check, so that row is skipped.
- A file that yields no transaction adds the shared notice `no_valid_transactions` («No valid transactions found in file»).

### 📐 3. The "Gold Standard" Example

The Generic CSV Provider is the perfect starting point for a new broker plugin. Copy its structure and:

1. Increase `detection_priority` to `100`
2. Add a `can_parse()` method to reliably detect your broker's file
3. Customize `HEADER_MAPPINGS` and `TYPE_MAPPINGS`
4. Refine parsing for any broker-specific quirks

---

## 📌 Complete Example Row by Row

This example shows a P2P portfolio lifecycle on a single platform, with invented projects and round numbers:

```csv
date,type,quantity,amount,currency,asset,description
2024-01-10,DEPOSIT,,5000.00,EUR,,Initial transfer
2024-01-10,BUY,1,-2000.00,EUR,PROJECT ALPHA,Investment in project ALPHA
2024-01-12,BUY,1,-1000.00,EUR,PROJECT BETA,Investment in project BETA
2024-09-01,SELL,-0.100000,100.00,EUR,PROJECT BETA,Partial capital repayment
2024-09-01,INTEREST,,20.00,EUR,PROJECT BETA,Partial interest
2024-09-01,TAX,,-5.20,EUR,,Withholding tax on interest (26%)
2025-03-01,SELL,-1.000000,2000.00,EUR,PROJECT ALPHA,Full capital repayment
2025-03-01,INTEREST,,150.00,EUR,PROJECT ALPHA,Final interest
2025-03-01,TAX,,-39.00,EUR,,Withholding tax on interest (26%)
2025-06-30,WITHDRAWAL,,-500.00,EUR,,Withdrawal to a personal account
```

Key points demonstrated:

- `DEPOSIT`: positive amount, no asset, no quantity
- `BUY`: positive quantity (receive units), negative amount (pay cash)
- `SELL`: negative quantity (deliver units), positive amount (receive cash)
- `INTEREST`: positive amount, asset optional, no quantity
- `TAX`: negative amount, no quantity, no asset required
- `WITHDRAWAL`: negative amount, no quantity, no asset
