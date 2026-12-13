# 🗂️ Exports, detection and row classes

How a file is recognised, how each row is classified, what the parse writes. Part of the
[Danske Bank Importer](index.md).

---

## 🗂️ Exports and roles

| Role | Export (wizard name) | Extension | `max_history` | Coverage axis | `must_cover` |
|---|---|---|---|---|---|
| `custody` | *Securities transactions* — eBanking **Sijoitukset → Tapahtumat** | `.xlsx` | `P1Y` | trade date (`Kauppapäivä`) | — |
| `cash` | *Cash statement* — the account transactions of the account's cash account | `.csv` | `P5Y` | value date (`Pvm`) | `custody` |

Both roles are `required` and `multiple`. The plugin sets `settlement_lag_business_days` to 5 and
`pre_checkpoint_policy` to `summarize`, and keeps the default history tag, `danske_bank`.

| Export | Required columns | Also read |
|---|---|---|
| custody | `Kauppapäivä`, `Arvopäivä`, `Sijoituskohde`, `Määrä`, `Kurssi`, `Summa`, `Tila`, `Toimeksiantotyyppi` | `Palkkio sis. Alv`; the currency of `Summa` — `Valuutta`, or the unnamed column right after `Summa` (default EUR); `Säilytystili`, the custody account, read for the account check only and never copied |
| cash | `Pvm`, `Saaja/Maksaja`, `Määrä`, `Saldo`, `Tila` | `Tarkastus`. There is no currency column: the account is in euro |

Dates are `d.m.yyyy`. Numbers may use a space, NBSP or narrow NBSP as thousands separator, a comma
or a dot as decimal separator, and a Unicode minus (`_to_decimal`).

## 🔍 Detection

`_file_kind()`, behind `can_parse` and `detect_role`, answers `custody`, `cash`, `combined` or
`None`:

- `.xlsx` (and `.xlsm`) — the first worksheet with data, read with `openpyxl` (values only), is
  `custody` when one of its first 20 rows (`_HEADER_SCAN_ROWS`) names every required custody column.
- `.csv` — decoded with the shared `TEXT_ENCODINGS` fallback (UTF-8 with or without BOM,
  Windows-1252, Latin-1) and split on `;`. A first row holding `lf_row_kind`, `lf_source`,
  `custody:Toimeksiantotyyppi` and `cash:Saaja/Maksaja` is `combined`.
- Otherwise a header among the first 20 rows naming every required cash column makes it `cash`.
- Headers match case- and space-insensitively, a literal `<br/>` counting as a space (`core.norm`).
  Any read error means «not ours».

`can_parse` accepts the three kinds, `detect_role` only the first two (`detection_priority` 100). A
downloaded combined file uploaded again is therefore an original without a role: the preview
reports it as `unknown_role`. No other plugin's `can_parse` accepts the sample exports, so the
wizard never offers *Read alone with ‹plugin›* for them.

`describe_member()` reports rows and coverage. A custody file also gets an `account_fingerprint`,
the SHA-256 of its sorted `Säilytystili` values. Custody files of different accounts make the
preview's `mixed_accounts`, and the set cannot be combined. Several accounts inside one custody
file only raise `mixed_accounts_in_file`.

---

## 📈 Custody rows

`_classify_custody()`: a `Tila` other than `Toteutettu` is `status`; a row without trade date,
value date, name or a non-zero quantity, or valued before its trade date, is `invalid`. Then the
order type decides:

| `Toimeksiantotyyppi` | Signs | Class |
|---|---|---|
| `Rajakurssi`, `Päivän kurssi`, `Pikakauppa` | `Määrä` > 0 and `Summa` < 0, or `Määrä` < 0 and `Summa` > 0; a `Kurssi` is required | `buy`, `sell` |
| `Tuotto` | `Määrä` > 0 and `Summa` > 0 | `income` |
| `Jakautuminen, vanha` | `Määrä` < 0, no `Summa` | `demerger_old` |
| `Jakautuminen, uusi` | `Määrä` > 0, no `Summa` | `demerger_new` |
| anything else | — | `unknown_type` |

A known order type with other signs is `invalid`.

## 💳 Cash rows

`_classify_cash()` checks in this order:

