# 🗂️ Crédit Agricole — Detection and rows

Recognising the exports, reading rows and header, joining downloads, naming rows. Part of the
[Crédit Agricole Importer](index.md).

---

## 🗂️ Roles, formats and detection

| Role | Export | Dated by | Settled on | Extensions | Can be several files |
|---|---|---|---|---|---|
| `securities` | *Lista Movimenti Deposito Titoli* (**Portafoglio → Lista Movimenti**) | `Data operazione` | `Data valuta` | `.csv`, `.xlsx` | yes |
| `account` | *Lista Movimenti Conto* (**Conti → Lista movimenti**) | `Data Op.` | `Data Val.` | `.csv`, `.xlsx` | yes |

The `securities` role is required; the `account` role is **optional**: a securities export alone is a complete set of one file
(every row with money is [imported with neutral cash](parse.md#neutral-legs), and the note `ca_no_account_export` says
so), while an account export alone is refused. The `account` role declares `must_cover="securities"` (the preview warns when the account
starts after the securities period or ends before it) and `max_history="P2Y"`, the two years the bank allows for it.

- **Detection** (`detect_role` in `_rows.py`): a `.csv` or `.xlsx` whose first 60 rows contain the securities
  header (`Data operazione` + `Causale` + `Quantità`) is `securities`; the account header (`Data Op.` +
  `Descrizione` + `Importo`) makes it `account`. A file with a column `lf_row_kind` is a combined file of this
  plugin and has **no** role; so has anything else.
- **`can_parse`** is true for a member (so that the wizard can say which export is missing) and for a combined
  file.
- **Columns** are mapped by label (`build_col_index`), so the XLSX preamble and extra leading columns do not
  matter. The securities amount column is `Controvalore in Euro` (or `Ctv in Eur`).
- **Rows that are not rows**: blank rows, the recap footer (a row without a date whose label starts with `TOTALE`,
  `RIEPILOGO` or `SALDO FINALE`), a row without a date or a causale, and account rows whose amount is zero. An
  account amount that cannot be read as a number is kept as class `invalid`.
- **Numbers.** `Prezzo`, `Controvalore`, `Importo` and the figures inside descriptions (`NOMINALE:`, `RITENUTA:`)
  are Italian-formatted; `Quantità` is plain (dotted decimals for fund units, integers for bond nominals).
- **Currency.** Account rows take `Divisa`, EUR when empty. Securities rows take the first three-letter code among
  the columns whose header contains `Divisa`. `Cambio` is never read. A row whose code does not exist (`ZZZ`) is kept as class
  `invalid`, except a transfer without a price, which has no figure in that currency. An unknown code in a balance of the
  header refuses the combined file (`credit_agricole_balance_currency_unknown`).

### 🧾 The header of the XLSX (*testata*) {: #testata }

Only the XLSX has a header above the table, and **only the XLSX of the account carries the balances**:

| Label | Meaning |
|---|---|
| `Saldo Iniziale` | The balance at the end of the **eve** of `Data dal` |
| `Saldo Finale` | The balance at the end of `Data al` |
| `Data dal`, `Data al` | The period the export was asked for (can be wider than its rows: the bank cuts old rows) |

Both balances are on the **operation-date axis** and are the only true cash numbers the bank gives. The reader
accepts the label and its value in one cell (`Saldo Iniziale 1000,00 EUR`) or in two neighbouring cells.

The securities XLSX header holds the dossier and the supporting account (`Dossier n.`, `C/C di appoggio`), the cash
(`Liquidità`) and its date (`Data Aggiornamento`). The dossier and account numbers serve one thing — an opaque
fingerprint compared in memory — and are never copied into any output, the combined file included.

A five-digit year (`25/07/02026`) is read in the header only, never in a row.

---

## 📚 Several downloads of one export {: #rule-m }

The same role may come in several files (blocks of a long period, the CSV and the XLSX of the same export, an
export asked again). `RoleMerge` of the shared core (its comments and its `ValueError` call it «rule M») joins them **day by day**, with
the Crédit Agricole policy `owner="most_rows"`, `contradiction="not_contained"`:

1. Two copies of the same bank row have the same `signature` (CSV and XLSX included), and **identical rows count
   once**.
2. For a day covered by several files, the **file with the most rows that day** owns it (ties go to the file that
   ends last). A bank can cut an export short, never add a row.
3. The rows of a file that does not own the day are dropped silently when they are the same rows as the owner's,
   and otherwise become `excluded` with the reason `superseded`.
4. A day is a **contradiction** (`overlap_mismatch` in `describe_set`) only when a file has a row that the owner
   does **not** have (`not_contained`). A file cut halfway through the day, whose rows are all in the owner, is not
   a contradiction.

The coverage used here is the days of the **rows** of each file. The period a header declares serves the
[cash coverage](pairing_and_balances.md#cash-coverage) of the account.

---

## 🏷️ Row classes {: #row-classes }

`classify_securities` and `classify_account` (in `_report_set.py`) give every row a class; the class decides what
it can be paired with.

| Securities causale | Class | Carries cash |
|---|---|---|
| `CEDOLA` | `coupon` | yes |
| `ACQ.CONT.SU MERC.`, `SICAV: SOTTOSCR` | `buy` | yes |
| `FONDI: RIMBORSO` | `redeem` | yes |
| `TITOLI SCADUTI` | `matured` | yes |
| `GIRO ALTRO DOSSIER`, `VERS.TITOLI` | `transfer_in` | no |
| any of the above, in a currency code that does not exist | `invalid` | — |
| anything else | `unknown` | — |

| Account row | Class |
|---|---|
| amount that cannot be read, or a currency code that does not exist | `invalid` |
| `TITOLI SCADUTI O ESTRATTI`, positive | `maturity` |
| `COMPRAVENDITA TITOLI/FONDI/OPZIONI`, direction found from the description | `trade_buy` (negative amount) or `trade_sell` |
| the same causale, direction not found | `trade_unknown` |
| `GIROCONTO/BONIFICO`, positive, that is a [fund redemption](account_rows.md#fund-redemptions) | `redemption` |
| `CEDOLE, DIVIDENDI, PREMI ESTRATTI`, positive, with the word `DIVIDEND` and a named security | `dividend` |
| the same causale otherwise | `coupon` |
| anything else | `standalone` |

A `dividend` is never paired: it must not be matched with a bond coupon of the securities export that happens to
have the same amount and value date.
