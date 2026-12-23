# 📡 Talking to the import wizard {: #talking-to-the-import-wizard }

What a BRIM plugin tells the import wizard besides its transactions: notices, evidence, rows left out, field todos,
per-asset notices and the dates the wizard checks itself. Part of the [BRIM Plugin Guide](index.md).

---

## 🧭 Pick the right channel

A plugin produces transactions and **what it could not do**; the second part drives the wizard's UI. Picking the right
one of the four channels is the most important design decision in a plugin:

| Channel | Field on `BRIMParseOutput` | The plugin is saying | Where it shows |
|---------|---------------------------|----------------------|----------------|
| Transactions | `transactions` | "I read this row" | Review table |
| Validation issues | `validation_issues` | "I read this row and the schema refused it" | Parse-detail modal, red |
| Notices | `warnings` | "Something about the **file** you should know", the rows it left out included | Parse-detail modal + confirmation modal |
| Field todos | `field_todos` | "I booked this row but a **specific field** is a guess" | **Correction step**, before the duplicate check |

!!! danger "A notice is not a todo"

    The line is **actionability**, not severity. A problem the user can fix on one row is a `BRIMFieldTodo`; a
    statement about the whole file is a `BRIMNotice`.

    A fixable problem in `warnings` sends the user to a modal that cannot fix it. The same finding in both channels
    teaches the user to skip both: Crédit Agricole has a test asserting a given finding appears in exactly one.

---

## 🔔 `BRIMNotice` — something about the file

```python
warnings.append(
    BRIMNotice(
        severity="info",                       # "info" (blue) | "warning" (amber)
        code="ca_unknown_causale",             # machine-readable, i18n-stable
        message="12 righe con 3 causali non previste …",   # report's language
        context={"causali": [...], "row_count": 12},
        evidence=[...],                        # see below
    )
)
```

