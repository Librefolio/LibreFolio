# 🔗 Crédit Agricole — Pairing and balances

What `combine` pairs, what the balances say about the cash, and the combined file it writes. Part of the
[Crédit Agricole Importer](index.md); row classes: [Detection and rows](detection.md#row-classes).

---

## 🔗 Pairing securities and account rows {: #pairing }

A securities row and an account row are the **same fact** when they have:

- the same **kind of fact** (`coupon`, `buy` ↔ `trade_buy`, `redeem` ↔ `redemption`, `matured` ↔ `maturity`);
- the same **amount to the cent**, rounded half-up on both sides (`1000,005` = `1000,01`; known limit: `1000,015`
  ≠ `1000,01`);
- the **same value date** (`Data valuta` against `Data Val.`);
- the same currency.

The operation date is **not** in the key: the two rows of one fact often have different operation dates (an order
on the 17th, the debit on the 25th). A row without a value date, an amount or a pairing class takes part in no
pair.

Rows that share a key are paired by `core.assign`:

- one against one is a pair;
- identical twins (the same signature) pair without ambiguity, in file order;
- a larger group pairs when one assignment wins on the names (one name is a prefix of the other: the bank
  truncates labels);
- assignments are compared by **what each pair would import** (ISIN, withholding, name on the account side):
  candidates that would import different things are **ambiguous**, and every row of the group is left out of the
  pairs and flagged `ambiguous`;
- more than 8 candidates on a side are ambiguous without trying.

Nothing is guessed. A pair whose names are not compatible still pairs (the key is unique) and raises a
`name_mismatch` notice.

---

## 🧭 Outcomes and zones {: #outcomes }

Every row gets exactly one outcome (`pair`, `standalone` or `excluded`), a zone and, when it is not a plain pair,
a reason.

**Zones** are on the operation-date axis of the account and exist only when the set states a balance that opens
the history: `before` (up to the opening balance's day, or up to the [computed opening](#computed-opening)'s), `gap` (inside a [hole](#balances)) and `window`
(everything else). A set with no usable balance has no zone (empty `lf_zone`). A pair takes the zone of its
**account** row.

| Row | Outcome | Reason |
|---|---|---|
| Securities + account, paired | `pair` | — |
| Securities `transfer_in` | `standalone` | — |
| Securities with cash, **both** dates (operation and value) inside one hole | `standalone` | `in_gap` |
| Securities with cash, several account candidates and no certainty | `excluded` | `ambiguous` |
| Securities with cash, settling after the last day the account covers | `excluded` | `not_yet_settled` |
| Securities with cash and a `Controvalore`, **both** dates (operation and value) on days no account file covers, in no hole, not after the last covered day (or no account file at all) | `standalone` | `no_account` |
| Securities with cash, settling on a day no account file covers, and not `no_account`: no `Controvalore`, one date covered and the other not, or one date inside a hole and the other outside it | `excluded` | `outside_cash_coverage` |
| Securities with cash, the account covers its day and has no matching row | `excluded` | `no_counterpart` |
| Securities, causale not in the table | `excluded` | `unknown_type` |
| Securities or account row, currency code that does not exist | `excluded` | `invalid` |
| Account row, amount unreadable | `excluded` | `invalid` |
| Account row, several securities candidates and no certainty | `standalone` | `ambiguous` |
| Account coupon, dividend, redemption, maturity or ordinary row with no securities row | `standalone` | — |
| Account `COMPRAVENDITA` with no securities row | `standalone` | `no_counterpart` |
| A row of a file that lost the day to another download ([several downloads](detection.md#rule-m)) | `excluded` | `superseded` |

A `no_account` row is a purchase, coupon, redemption or maturity on days **no account export bounds**: before the first export,
or in a tract between two exports that state no balance. A day inside the period an account file declares (even when its
balances do not add up), or inside the stretch between two stated balances, never qualifies: there the account export has the
last word, and a securities row without its account row stays out. A `no_account` row is imported with the cash of its own
`Controvalore`, and the parse adds a [neutral leg](parse.md#neutral-legs) so that the cash never goes below zero. The quantities
of its purchases and redemptions count in the position truth of the opening.

The rule behind the asymmetry: **an account row is cash the bank really moved**, so it is never dropped for lack
of a pair — only for being unreadable. A securities row with cash and no counterpart, on a day the account
covers, cannot be imported alone without counting the money twice or leaving it without cash, so it is left out and said so.

### 🧮 Cash coverage {: #cash-coverage }

The cash coverage of the account (`cash_spans`) is the union of the periods the account files cover:

- a file whose balances add up (`opening + Σ rows = closing`, to the cent) covers the period its header declares
  (it may hold no row on the last day);
- any other file covers the days from its first to its last row.

The day compared is the securities **value** date against the account's operation-date days, so it can be wrong
by a day at the borders.

---

## ⚖️ Balances, intervals and holes {: #balances }

The account XLSX states two balances per file. Taken together, in date order, they cut the timeline in
**intervals**; each is classified by `explained_by_rows` (a pure function):

```mermaid
flowchart TD
    S["Two consecutive statements<br/>start (day S), end (day E)"] --> R["residual = (end − start)<br/>− Σ of the account rows dated after S up to E"]
    R --> U{"a row inside<br/>with an unreadable amount or currency?"}
    U -- yes --> BR["broken"]
    U -- no --> Z{"|residual| ≤ 0.01 ?"}
    Z -- yes --> CL["closed"]
    Z -- no --> N{"any row at all<br/>inside the stretch?"}
    N -- no --> HO["hole"]
    N -- yes --> BR
    CL --> O1["nothing to do"]
    HO --> O2["cash correction proposed,<br/>dated E (the end of the stretch)"]
    BR --> O3["warning, never a correction"]
```

| Interval | Meaning | Effect |
|---|---|---|
| `closed` | The rows between the two balances explain the change (within a cent) | none |
| `hole` | The change is **not** explained and **no row at all** lies in the stretch: no file covers it, so the difference is money the files do not show | a cash correction, proposed by the gap-fix, dated at the end of the stretch; warning `account_gap` |
| `broken` | The change is not explained **but rows are there** (or a row cannot be summed): the files say something that does not add up | warning `balance_chain_broken`; never a correction |

Only a `hole` becomes a correction, because a correction placed on a covered stretch could hide a row that is
missing inside it.

!!! example "A month with no account rows"

    The balance is 1,000.00 on 30 June and 900.00 on 31 July, and no row falls in July: a hole of −100.00,
    corrected at 31 July with a true cash of 900.00. If a file with the July rows arrives, the interval becomes
    `closed` and the correction disappears by itself.

??? info "Same-day statements, the opening, broken stretches"

    - Two statements on the same day (the `Saldo Finale` of a file and the `Saldo Iniziale` of the next, one day
      later) must agree within a cent; otherwise the day is conflicting and the chain is reported as broken.
    - The **opening** is the earliest `Saldo Iniziale` (by date) whose interval is `closed` or `hole`. If the first
      interval is `broken` — for instance a lone file whose bank cut the old rows — there is no opening and that
      balance is only a verification.
    - After the opening, a `broken` interval keeps the opening and the holes already found, and adds its warning.
    - A hole *after* a broken one is reported (`account_gap` with `corrected: false`) and its end balance is
      compared, never corrected: the difference is not the hole's alone.
    - A set whose files state no balance (CSV only) has no opening and no hole; the set notice `no_balance` says the
      cash is not compared with the bank.

### 🧮 The computed opening {: #computed-opening }

An account export without balances (a CSV) may start **before** the first stated balance. Its rows would run on the ledger
with no cash behind them until the correction of the stated day, so the cash would go below zero and Save All would
refuse. When the first covered day comes before the opening statement's day (`first ≤ opening day`), the opening truth
point **moves to the eve `E` of the first covered day** and its cash is worked out:

> `stated(E)` = the stated opening balance − the sum of the kept account rows with `E < date ≤ opening day`, in the
> statement's currency. [Cash in flight](#in-flight) at `E` is added as for any truth point.

- The opening positions are brought to `E`. Zones follow: rows up to `E` are `before`, later rows `window`.
- The stated balance stays as a **verification** on its own day: it comes out `ok` unless a row the bank moved was not imported
  (or sits in another currency than the statement's, which the sum leaves out).
- The truth line carries `lf_proof = computed:<day of the stated balance>:<the bank's balance at E>`, and `lf_value` that
  balance plus the cash in flight. The parse says it with the warning `opening_balance_computed` (`context`: `date`,
  `amount` = the bank's balance at E, the figure to compare with the bank's statement, `currency`, `statement_date`,
  `uncovered_from`, `uncovered_to`, `uncovered_days`): the
  figure is worked out from the rows, so an export that was incomplete makes it wrong.
- **Days no file covers** between `E` and the stated day (a weekend after the CSV's last row, a hole between two downloads) are
  days with no movement, like an empty day inside a file. The warning says which: `uncovered_from`, `uncovered_to` (the first
  and the last such day, empty when there are none) and `uncovered_days` (how many). The stated day's verification then flags
  a movement the files did not show.
- **Not computed**, everything as before: no account export states a balance; the stated opening is the first covered day;
  an account row in between has no readable amount; another balance the bank states lies inside the stretch (a file that does
  not add up: the bank's own figure is never replaced by a computed one); a securities row that has money and no account row
  has its operation or value day on an uncovered day of the stretch (the bank moved that money where the files show nothing,
  so "no movement on the uncovered days" would be false).
- **A later import older than the history** (`E` before the day LibreFolio's history already starts): the opening is dropped
  as every opening before the history is, and the stated opening day's verification (`lf_proof = replaces_opening`,
  `BRIMVerification.corrects_if_opening_dropped`) becomes a `gap` checkpoint there, as the stated opening was before it was
  computed.
- A securities row dated on `E` is a [row with no account export](#outcomes) unless an account file declares a period
  that contains `E`.

!!! info "A pair that straddles the opening"

    A pair dated by its securities row **before** the opening and booked by the bank **after** it sits on the ledger before the
    correction does, so the cash (or the title, for a sale) would be negative until the correction. The opening, the stated one
    and the computed one, therefore moves back to the **oldest securities date of those pairs** (`_opening_day`): same balance,
    in flight counted on the new day, positions up to and including it. The pairs recorded after the new day are ordinary rows
    after the opening. Nothing moves when an account row falls between the two days (the stated balance is not the one of the
    earlier day).

    The correction of a **hole** moves the same way (a pair purchased in the hole, paid after it), with one more condition: the
    new day must be after the last day the previous account file covers (its closing balance is a verification), else nothing moves.

---

## 📍 Truth points {: #truth-points }

`Analysis` turns the statements into the truth points the gap-fix compares with LibreFolio:

| Truth | Where it comes from | Becomes |
|---|---|---|
| **Opening** | The opening statement, or [the eve of the first covered day](#computed-opening) | a checkpoint (`opening`), with the cash and the opening positions |
| **End of a hole** | The `Saldo Iniziale` that closes a corrected hole | a checkpoint (`gap`), cash only |
| **Verification** | Every `Saldo Finale`; the stated opening when the opening is computed; a `Saldo Iniziale` that could not open or that closes a hole not corrected; the `Liquidità` of the securities header at its `Data Aggiornamento`, only when an account file covers that day | a verification: compared, **never corrected** |

The **opening positions** are the quantity of each title that the transfers from another dossier prove
(`exact:transfer_in`), brought to the opening day the way LibreFolio records it: the transfers up to the day, plus
the purchases and redemptions of the pairs recorded by then. A title with a maturity among its pairs has no proof
(the file says quantity 0).

They come from the imported rows themselves: a check on a re-import, not independent evidence.

### ✈️ Cash in flight {: #in-flight }

A pair is **recorded** by LibreFolio with the operation date of the **securities** row and **booked** by the bank
with the operation date of the **account** row. At the end of a day `D` the ledger holds the pair when
`securities date ≤ D`, the bank when `account date ≤ D`. A truth point is therefore stated in the terms of the
ledger:

```text
cash(D) = bank balance(D)
          + Σ amount of the pairs in the ledger and not yet in the bank   (order on the 17th, debit on the 25th, balance of the 20th)
          − Σ amount of the pairs in the bank and not yet in the ledger   (account row before the securities row)
```

The second case occurs too (an account row one or two days early).
`CashTruth.amount = stated + in_flight`.

---

## 📄 The combined file {: #combined-file }

`combine` writes one line per fact (a pair is one line with both halves) plus the truth lines, sorted by operation
date (a pair by the securities date), then the truth lines of that day. Cells are the file's own, **rewritten to a
form the parse can read back**: dates as `dd/mm/yyyy`, amounts in the Italian form (`1234,56`), quantities with a
dot (`1867.178`), even when the XLSX cell was numeric or a date.

Columns, in order:

- `lf_row_kind`, `lf_zone`, `lf_reason`, `lf_checkpoint`, `lf_source`, `lf_match_key`, `lf_value`, `lf_currency`,
  `lf_proof`;
- `securities:<column>` for each securities column (`Data operazione`, `Data valuta`, `Nome`, `Causale`, `Prezzo`,
  `Quantità`, `Controvalore`, `Divisa`);
- `account:<column>` for each account column (`Data Op.`, `Data Val.`, `Causale`, `Descrizione`, `Importo`,
  `Divisa`).

| `lf_row_kind` | When | Notes |
|---|---|---|
| `pair` | securities + account, paired | `lf_zone` is the zone of the account row; `lf_match_key` is `value date\|amount\|currency` |
| `standalone` | an account row on its own; a transfer from another dossier; a securities row `in_gap` | `lf_reason` as in [Outcomes](#outcomes) |
| `excluded` | an unpaired securities row, an unreadable row, a superseded row | `lf_reason` as in [Outcomes](#outcomes) |
| `truth_cash` | the opening (`lf_zone=before`) and the end of each corrected hole (`lf_zone=gap`) | `lf_checkpoint` is the day, `lf_value` the cash in the ledger's terms, `lf_source` e.g. `account#1:start`; `lf_proof` is `computed:<day>` for a [computed opening](#computed-opening) |
| `truth_position` | the opening positions | `lf_value` is the quantity, `lf_proof` is `exact:transfer_in` |
| `verification` | see [Truth points](#truth-points) | never a correction |

`lf_source` names the role and the line of the source, with the file number when the role has several files:
`securities:12`, `account#2:7`, `securities:12 + account#2:7` for a pair.

The `summary` of the table (kept in the file's sidecar and read by the wizard's analysis detail) holds the rows per
role, the outcomes, zones and reasons, the segments, the holes, the checkpoints, the verifications,
`balance_chain` (`ok`, `broken` or `none`) and the number of days with an `overlap_mismatch`.

The combined file gets a generated name, never an original's, and no dossier or account number
([testata](detection.md#testata)).
