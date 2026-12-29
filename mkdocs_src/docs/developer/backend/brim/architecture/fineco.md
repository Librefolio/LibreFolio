# 🏛️ Fineco {: #plugin-fineco }

`broker_fineco/plugin.py` reads the *Movimenti Dossier Titoli* report, CSV only. It is stable: the
[providers list](../providers_list.md) shows it so, and the user page ends with its known limitations (verified on a
*regime amministrato* account only; *regime dichiarativo*, funds and BTP not yet seen on real exports).

## 🧾 Layout

- **Detection**: within the first 15 lines, `operazione`, `data valuta`, `isin`, `controvalore` and the `dossier`
  metadata marker. The header is the first row whose first cell is `Operazione`; the metadata above it (`Dossier:`,
  `Intestatario:`, `Titoli e operazioni`) is skipped.
- **Columns by position**: 0 `Operazione` (trade date) · 1 `Data valuta` (value date) · 2 `Descrizione` · 3 `Titolo` ·
  4 `Isin` · 5 `Segno` · 6 `Quantita` · 7 `Divisa` · 8 `Prezzo` · 9 `Cambio` (ignored) · 10 `Controvalore`.
- **The layout with commissions** has a header longer than 11 cells. Columns 11 to 14 are summed (absolute values)
  into one `FEE` in EUR (`FEE_CURRENCY`, tag `fee`) when the sum is positive. The real export has a single one,
  `Commissioni amministrato`, in column 11.
- **Type**, by lower-cased substring of `Descrizione`: `compravendita` with `Segno` `A` or `V` → `BUY` or `SELL`,
  `dividendo` → `DIVIDEND`, `cedol` → `INTEREST`, `rimborso` → `SELL`, `aumento capitale` → cashless `ADJUSTMENT`.