| `severity` | Meaning | Examples |
|---|---|---|
| `info` (blue, still in the confirmation modal) | The plugin did something correct and non-obvious: explain it | An unknown transaction code booked by sign; a succession row turned into a cashless `ADJUSTMENT`; rows left for the next import because they have not settled yet |
| `warning` (amber) | The plugin had to fall back or guess: look at it | A row left out because the plugin does not know it, with `context.report_issue` ([Rows left out](#row-skips)) |

- The rules behind the examples are *The operation date, and only settled rows* and *Known rows quietly, unknown rows
  loudly*, in [Import philosophy](import_rules.md#import-philosophy-currency-rules).
- A row the plugin knows it may leave out gets no notice at all.
- A bare `str` is coerced to `severity="warning"`, `code="legacy"`. New code never uses it: the `code` is what lets the
  frontend and the tests address the notice.
- **A line of free text still gets a code**, but a row left out never goes through it: a row the plugin leaves out is
  reported with `RowSkips` ([below](#row-skips)), grouped by reason. `io.coded` is for the two lines that stay free text:
  `warnings.append(io.coded("row_discarded_quantity", f"Row {row_num}: discarded quantity for {type}", row=row_num,
  type=type))` (the row is imported) and the whole-file `no_valid_transactions`. The text stays the English fallback; the
  wizard looks up `importWizard.brimNotice.<code>` and fills it with the context. One code has one set of keys and one
  wording across plugins. Name them `row` (a line number), `value` (a cell as read), `type` (a row or transaction type);
  never the names the wizard formats as money (`amount`, `cash`, `charges`, `price`, `quantity`, `delta`, `delta_abs`) unless a
  `currency` goes with them. Values are `int`, `bool` or `str`; `report_issue` and `beta` are never passed by hand.

---

## 🔎 `BRIMEvidence` — show the row, do not just describe it {: #brim-evidence }

Every notice and every todo can carry evidence tables. They turn *"row 282 looks bundled"* into something the user
checks without opening the file:

```python
BRIMEvidence(
    title="Riga di acquisto",                 # short caption, in the language of the file
    title_code="buy_row",                     # stable code: the wizard translates it, the title is its fallback
    headers=["Data Op.", "Causale", "Descrizione", "Importo"],   # the file's own columns: never translated
    rows=[["28/07/2025", "COMPRAVENDITA …", "NOTA INF. ACQ. TIT:BTP …", "-46603.73"]],
    row_numbers=[282],                        # 1-based source line, per row
    comment="L'importo di questa riga è un totale: comprende …",
)
```

- **`row_numbers` is not decoration.** It renders a *"row N in the file"* button that opens the file preview at that
  line, neighbours included. Without it the evidence is an unverifiable claim.
- **Attach evidence when the plugin gives up**: the source row is in hand only then. Re-reading the preview later costs
  a fetch and misaligns indexes if the preview paginates.
- **`message` is the headline, `comment` the reasoning.** The collapsed row in the correction list is read while
  scrolling twenty others: one line. What the plugin looked at, found and concluded goes in `comment`.
- Several tables are allowed: Crédit Agricole shows the purchase row **and** the coupon row that supplied the nominal,
  each with its own comment.
- **`title` may be empty.** With `title=""` the wizard shows its own translated caption (*Source rows*) and folds the
  table behind it; the Scalable plugins, whose notices are translated, do so.
- **A table's title and the columns the plugin writes have codes.** Give every title a `title_code`, even on a table that
  copies the file's rows. A balance, a comparison or a count also gives `header_codes` (as many as `headers`, `""` for a
  column that comes from the file; a different length is refused). The codes are common to every plugin (`date`, `balance`, `source`, `securities`, `account`, `bank_balance`…);
  a comment that the note's code cannot pick (one note with several tables, or variants of one comment) has a `comment_code`.
  The wizard reads `importWizard.evidenceTitles.<title_code>` and `importWizard.evidenceColumns.<code>` and shows the raw
  text when a key does not exist. A column copied from the file keeps the file's name and has no code. The new keys go in
  the four languages in the same change.
- A notice table's `comment` can be translated by code too. Both are explained in the tip *Warning language follows
  the input format*, in [Import rules](import_rules.md#warning-language).

---

## 🚮 Rows left out: `RowSkips` {: #row-skips }

The helper of the rule *Known rows quietly, unknown rows loudly*, in the section *ROWS LEFT OUT* of
`backend/app/services/brim_providers/_brim_io.py` (plugins import that module as `io`). The plugin collects the rows it
cannot import as they come and returns the notices once at the end:

```python
from backend.app.services.brim_providers import _brim_io as io

skips = io.RowSkips(header_cells)          # or io.RowSkips() and skips.set_headers(reader.fieldnames) later

for line, row in enumerate(rows, start=2):
    if not row_date:
        skips.unreadable(line, row, "invalid date")                    # cannot read it
        continue
    if tx_type is None:
        skips.unknown(line, row, f"unknown type: '{raw_type}'")        # does not recognise it, or does not import it yet
        continue
    if raw_type in KNOWN_NO_EFFECT:                                     # known and safe: nothing is collected
        quiet += 1
        continue
    ...

return BRIMParseOutput(transactions=transactions, warnings=[*warnings, *skips.notices()], ...)
```

| Method | The row is | Notice `code` |
|---|---|---|
| `unknown(line, row, reason)` | a type, status or description the plugin does not recognise, or recognises but does not import yet (a split, a currency conversion, a fee column) | `rows_not_recognized` |
| `unreadable(line, row, reason)` | one whose date, amount, currency or required field cannot be read | `rows_unreadable` |

- `row` is a list of cells or a `csv.DictReader` row (read in header order); `line` is its **1-based line in the
  file**; `reason` is the short text of the last column.
- `notices()` returns at most two `warning` notices, `rows_not_recognized` first. Each has
  `context {"count": n, "report_issue": True}` and one `BRIMEvidence`: the file's header plus a last column *Reason*,
  the rows, their line numbers.
- A row shorter than the header is padded; a longer one gets numbered headers.
- **Beta plugins add `beta: true` to that context**, and nothing in the plugin: it overrides `is_beta`, and the parse
  (`services/brim/parsing.py`) sets the flag on every notice with `report_issue`. The wizard shows then the
  invitation to open the *🧪 Beta importer problem* issue form, with the plugin and the notice code in the link.
- **The wizard words them once for every plugin**: `importWizard.brimNotice.<code>` and
  `importWizard.brimEvidence.<code>` in the four catalogues (`frontend/src/lib/features/transactions/import/i18n/`), with
  `{count}` as an ICU variable. The message in `RowSkips` is the English fallback.
- A known row that is safe to drop is **not** collected: count it and log one line at the end
  (`logger.info(…, count=…)`). Revolut and Trading 212 do so for `Transfer`, Scalable for a cancelled order.
- A plugin with its own notice for a case keeps it, with `context.report_issue = True`: DEGIRO's six `degiro_*`
  notices; Crédit Agricole's `ca_securities_unknown_causale`, `ca_unknown_causale`, `ca_account_invalid_amount`;
  Scalable's `scalable_unreadable_rows` and `scalable_not_imported`.

Contract test: `./dev.py test external brim-row-skips` (`backend/test_scripts/test_external/test_brim_row_skips.py`).
Every registered plugin is in exactly one of two sets: those that follow the rule (and obey it), or the pending ones.
A new plugin lands in one of them, or the test fails.

---

## 🧩 `BRIMFieldTodo` — one field, one question, one screen

```python
BRIMFieldTodo(
    tx_index=len(transactions) - 1,     # index into transactions[]
    field="asset_id",                   # TXCreateItem field that needs input
    severity="blocker",                 # "blocker" | "warning"
    reason_code="ca_account_trade_unresolved",
    message="Riga 282: acquisto di BTP … — l'importo potrebbe raggruppare più voci.",
    context={...},                      # see the contract below
    evidence=[source_row_evidence(row, offset, comment="…")],
)
```

(`source_row_evidence` is Crédit Agricole's own helper, in `broker_credit_agricole/_booking.py`.)

**`field` and `severity` together decide where the row lands**, so they are not free-form:

| `severity` | `field` | Wizard behaviour |
|-----------|---------|------------------|
| `blocker` | one of `type`, `date`, `quantity`, `asset_id`, `cash`, `cash.amount`, `cash.code` | Correction step, **"trades" panel**. The step cannot be passed until every such row is settled. |
| `blocker` | anything else (e.g. `cost_basis_override`) | Carried on the transaction, **not** shown in the correction step: that screen cannot fix it. |
| `warning` | `asset_id` | Correction step, **"charges" panel**: a fee or an income with no instrument. |
| `warning` | any, with `context.split_hint` | Correction step, **"split" panel** ([The split zone](#split-zone)). |
| `warning` | `asset_event_id`, `reason_code="possible_split"` | Not in the correction step: carried to the Bulk editor, which marks the row «may be a split» ([Possible split](#possible-split)). |

A row is filed by its **worst** todo. A `blocker` that also carries `split_hint` lands in the trades panel, and its
split zone appears there once the user types the row into a `BUY`/`SELL`: an unresolved trade is a trade too, and its
total is bundled for the same reason.

!!! info "Why blockers must be *duplicate-relevant* fields"

    The correction step runs **before** the duplicate comparison, and only for fields the comparison reads
    (`DUP_RELEVANT_FIELDS` in `frontend/src/lib/features/transactions/import/fixRowLifecycle.ts`). A purchase the
    plugin could only record as a cash withdrawal is compared against cash withdrawals: a real duplicate is missed, an
    imaginary one invented. Correcting before the comparison repairs that; correcting after it cannot.

---

## ✂️ A broker's split row: the possible split {: #possible-split }

A broker that reports a **multiplicative** split as a row (Revolut `STOCK SPLIT`, Trading 212 `Stock split close` +
`open`) does not say how the position is meant to be read. The plugin:

1. imports the **shares added** as an incoming `ADJUSTMENT` with `cost_basis_override` of `0` (new split shares cost
   nothing; a positive adjustment requires a cost);
2. sends `_brim_io.possible_split_todo(...)`: a `BRIMFieldTodo` on `asset_event_id`, `severity="warning"`,
   `reason_code="possible_split"`, `context` `{ticker, added_quantity, isin?}` (with the shares held before the row, also `held_before`, `ratio` and `suggested_ratio`: the ratio the file implies, exact to 15 significant digits, the two the same), the source row as evidence.

The user answers the todo with a SPLIT event in the Bulk editor; **a plugin never creates the event**. Linked to it,
`financial_math/splits.py` makes the cost follow the old shares; without it, the added shares dilute the average cost
like a gift.

- A split with no readable positive quantity (a reverse split), equal shares or no partner row is **not imported**:
  `skips.unknown(...)`, the notice with the link to open an issue.
- Pair rows by a key the file gives (the ISIN) and the time, never by position.

---

## 🗝️ `context` keys the frontend understands {: #context-keys-the-frontend-understands }

`context` is a free `Dict[str, Any]`, but a few keys are a **contract** with the wizard. Everything else is passed
through untouched, useful for tests and i18n interpolation.

The keys of a `BRIMFieldTodo` drive the correction step. The reference producer is Crédit Agricole
(`backend/app/services/brim_providers/broker_credit_agricole/_booking.py`):

| Key | Type | Effect in the wizard |
|-----|------|----------------------|
| `split_hint` | `str` (e.g. `"trade_charges"`) | **Presence alone** makes the row a split candidate. The split zone appears only if the row's type is `BUY` or `SELL`, the plugin's own or the one the user just picked. |
| `split_suggestions` | `List[str]` | Bullet list of what the plugin found *elsewhere in the file* about this row. |
| `split_suggestion_codes` | `List[str]` | One code per suggestion, in the same order, so that a suggestion can be translated (Danske Bank). |
| `compare_nominal` | `bool` | Shows the "row amount vs face value" comparison. `False` on sales: proceeds need not resemble the face value, and a side-by-side gap would mean nothing. |
| `nominale` | `str`/`Decimal` | The face value shown in that comparison. Requires `compare_nominal: True`. |
| `nominale_row` | `int` | Source line the nominal was read from; a link into the file preview. |
| `cash`, `currency` | `str` | The row total, when the transaction cannot supply it (unresolved rows). |
| `row` | `int` | Source line number: always include it. |

A `BRIMNotice` has one key of its own, read by `BrimNoticeList.svelte`:

| Key | Type | Effect in the wizard |
|-----|------|----------------------|
| `report_issue` | `bool` | Only the boolean `True` counts. Under the notice's message the wizard shows *open an issue on GitHub* (`importWizard.fixStep.reportIssueLink`, the correction step's words), linking `https://github.com/Librefolio/LibreFolio/issues/new` in a new tab (`data-testid="brim-notice-report-issue"`), on every instance. |

`report_issue` has two uses:

- **A row the plugin does not know, left out** (a `warning`): the two shared notices of `RowSkips` always carry it, and
  so do Danske Bank's `excluded_status` (open an issue if the rows are real movements) and the notices of DEGIRO,
  Crédit Agricole and Scalable listed in
  [BRIM Architecture](../../../backend/brim/architecture/parse_contract.md#brim-row-skips).
- **A beta plugin that suspects its own reading of rows it imported** (an `info`): Fineco's `fineco_incomplete_rows`
  asks the user to check the rows and, if the file is right, to open an issue.

!!! tip "Fire the todo on the *shape* of the row, not on a contradiction you happened to spot"

    A split todo raised only when the cash disagrees with a face value recovered from a coupon **in the same file**
    never reaches a user who imports period by period: the purchase this month, the coupons next year. Crédit Agricole
    fires it on **every** resolved `BUY`/`SELL`, because *this layout never separates price from charges*.

    That is acceptable only because the noise was **measured first**: on real files it adds one warning over 507
    transactions, since account trades are rare in this layout. Measure yours the same way; a flag on every row is a
    flag on no row.

---

## ✂️ The split zone (`split_hint`) {: #split-zone }

When one source row bundles several economic facts (a bond bought on the secondary market pays price, accrued interest
and commissions in a single debit), the plugin does **not** invent the breakdown. It flags the row; the user, who has
the contract note, types the charges. The wizard writes N extra `FEE`/`TAX` legs and leaves the rest on the trade, so
the legs always re-sum to the source row.

The plugin's only job is the flag plus honest suggestions. The most valuable suggestion **prevents a mistake**: if the
file already books a commission row within a few days, splitting it out of the trade total again counts it twice.

```python
BRIMFieldTodo(
    ...,
    field="cash",
    severity="warning",
    context={
        "row": offset,
        "split_hint": "trade_charges",
        "compare_nominal": is_buy,
        "nominale": str(nominal), "nominale_row": nominal_row,
        "split_suggestions": [
            "Il file registra già una riga di spese il 30/07/2025 (−40,00 €): se la scorpori "
            "di nuovo da questo totale la conti due volte.",
            "È un'obbligazione: se non l'hai comprata all'emissione, parte dell'importo è "
            "rateo cedolare.",
        ],
    },
)
```

!!! example "A bundled bond purchase"

    A row debits 10,050.00 EUR for a bond. The user's contract note says 9,900.00 price, 120.00 accrued interest and
    30.00 commission. In the split zone they type the two charges: the wizard writes a 120.00 `FEE` and a 30.00 `FEE`,
    and the `BUY` keeps 9,900.00. The three legs re-sum to 10,050.00.

!!! warning "Accrued interest is a `FEE`, never an `INTEREST`"

    Rule 11 of `backend/app/schemas/transactions/transactions.py` requires `cash > 0` for `INTEREST`, and accrued
    interest paid on a purchase is money **leaving**. `FEE` is also the right meaning: accrued interest is not part of
    the security's cost (it comes back with the first gross coupon), and `FEE` is the type the FIFO engine keeps out
    of the cost basis (`_LOT_AFFECTING_TYPES` in `backend/app/services/portfolio/engine_facts.py`).

---

## ⚠️ Per-asset import notices

A `BRIMAssetNotice` is about the **instrument**, not a transaction: something the user needs to know when they create
it. Attach it to the `BRIMExtractedAssetInfo`:

```python
extracted_assets[asset_id].notices.append(
    BRIMAssetNotice(
        kind=io.MATURITY_NOTICE_KIND,          # "maturity_suspected"
        reason="Rilevata almeno una transazione di scadenza/rimborso.",
        reason_code=io.MATURITY_REASON_CODE,   # "maturity_detected"
        transaction_indexes=[tx_index],
    )
)
```

- `BRIMAssetMapping.notices` carries them to the frontend. The asset-create modal groups them by `kind` into amber
  banners and de-duplicates identical `reason` texts: the same notice from three files is one bullet.
- Informational only: they never change import behaviour.
- `reason_code` is the stable code of the motivation: the wizard shows its own translation of the code and falls back to
  `reason`, in the file's language (rule [Warning language](import_rules.md#warning-language)), when it has none. A notice
  without a code (`None`) shows `reason`. `attach_maturity_notices` sets it.
- The `kind` needs an i18n label under `assets.modal.importNotices.kind.*`. An unknown `kind` falls back to the generic
  label, so a new category degrades instead of breaking.

### 🪦 The maturity advisory (shared helper)

The one category shipped. It is the **only warning** that a security is delisted and no price provider will ever quote
it; without it, the asset is created silently and then fails to price with no explanation.

| Module | Role |
|---|---|
| `_brim_io.py` | Schema-neutral detection: `detect_maturity_hits` finds the affected asset IDs and their transaction indexes, without importing BRIM schema types |
| `_brim_output.py` | Schema-aware output: owns `attach_maturity_notices` |

A plugin calls the output helper rather than building the notice:

```python
from backend.app.services.brim_providers._brim_output import attach_maturity_notices

attach_maturity_notices(transactions, extracted_assets, reason="provider-specific reason")
```

- `detect_maturity_hits` scans `description` with `looks_like_maturity` (substrings `scadut`, `scaden`, `rimbors`,
  `estinzion`, `redemption`, `matured`, `maturity`).
- It **skips rows with no asset**: a cash refund (`SCT:RIMBORSO` on a bank transfer, a tax rebate) never labels an
  instrument as expired.
- The `reason` stays provider-local: each export needs wording grounded in its own terminology.

!!! danger "Call it from **every** layout your plugin parses"

    A layout branch without the call books the redemption's `SELL` with no notice. In Crédit Agricole the account
    statement, which spans years, is where redemptions normally appear, not the securities export. Call
    `attach_maturity_notices` from every `_parse_*` layout branch, and from each new layout you add.

References: `broker_credit_agricole/plugin.py` and `broker_intesa/plugin.py`. Add or generalise a shared output helper
only when a real second consumer needs the same semantics; otherwise keep the logic provider-local.

---

## 🚪 Opening-date gate

Do not filter by the broker's opening date in the plugin. The gate lives in the Svelte import wizard, with the local
status key `before_opening` (not a backend enum), and the comparison is strict:

```ts
return info !== null && txDate !== '' && txDate < info.openedAt;
```

- Rows before the opening date are deselected and non-importable; rows on the opening day stay importable.
- The wizard offers **Edit broker date** and re-checks after the broker data refresh.

Do not re-check the batch's date range either. The import confirms through the transaction batch, whose `check_dates()`
refuses a date after tomorrow by the server's calendar (`latest_range_end()`) with `dateOutOfRange` on `date`, and the
batch is not saved ([Transaction dates](../../../backend/transactions/service/input_limits.md#transaction-dates)). There is no
earliest date: the import review flags a date earlier than 1900, and the bulk editor asks for the confirmation at
**Save All**.

For the rows it keeps, a plugin emits the operation date the report states. A row whose value or settlement date is
after the server's today (`server_today()`), or whose operation date is when the report has no other date, is
provisional: leave it out with an info notice, under the rule *The operation date, and only settled rows*
([Import philosophy](import_rules.md#import-philosophy-currency-rules)).
