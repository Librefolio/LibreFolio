# 🧭 Import rules

The rules every BRIM plugin follows when it turns a report into transactions: what it copies, what it never
computes, which date it records, which rows it leaves out, and how it words its warnings.

---

## 🧭 Import philosophy & currency rules {: #import-philosophy-currency-rules }

A BRIM plugin is a **faithful transcriber, not a re-calculator**. These rules are mandatory for every new plugin:

- **Verbatim / copy-paste import.** Import the numbers exactly as they appear in the broker's report. Do not
  recompute totals, prices or amounts; transcribe them.
- **No forex system.** A BRIM plugin **never** invokes the FX subsystem and **never** converts amounts with the
  report's own exchange-rate column. If the export has a rate column (e.g. Fineco's *Cambio*), **ignore it**.
- **Currency from the source.** Derive each transaction's currency from the broker's own currency column (per row)
  and tag **every** monetary figure in that row with it. One file may contain several currencies: keep them as
  reported.
- **Delimiter detection.** Always resolve the separator with `self.detect_csv_delimiter(file_path)`: **never
  hardcode** `,` or `;`.
- **Multiple export layouts.** When a broker ships more than one layout (with and without commission columns, say),
  detect the variant **dynamically**: locate the header row and branch on the actual column set, never on a fixed
  line offset ([several export formats](#one-plugin-several-export-formats)). `io.find_header_row` finds the row
  (`exact=True` when one label sits inside another, as XTB's «Time» in «Open time»); `io.label_index` and
  `io.build_col_index` map the labels to columns, the first column winning a repeated label.
- **Sign conventions.** Set signs per `TransactionType` ([the table](signs_and_pairs.md#sign-conventions)), but take
  the **magnitudes** verbatim from the report.
  A figure the broker signs, whose sign neither its type nor the charge inside it explains (a sale or a dividend of money
  out, a buy or a fee of money in), is never turned round: the row is left out under `rows_not_recognized`, with the
  reason `<TYPE> with an unexpected sign` (the developer, 15/12/2026). `cash_sign_fits` in `_brim_io.py` answers the
  question from `TX_TYPE_METADATA`; Avanza, Bux, Swissquote, Bitvavo, XTB and Trade Republic follow it.
- **One source row may emit several transactions.** Keep economic legs explicit: securities-only buys can be
  `DEPOSIT + BUY`, sells `SELL + WITHDRAWAL`, maturities `SELL at par + INTEREST`, snapshots `DEPOSIT + ADJUSTMENT`
  seeds.
- **Fake asset IDs.** Emit high positive fake asset IDs (keyed by ISIN/ticker) plus `BRIMExtractedAssetInfo`, so the
  core can drive the asset-matching UI ([Fake asset IDs](#fake-asset-ids)).

### 🔤 Encoding fallback {: #encoding-fallback }

Never open an export with a fixed encoding such as `open(file_path, encoding="utf-8-sig")`: banks and Excel on
Windows often write Windows-1252 or Latin-1, and a UTF-8 read fails on the first accented byte.

- Read text with `self._open_text(file_path)` (add `newline=""` when the stream feeds `csv` and line endings must be
  kept) or through `_brim_io.read_rows`.
- The suite enforces it (class `TestWindows1252Invariance`): `test_no_plugin_opens_files_with_a_fixed_encoding` fails
  on any `open(..., encoding=...)` in a module of a `broker_*/` plugin folder.
- `test_sample_parses_identically_when_saved_as_windows_1252` requires every non-ASCII CSV sample, re-saved as
  Windows-1252, to be detected and parsed identically by each plugin that accepts the original.

### 🔢 Numbers written as text {: #numbers-as-text }

Read them with `_brim_io.read_decimal`, never with `Decimal(text)` or a local parser:
`io.read_decimal(value, comma="groups", drop="€$£")`. With both `,` and `.`, the last one is the decimal mark for every
broker; the arguments say the rest. A plugin that must be stricter than that keeps its own pattern (Deblock does).

| Argument | What it says about the broker's file |
|---|---|
| `comma` (lone comma) | `decimal`, `groups` (thousands), `unreadable`, `decimal_up_to_two` (decimal with at most two digits after it) or `groups_before_three` (thousands with exactly three) |
| `drop` | The characters written around or inside a number: the inside of a regex character class |
| `dot_groups` | A lone dot groups thousands (Italian-style files) |

`to_decimal_it` and `to_decimal_plain` are its shortcuts for cells that may already hold a number (XLSX);
`to_decimal_symbols` reads a decimal comma with € $ £ and spaces around (Bitvavo, Crypto.com, Relai).

### 📆 Dates written as text {: #dates-as-text }

Never write a `strptime` loop in a plugin. Remove what the broker writes around the date, then hand the text to
`_brim_io`:

| Call | Reads |
|---|---|
| `io.read_date(text, formats)` | The day, by the first format that takes the whole text |
| `io.read_datetime(text, formats)` | The same, keeping the time |
| `io.read_iso_date(text)` | The day of an ISO 8601 text; with `date_z=True` also a «Z» after a date alone (`2024-03-05Z`) |
| `io.to_date(value, formats)` | A cell that may already hold a date (XLSX) |

A date inside a longer text (a pattern) or one that needs a time zone stays the plugin's own reading. A label read
without its accents goes through `io.fold_accents` (DEGIRO, Disnat).

---

## 📅 The operation date, and only settled rows {: #operation-date }

Record every transaction on its **operation date**, the day the operation was made (the trade date), never on the
settlement or value date. The movement is recorded when it happens, not when the systems process it: in between the
money is already gone and cannot be used, so hiding it would be wrong.

!!! example "A subscription during a placement"

    A subscription ordered on 17/02, whose issue and cash debit come on 25/02, is a `BUY` dated 17/02. LibreFolio
    shows the position at cost and the cash already gone in between, which is what happened. There is no exception
    for a placement or an IPO.

The report's other dates only tell whether the row is stable and booked, read from the columns the report has:

| The report has | A row is provisional when | Reference |
|---|---|---|
| A **status** column | It says reserved, cancelled or pending (known), or a word the plugin does not know (unknown) — see [the next rule](#known-and-unknown-rows) | — |
| A **value or settlement date** | That date is after the server's today (`server_today()` in `backend/app/utils/datetime_utils.py`, never the browser's date) | Fineco, notice `fineco_not_yet_settled` ([Fineco notes](../../../backend/brim/architecture/fineco.md#plugin-fineco)) |
| A **known period** | It compares with the period's end instead | Danske Bank, notice `excluded_not_yet_settled`, for custody trades valued after the cash statement's last day ([Danske notices](../../../backend/brim/danske_bank/charges_and_notices.md#danske-notices)) |
| Neither | The operation date itself is after today | — |

- **A provisional row is left out whole**, with every transaction it would have produced (its fee, its premium), and
  arrives with the next import.
- **Say so** with one `severity="info"` notice per reason (a `code`, `context.count`, the rows as
  [evidence](wizard.md#brim-evidence)), never a warning: nothing is wrong, the rows are simply not final yet.
- **Balances in operation-date terms.** A report set that compares balances with the bank's, as Danske Bank does, adds
  what is still **in flight** on a day: the cash and quantities of the trades the set imports with an operation date
  up to that day and a value date after it (`_Analysis.in_flight`).
- **The opening.** The set opens on the eve of the oldest operation date of the export, even when the cash statement
  starts later: the statement's first balance then stands for the opening
  ([Danske Bank → Truth points](../../../backend/brim/danske_bank/truth_points.md#truth-points)).
- **The one exception is the Generic CSV**: its files are the user's own, so the date column the user maps is the
  transaction date, whatever it means (`trade_date`, `value_date` and `settlement_date` are all aliases of its `date`
  column, [Generic CSV](../../../backend/brim/generic_csv.md)).

### 🗓️ Which date each plugin records

A column that only the plugin's own tests read is not a date the plugin uses. Every plugin with both dates in its
report records the operation date:

| Plugin | Column recorded |
|---|---|
| Directa | `Data operazione` |
| DEGIRO | `Datum` / `Date` |
| InvestEngine | `Trade Date/Time` |
| Saxo | `Trade Date` |
| Crédit Agricole | `Data operazione` for securities, `Data Op.` for cash |
| Schwab | `Date`: of `03/01/2025 as of 02/28/2025` the first date counts |
| Fineco, Danske Bank | The operation date |
| Disnat | `Date de transaction`; `Date de règlement` only for a row whose trade date is `-` (a dividend has no other date) |
| Avanza, Intesa, Rabobank | Their `Valuta` is a *currency* column, never a value date |

`test_brim_operation_date.py` (`./dev.py test external brim-operation-date`) fixes this per plugin, on rows whose two
dates differ: a plugin that switches to the value date fails it.

---

## 🔊 Known rows quietly, unknown rows loudly {: #known-and-unknown-rows }

Leave a row out only for a reason the plugin can name.

| The row is | What the plugin does | Example |
|---|---|---|
| **Known and safe to leave out** — a blank, header or total row, a reservation, a row the broker marks as cancelled, a duplicate of another row | No notice; at most one backend log line per reason (`logger.info(…, reason=…, count=…)`) | Danske Bank's `reservation`, a cash row labelled `Varaus` (*reserved, not booked*) |
| **Unknown or unreadable** — a type, status or description the plugin does not recognise; a date, amount or required field it cannot read | Leave it out and say so: one `severity="warning"` notice per reason (a `code`, `context.count`, the rows as evidence) carrying `context.report_issue = True` | Danske Bank's `excluded_status`, the rows whose `Tila` is neither executed nor booked |

- **In a report set** a known row keeps its place in the set's accounting: an `excluded` outcome with its reason,
  counted in the summary's `reasons` and labelled in the wizard by `importWizard.reportSet.reason.<reason>`.
- **`RowSkips` builds the warning for you** ([Rows left out](wizard.md#row-skips)): the plugin collects the rows and
  returns two shared notices, instead of a string warning per row.
- **The wizard** shows the link *open an issue on GitHub* under such a warning, on every instance, self-hosted or
  hosted ([`context` keys](wizard.md#context-keys-the-frontend-understands)): users become the canaries of a broker
  whose export changes.
- **Never silently** leave out a row that may carry an economic effect (a split, a fee, a tax, a currency conversion)
  unless the plugin knows that is safe: a row it cannot import is unknown.
- **A row read only in part is unknown too**: list it (e.g. the fee and tax columns of Trade Republic's older Dutch
  CSV, not imported).
- **Provisional rows** ([operation date](#operation-date)) are neither: they keep their info note.
- **`report_issue` on an info note** serves a plugin that imports a row but doubts its own reading: Fineco's
  `fineco_incomplete_rows` imports the rows missing a required number and asks the user to open an issue if the file
  is right.

### 🧪 Stable and beta plugins

- **Every plugin follows the rule**: it uses `RowSkips`, or its own codes with `context.report_issue`.
- **A beta plugin also invites the user to help.** A row it cannot import safely is left out (the other rows are
  imported) and its warning carries `beta: true` beside `report_issue`: the wizard words the invitation and links the
  *🧪 Beta importer problem* form, so the users become the canaries that get the importer out of the beta. The flag is
  set in one place: the plugin overrides `is_beta`, and `parsing.py` copies `beta` into every notice with
  `report_issue` ([Rows left out](wizard.md#row-skips)). A row that is still imported and a whole-file «no valid
  transactions» carry no link.
- **Leaving the beta** removes `is_beta` in the same change that removes the 🧪 label: a test compares the plugins
  that declare it with the cards of the user guide. A plugin that has not adopted `RowSkips` yet is in
  `ROW_SKIPS_PENDING` of `test_brim_row_skips.py`.

---

## 🔢 Digits of a figure {: #decimal-places }

Every figure a plugin emits must fit its `transactions` column (the types are in
[Decimal Columns](../../database/column_types.md#decimal-columns)):

| Figure | Digits before the point |
|---|---|
| `quantity` | 15 |
| Cash amount | 15 |
| Per-unit `cost_basis_override` (like the prices) | 12 |

Any of them keeps at most 15 significant digits, and every decimal place within them. A `cost_basis_override` is never
negative (0 for a gift or the new shares of a split): below 0, the batch refuses its row when the user saves it
(`costBasisNegative`, see [Cost basis sign](../../../backend/transactions/service/input_limits.md#cost-basis-sign)).

- **Read from the file: a plugin never rounds it.** A figure the report states goes in as written (the verbatim rule).
  One step does the rounding for every plugin, in `services/brim/parsing.py` after `plugin.parse`: a value of
  `quantity`, `cash.amount` or `cost_basis_override.amount` with more than 15 significant digits is rounded to the 15th,
  half to even, and one `values_rounded` warning says so (`context {count}`, a table with position, date, type, asset,
  field, file value and stored value; no issue link, the row is imported). A figure with more digits before the point
  than its column takes is not rounded: the batch refuses its row when the user saves it (`integerDigitsExceeded`,
  with the maximum; see
  [Decimal limits](../../../backend/transactions/service/input_limits.md#decimal-limits)).
- **Computed by the plugin: rounded, explicitly.** A derived figure can have any number of digits: a per-unit cost as
  a total divided by the quantity (`1000 / 3`), a bond price divided by 100. Round it where it is computed, with the
  one helper `round_computed_value(value, model, column_name)` (`backend/app/db/precision.py`).
- **What the helper does.** On a `RealDecimal` column, `ROUND_HALF_EVEN` at the 15th significant digit, every decimal
  place within them kept (`1000 / 3` → `333.333333333333`); a value that already fits comes back as it is. That always
  brings the result within the significant digits, never within the digits before the point: the confirmation
  refuses a value past them with `integerDigitsExceeded`.
- **Where it is called.** `broker_intesa/plugin.py` on the patrimonio seed's per-unit cost;
  `broker_credit_agricole/_booking.py` on the per-unit cost of a bond received by succession, its price divided by
  100; `_brim_io.py` on a reward's per-unit value from the file's total (`reward_unit_value()`) and on the ratio a
  split row suggests (`possible_split_todo()`, through `exact_split_ratio()` of `financial_math/splits.py`).
- **An exponent past ±100 is refused while parsing.** `Currency` itself refuses an amount whose exponent
  (`Decimal.adjusted()`) is outside ±100, whoever builds it (`check_decimal_exponent()` in
  `backend/app/schemas/common.py`). A plugin that builds such a `Currency` fails while it parses (pydantic's
  `ValidationError`, a `ValueError`), not at confirmation.

No real report comes near the exponent limit: no column takes more than 24 digits before the decimal point, and a
figure of 15 significant digits near `1E-100` is no price, quantity or amount a broker writes.

---

## 🗣️ Warning language follows the input format {: #warning-language }

A plugin's user-facing `warnings` (and any `BRIMAssetNotice.reason`) are written in the language of the export it
parses. Code, comments and docstrings stay in English.

- **One-language broker.** For a single-nation broker whose report exists in one language — Crédit Agricole, Directa
  and Intesa Sanpaolo (Italian) — emit the warnings in that language.
- **Notes with a code and context** can be worded by the wizard in the user's language
  (`importWizard.brimNotice.<code>`); the plugin's own text is then the fallback. Danske Bank, whose files are Finnish,
  writes it in English.
- **Fineco** reads only the Italian export, but its one plain warning (*No valid transactions found in file*) is in
  English; its rows left out go to the two shared notices of `RowSkips`, and its two info notes,
  `fineco_not_yet_settled` and `fineco_incomplete_rows`, are written in Italian.
- **The shared `RowSkips` notices** are worded by the wizard in the user's language; only the *Reason* column of
  their evidence is the plugin's text.
- **Differently localized layouts** (a UK vs. IT Fineco file, a non-Italian Crédit Agricole entity): detect the
  format and emit each variant's warnings in its own language.

??? info "One layout in many languages: DEGIRO"

    DEGIRO's Account Statement has the same twelve columns in every language, so the layout cannot tell the
    language, but the header can. `broker_degiro/plugin.py` (`_detect_language`) counts, per language, how many of
    the file's named columns are among that language's header names (`_HEADER_WORDS`; `ISIN` and `FX`, the same
    everywhere, do not count).

    It picks the best language only with at least three matches and no tie (`_MIN_LANGUAGE_MATCHES`). A word two
    languages share decides nothing on its own (`Datum` is Dutch and German), and any other header gets English.

    The language chooses the messages only (`_MESSAGES`: English, Dutch, German, French, Spanish): rows are
    classified with the words of every language, because one DEGIRO file can mix them.

### 🌐 When the UI language wins

The user reads the file's language only if the notice code has **no** `importWizard.brimNotice.<code>` key. The
wizard resolves a notice with `resolveBrimNoticeMessage` (`frontend/src/lib/features/transactions/resolveBrimNotice.ts`):
a key, when it exists, replaces the plugin's message with the text in the UI language; without one, the plugin's
`message` is shown as written.

- **DEGIRO on purpose has none.** The `degiro_*` codes have no key, and
  `test_no_i18n_key_overrides_the_language_of_the_file` (`test_brim_degiro.py`) fails if one is added.
- **An info note the user must read is in the four languages.** A note explaining what the import did on purpose (a
  tax refund booked as interest, rows not settled yet, rows of another account left out) gets both keys,
  `importWizard.brimNotice.<code>` and `importWizard.brimEvidence.<code>`, in the four catalogues, whatever the
  file's language. The plugin's own `message` and `comment` stay as the English fallback.
- **Who follows it.** Trade Republic's three notes (`traderepublic_tax_refund`, `traderepublic_not_yet_settled`,
  `traderepublic_other_account`), the Scalable notices, Fineco's two notes and Danske Bank's `danske_trade_charges_*`
  notes. The other notes of DEGIRO, Crédit Agricole and Danske Bank keep the file's language.
- **Figures in a keyed notice are written by the wizard, not by the plugin.** Send them in the notice's `context` as
  plain decimals (`"5.000000"`), under the names the wizard knows (`BRIM_FIGURES` in `resolveBrimNotice.ts`):
  `amount`, `cash`, `charges`, `nominale`, `delta` and `delta_abs` are money in the context's `currency` (`delta_abs` is the size of `delta` with no sign: a wording that does not say which figure is taken from which uses it), `price` is a unit price in
  it, `quantity` and `added_quantity` are units of an asset. Send `currency` with them, and let the wording name it
  once, through the amount (`{amount}`, never `{amount} {currency}`): the wizard writes it with the currency's symbol,
  flag and code, the separators of the user's language, and masks it under «Hide amounts». A figure under any other
  name is shown as sent.
- **Field todos** follow the same rule, keyed by their `reason_code` under the same namespace and resolved by
  `resolveBrimTodoMessage` (same file), wherever the wizard and the bulk editor list them. A todo gets a key only
  when its message has no file language to honour, like the Generic CSV's `corporate_action` or the shared
  `reward_value`; every other todo keeps the file's language.

**Evidence comments.** The comment under a notice's evidence table follows the same contract in its own namespace:
`importWizard.brimEvidence.<code>` (the notice's `code`, with its `context` as values) replaces the
[evidence](wizard.md#brim-evidence)'s `comment` when the key exists (`resolveBrimEvidenceComment`, in
`resolveBrimNotice.ts` too, called by `BrimNoticeList.svelte`).

- There is one key per notice, so a notice with several commented tables shows the same text under each; a key only
  replaces, so a table without a `comment` stays without.
- The caption needs no key: an empty `title` gets the wizard's own, `importWizard.evidenceRowsTitle` (*Source rows*,
  *Righe del file*), where the table folds behind its caption (the confirmation modal); the parse-detail modal shows
  such a table without a caption.
- The Scalable plugins write in English, so they leave `title` empty and give each of their ten notice codes both
  keys: the user reads message, caption and comment in the UI language. `TestWhatTheWizardWords`
  (`test_brim_scalable.py`, `./dev.py test external brim-scalable`) holds them to it: both keys for every code in the
  four catalogues, and no title on the samples' evidence tables.
- A plugin that writes in its file's language gives its evidence no key either.

---

## 🆔 Fake asset IDs {: #fake-asset-ids }

Asset-linked transactions reference a *fake* high positive asset id at parse time; the core maps it to a real asset
later. Allocate them yourself, grouping rows of the same asset:

```python
next_fake_id = FAKE_ASSET_ID_BASE          # 2**31 - 1 high positive sentinel
asset_to_fake_id: dict[str, int] = {}
extracted_assets_raw: dict[int, dict] = {}

asset_key = isin or ticker                 # stable key per asset
if asset_key in asset_to_fake_id:
    asset_id = asset_to_fake_id[asset_key]
else:
    asset_id = next_fake_id
    asset_to_fake_id[asset_key] = asset_id
    extracted_assets_raw[asset_id] = {
        "extracted_symbol": ticker or None,
        "extracted_isin": isin or None,     # None for crypto
        "extracted_name": name or None,
    }
    next_fake_id -= 1
```

Return them as `BRIMExtractedAssetInfo` in `BRIMParseOutput.extracted_assets`. Every `tx.asset_id` must appear as a
key (checked by `test_extracted_assets_consistent_with_transactions`).

---

## 🔀 One plugin, several export formats {: #one-plugin-several-export-formats }

A single broker often ships several export layouts (e.g. Revolut *invest* vs *crypto*). **Do not create two
plugins** unless the files are genuinely indistinguishable and the user must choose. Instead:

1. Make `can_parse` return `True` for **any** owned layout (detect by header).
2. In `parse`, read the header row, pick the variant, and dispatch to a private helper (`_parse_invest(...)` /
   `_parse_crypto(...)`), keeping one `BRIMProvider` class.
3. Register **one sample per variant** in `sample_reports/` and list every filename substring in
   `test_file_patterns`:

```python
@property
def test_file_patterns(self) -> List[str]:
    return ["revolut-invest", "revolut-crypto"]
```

The test suite loops over every matching sample, so each variant is exercised.