1. The label (`Saaja/Maksaja`) `Varaus` makes the row `reservation`, whatever its `Tila`: a hold
   the bank replaces with the booked movement. It is a known row, left out without a notice
   ([Finnish notices](charges_and_notices.md#finnish-notices)).
2. A `Tila` other than `Toteutunut` is `status`.
3. A row without a date, or with a zero or missing amount, is `invalid`.
4. The label and the sign decide (`_cash_label_class`):

| Label | Sign | Class | Becomes |
|---|---|---|---|
| `Osto <name>` | − | `buy` | half of a pair |
| `Myynti <name>` | + | `sell` | half of a pair |
| `<name> <10-digit reference>` | + | `income` | half of a pair |
| first word `Nosto` | − | `withdrawal` | `WITHDRAWAL` |
| first word `Vero` | − | `tax` | `TAX` |
| first word starting with `Palvelumaksu` | − | `fee` | `FEE` |
| first word `Korko` or `Hyvityskorko` | + | `interest` | `INTEREST` |
| any other credit | + | `deposit` | `DEPOSIT`, listed by the `deposit_assumed` notice: only the holder can pay into an equity savings account |
| any other debit, or a known word with the wrong sign | | `unknown_type` | excluded |

---

## 🧾 What the parse writes {: #danske-parse-output }

| Combined line | Transaction | Date | Quantity | Cash |
|---|---|---|---|---|
| `pair` of a trade | `BUY` or `SELL` | custody `Kauppapäivä` | custody `Määrä` | cash `Määrä` |
| `pair` of a `Tuotto` | `DIVIDEND` | custody `Kauppapäivä` | 0 | cash `Määrä` |
| `standalone` cash row | `DEPOSIT`, `WITHDRAWAL`, `TAX`, `FEE` or `INTEREST` | `Pvm` | — | `Määrä` |
| `standalone` demerger line | `ADJUSTMENT` | custody `Kauppapäivä` | custody `Määrä` | — |

A trade whose sum the file explains is booked at quantity × price, with its commission as a linked
fee ([The commission split](charges_and_notices.md#danske-commission-split)).

**The operation date.** Every transaction is dated with the day the operation was made: the plugin
guide's rule *The operation date, and only settled rows*, under
[Import philosophy](../../../architecture/patterns/brim_plugin_guide/import_rules.md#import-philosophy-currency-rules).

- What comes from the custody export takes its trade date, `Kauppapäivä`: a purchase made on the
  27th is a `BUY` of the 27th, whenever the bank moves its cash.
- For a `Tuotto` and a demerger line, the two custody dates are equal in the bank's exports.
- A cash-only row has no other date than its `Pvm`.
- Pairing, zones, `not_yet_settled` and `deferred_rows` read the **value date**, because the bank
  moves the cash on that day. The truth points bridge the two dates
  ([In flight](truth_points.md#in-flight)).

Cash is always EUR, taken as written. Every transaction is tagged `import` and `danske_bank`,
demerger lines also `demerger`. Each security gets one fake asset id per normalised name, with the
name as its only identifier (`extracted_name`): the exports carry no ISIN and no ticker.

`summarized`, `deferred` and `excluded` lines write no transaction (the last two feed the notices).
On a first import, the `standalone` rows of the `before` zone are written but dated before H0, so
the review hides them
([Import Wizard → Rows before H0](../../../frontend/components/features/import-wizard/report-sets.md#rows-before-history)).

??? info "Sets imported with an earlier plugin version"

    The wizard's duplicate check compares exact dates and amounts within 0.01
    ([BRIM Architecture → Deduplication Logic](../architecture/workflow.md#deduplication-logic)), so it does not
    recognise two kinds of older Danske transactions:

    - plugin 1.0.x dated pairs on the cash `Pvm` and demerger lines on `Arvopäivä`, a few days after the
      trade date a reimport uses;
    - plugin 1.1.x booked every trade at the whole sum, where a reimport books the gross plus a linked fee.
      The other rows are recognised.

    No code bridges them. Delete once the Danske transactions those files created — the `gap_fix`
    corrections included, so that the new import is a first import again — and import the whole set
    again, or import only from the day after the last imported day. The user page says the same.