- **Unmapped rows** and short rows are left out ([Rows it cannot import](#rows-it-cannot-import)).
- **Currency**: `Divisa`, EUR when empty. **Numbers**: a value containing `,` is Italian (`.` thousands), otherwise a
  dot decimal.
- **Assets** are keyed by `Isin`; a row without one gets an asset of its own (`UNKNOWN_ROW_<n>`). Every transaction,
  `FEE` included, carries the row's asset.

## 💶 The commission is inside the `Controvalore`

In a `Compravendita titoli` row, the `Controvalore` of a purchase already includes the commission, and that of a sale
has it already taken off (seen on the real export shared in GitHub discussion #49).

So, with a positive commission sum and a readable `Controvalore`, a `BUY` is booked for `Controvalore − commission` and
a `SELL` for `Controvalore + commission` (`_net_of_commission`). Each is followed by the `FEE` of the commission,
linked to it: `BUY + FEE = −Controvalore`, `SELL + FEE = +Controvalore`.

!!! example "A purchase with its commission"

    A purchase row prints `Controvalore` 1,000.00 and `Commissioni amministrato` 2.00. The plugin books a `BUY` of
    −998.00 EUR and a linked `FEE` of −2.00 EUR: together −1,000.00, the cash that left the account.

**Left untouched**:

- dividends (net of tax), `Stacco Cedole`, `Aumento capitale`, `Rimborso`, rows with no commission;
- a blank or unreadable `Controvalore` (cash stays 0) and the 11-column layout;
- a purchase whose commission exceeds its `Controvalore`: left as printed, never inverted;
- a `compravendita` whose commission cannot be read: booked at its `Controvalore`, with the shared warning `charge_unreadable`.

??? info "Open questions"

    - Does the `Controvalore` of a `Rimborso` hold a commission?
    - On a row whose `Divisa` is not EUR the same arithmetic is applied, the cash tagged with the `Divisa` and the
      `FEE` in EUR. Whether the `Controvalore` is in the `Divisa` or in euro is not settled.

## 📅 Dates and settlement

- **The operation date.** Every transaction of a row is dated with `Operazione`, or with `Data valuta` when
  `Operazione` is empty or unreadable (`DD/MM/YYYY`). The commission `FEE` and the maturity `INTEREST` take the row's
  date. This is the plugin guide's rule *The operation date, and only settled rows*
  ([Import philosophy](../../../architecture/patterns/brim_plugin_guide/import_rules.md#import-philosophy-currency-rules)).
- **Only settled rows.** `Data valuta` only decides whether the row has settled. A row whose `Data valuta` (or
  `Operazione`, when `Data valuta` is empty or unreadable) comes after the server's today (`server_today()`) has not
  settled yet.
- **Left out whole**, before its type is read: no transaction, no commission `FEE`, no maturity `INTEREST`, no asset
  extracted. Typically a trade of the last one or two working days, whose value date (T+2) is still ahead at export
  time.
- **One `info` notice**, `fineco_not_yet_settled`, `context` `{"count": n}`, lists those rows as evidence (the file's
  header, their line numbers, an empty title so the wizard shows its own). No warning: the rows arrive with the next
  export, once settled.
- **No empty-file warning.** A file that yields no transaction because of such rows gets no *No valid transactions
  found in file* warning: the notice already says why.

## 🔢 A required number missing

A column the row's transaction is built from gives no number, blank or unreadable (`REQUIRED_NUMBER_COLUMNS`):
`Quantita` for `BUY`, `SELL` (`rimborso` included) and `ADJUSTMENT`; `Controvalore` for `BUY`, `SELL`, `DIVIDEND` and
`INTEREST`; never `Divisa` (EUR when empty) or `Prezzo`.

- **The row is still read.** An empty `Controvalore` reads 0, and an empty `Quantita` leaves a quantity of 0, which the
  schema refuses (a validation issue).
- **One `info` notice**, `fineco_incomplete_rows`, `context` `{"count": n, "report_issue": true}`, lists the rows; its
  evidence adds a last column, `Campo vuoto`, naming the empty field(s). A row left out for its date is not counted.
- **The message** says the import may be wrong and asks the user to check the rows and, if the file is right, to open
  an issue on GitHub: `report_issue` puts the link under it
  ([`context` keys](../../../architecture/patterns/brim_plugin_guide/wizard.md#context-keys-the-frontend-understands)).

## 📈 Above par

A `rimborso` `SELL` whose `Titolo` passes `_brim_io.looks_like_bond` (`BTP`, `BOT`, `CCT`, `CTZ`, `BUND`, `OAT`,
`OBBLIG`, `CCTEU`, `BOND`), with `Prezzo` above 100, goes through
`model_bond_maturity(ctv=Controvalore, price=Prezzo, held_qty=|Quantita|)`. It yields a `SELL` of the par principal and
an `INTEREST` for the surplus (tag `maturity_premium`).

## 🚮 Rows it cannot import {: #rows-it-cannot-import }

`RowSkips` (`_brim_io.py`) collects them ([Rows left out](parse_contract.md#brim-row-skips)).

- **`rows_unreadable`**: a row with fewer than 11 cells, with no readable date (neither `Operazione` nor `Data valuta`), or
  with an empty `Descrizione`; a row with an unreadable commission whose cash does not hold it (any but a `compravendita`
  with a `Controvalore`).
- **`rows_not_recognized`**: a row whose `Descrizione` the plugin does not map, or a `compravendita` with a `Segno`
  other than `A` or `V`.
- **Each notice** is a `warning` with `context.report_issue`, so the wizard shows the link *open an issue on GitHub*.
  The evidence is the file's header, a last column *Reason* and the rows' line numbers.

Adopting `RowSkips` is what leaving the beta requires
([BRIM Plugin Guide → Rows left out](../../../architecture/patterns/brim_plugin_guide/wizard.md#row-skips)). The rows left out
for their date (not settled yet) keep their info note.

## 🌐 Language

- **One plain warning**, *No valid transactions found in file*, is an English string (coerced to a `warning` notice
  with code `legacy`), although the guide wants the export's language, as the module docstring admits.
- **Every other message is a notice**: the wizard words it in the user's language from its code
  (`importWizard.brimNotice.<code>`, `importWizard.brimEvidence.<code>`). The two info notes above are in Italian.
- **Generated legs.** Their descriptions (`Commissioni: …`, `Rimborso a scadenza — premio/rivalutazione oltre la
  pari: …`) are Italian too.

## 🏷️ Version

`plugin_version` is 1.6.0. A file parsed by an older version shows as stale (`parse_is_stale`) until it is parsed
again.

??? info "Data from an earlier version"

    - **Files imported before 1.3.0** have their transactions dated with `Data valuta`. The duplicate check compares
      exact dates ([Deduplication](workflow.md#deduplication-logic)), so the same rows imported again come back with
      their earlier `Operazione` date and are not recognised as duplicates.
    - **No code bridges the two**: the next imports carry the operation date. To move over once, delete the Fineco
      transactions those files created and import the files again, or import only from the day after the last
      imported day. The user page says the same.
    - **Files imported before 1.4.0** counted the commission twice (the full `Controvalore` plus a `FEE`): a purchase
      too low in cash, a sale too high. Nothing corrects them in place; delete the Fineco transactions those files
      created and import the files again.
