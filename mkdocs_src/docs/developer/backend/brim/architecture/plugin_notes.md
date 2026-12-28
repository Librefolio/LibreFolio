# 🗒️ Plugin notes {: #plugin-notes }

What the user pages of the import plugins leave out. The richest plugins have a page of their own:
[Crédit Agricole](../credit_agricole/index.md), [Danske Bank](../danske_bank/index.md), [Scalable Capital](../scalable.md) and
[Fineco](fineco.md).

## 🇳🇱 DEGIRO {: #plugin-degiro }

`broker_degiro/plugin.py` reads the **Account Statement** CSV in any language. Its message language, its linked
`FX_CONVERSION` pairs and the orders list it claims without importing are in the
[BRIM Plugin Guide](../../../architecture/patterns/brim_plugin_guide/signs_and_pairs.md#linked-pairs); this is the layout behind them.

- **Twelve columns, read by position**, the same in every language: date · time · value date · product · ISIN ·
  description · FX rate · currency · amount (unnamed) · balance currency · balance (unnamed, ignored) · Order Id.
- **Detection** (`_layout`, behind `can_parse` and `cannot_parse_reason`): the first data row has a `DD-MM-YYYY` date
  and an `HH:MM` time. The ninth and eleventh header cells unnamed, 12 cells (13 when the last is empty) and `ISIN`
  fifth: the statement. 16 cells or more and `ISIN` fourth: the orders list.
- **Continuation lines.** A line with no date and no time continues the row above: DEGIRO wraps a long description or
  Order Id, and its cells are appended verbatim.
- **Numbers.** A value's decimal mark is read from the value when it is certain. Only one separator followed by exactly
  three digits (`1.000`, `49,785`) is ambiguous: it takes the mark voted by the file's certain amounts and balances.

**Classification**, first match wins:

1. No amount → skipped. A paired FX leg → `FX_CONVERSION`; when either leg has no currency, or a code that is none, both →
   `degiro_unknown_rows`.
2. An unreadable amount or date, or no currency → `degiro_unknown_rows`. An FX rate without a partner →
   `degiro_unpaired_fx`.
3. A trade (ISIN, Order Id and `<verb> <quantity> …@<price>`, or the old German `zu je`) → `BUY` or `SELL` by sign;
   `degiro_quantity_unreadable` when its quantity cannot be read. The same after a `PREFIX:` → corporate action
   (`degiro_not_imported`).
4. FX words without a partner → `degiro_unpaired_fx`. Another negative row of an order → `FEE`, or `TAX` for a
   transaction tax.
5. A zero amount → `degiro_not_imported` with an ISIN, skipped without. Then the multilingual word table
   (`_WORD_RULES`), all languages on every row.

- **Signs are checked, never flipped.** A dividend, interest or deposit must be positive, a tax, fee or withdrawal
  negative, else `degiro_unexpected_sign`; negative interest is a `FEE`.
- **Assets.** Trades, dividends, taxes and fees get one fake asset per ISIN (the product name when there is none).
- **Notices**: one `warning` per code, its rows as evidence under the file's own header (an unnamed column takes the
  previous name plus `#`). All six carry `context.report_issue` (version 2.1.0), so the wizard shows the link
  *open an issue on GitHub* under each ([Rows left out](parse_contract.md#brim-row-skips)).

Tests: `./dev.py test external brim-degiro`.

## 🇮🇹 Intesa Sanpaolo {: #plugin-intesa }

`broker_intesa/plugin.py` reads two exports, CSV or XLSX (`_brim_io.read_rows`), told apart by content.

### 📸 Portfolio snapshot (*patrimonio*)

Recognised when the first 40 rows contain `controvalore di carico fiscale`.

- **Sections.** A row with `Descrizione` and `ISIN` cells opens a section (*Fondi e Sicav*, *Titoli di stato*); a row
  starting with `Totale`, `Liquidità` or `Saldo` closes it.
- **Holdings.** Each holding with an ISIN and a positive `Numero Quote` or `Quantità` becomes a cashless `ADJUSTMENT`
  with `cost_basis_mode="manual"` and a per-unit `cost_basis_override` in EUR.
- **The per-unit cost** is the total `Controvalore di carico fiscale €` divided by the quantity; no override, and a
  warning, when the cost is missing.
- **Cash.** The first non-zero figure of the `Saldo totale` or `Saldo disponibilità` row becomes one EUR `DEPOSIT`.
- **Date and tag.** All are dated the latest `Data Ultima Quota` or `Data-Ora` of the holdings (today, with a warning,
  when there is none) and tagged `snapshot-seed`.

### 📜 Movements list

Recognised when a header row holds `Operazione`, `Dettagli` and `Importo`. It reads `Data`, `Operazione`, `Dettagli`,
`Valuta` (the currency, EUR when empty) and `Importo`.

- **Types.** `Operazione` maps by lower-cased substring: `cedol` → `INTEREST`, `dividend` → `DIVIDEND`, `commission` →
  `FEE`, `ritenut`, `imposta` or `bollo` → `TAX`. No `BUY` or `SELL` is ever produced.
- **Rows left out** go to the shared notices of `RowSkips` (version 1.1.0, [Rows left out](parse_contract.md#brim-row-skips)).
  An unmapped `Operazione` → `rows_not_recognized`. One without a readable `Data`, or a mapped one without a readable
  `Importo` → `rows_unreadable`.
- **Quiet skips.** A blank row, or a row with no `Operazione` (a footer, a balance line), is left out silently.
- **Assets.** Income is linked to an asset named from `Dettagli` (the `Cedole Su <CCY> <nominal>` prefix removed) and
  keyed by that name, with no ISIN; fees and taxes carry no asset. Only this layout calls `attach_maturity_notices`.

### 💬 Other warnings

- **Plain Italian strings** (coerced to `warning` notices with code `legacy`, no issue link): every warning of the
  snapshot, and the movements list's «Nessun movimento titoli importabile trovato…» when nothing was imported.
- **No field todos.** Holding back the movements that predate the snapshot is the wizard's opening-date gate
  ([step 7](workflow.md#opening-date-gate)), not the plugin's.

## 📊 eToro {: #plugin-etoro }

`broker_etoro/plugin.py` reads the **Account Activity** sheet of the eToro account statement, saved as CSV: eToro
itself downloads the statement as XLS.

- **Detection**: a `.csv` whose first line contains `date`, `type`, `details`, `amount`, `units` and
  `realized equity`, in any case. Columns are read by name (`csv.DictReader`).
- **Type**, by lower-cased substring: `open position` → `BUY`, `position closed` → `SELL`, `dividend` → `DIVIDEND`,
  `interest payment` → `INTEREST`, `withdraw request` → `WITHDRAWAL`, `deposit` → `DEPOSIT`.
- **Fees.** `withdraw fee`, `withdrawal conversion fee`, `conversion fee` and `overnight fee` are a `FEE` when the
  amount is not zero, skipped silently when it is. `sdrt` (UK stamp duty reserve tax) is a `TAX` on the row's asset.
- **`overnight refund`** (money given back for an overnight fee) is an `INTEREST` with no asset: a `FEE` or `TAX` is a
  cost and a `DEPOSIT` is capital, so income is the honest type. Its cash is the absolute amount whatever sign the file
  gives, and its description keeps the type (`overnight refund: daily`).
- **Linked charges** ([rules](parse_contract.md#linked-charges)). Once the file is read, a `FEE` or `TAX` whose
  `Position ID` names exactly one `open position` row is linked to that `BUY` (`_link_existing_charge`), so a fee
  listed before its opening links too. An overnight fee has no symbol of its own and takes the buy's asset.
    - The charge stays free with no opening, two openings with the same ID, `-` or no column, or an `SDRT` on another
      symbol than its buy.
    - An `overnight refund` is an `INTEREST`: never linked.
    - A withdrawal fee (`withdraw fee`, `withdrawal conversion fee`, no `Position ID`) links to the `WITHDRAWAL` whose raw
      `Date` cell is identical (it carries the second), when exactly one `withdraw request` row of the file has it
      (a row left out counts) and both have the same currency. Otherwise it stays free. Amounts are not changed.
- **Unknown types** go to the shared notice `rows_not_recognized`, an unreadable date or a missing symbol to
  `rows_unreadable`; an empty result adds the coded warning `no_valid_transactions`.
- **Asset and currency** come from `Details` (`SYMBOL/CCY`, such as `NKE/USD`): the symbol is the fake asset's
  `extracted_symbol` (no ISIN, no name), and what follows the slash is the currency of the row's `Amount`. When
  that is no currency (`SYN/EURO`), the row goes to `rows_unreadable`: it is never read in dollars. The `Details` of a
  deposit, a withdrawal or an interest are free text.
- **Without that shape**, the whole text is the symbol and the currency is USD. `BUY`, `SELL` and `DIVIDEND` without a
  symbol are skipped (`rows_unreadable`).
- **Known gap**: eToro states `Amount` in the account currency. In the sample, the `Amount` of each `KER/EUR` dividend
  equals its `Realized Equity Change`, yet the row is tagged EUR; the user page asks the user to check such rows.
- **Quantity** from `Units` (`-` reads as 0, and a `FEE` always has 0). Signs are set by type: `SELL` quantity, `BUY`,
  `FEE` and `TAX` amounts negative.
- **Numbers**: parentheses mean negative; with both `.` and `,` the last one is the decimal mark; a lone `,` is decimal
  when at most two digits follow it.
- **Dates**: `DD/MM/YYYY HH:MM:SS` or `DD/MM/YYYY`, else a warning and the row is skipped. Warnings are plain English
  strings.
