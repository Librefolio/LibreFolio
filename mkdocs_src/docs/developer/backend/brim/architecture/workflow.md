# 🪜 BRIM Workflow

The import wizard runs nine steps, from the upload to the bulk editor's save. Four of them open only when they have
something to ask. The diagram is on the [BRIM Architecture](index.md) page.

## 📤 1. Upload

The user uploads one or more broker exports, dragged into the broker page or picked from the Files tab. The wizard
sends every file of one session with the same `batch_id`: the files uploaded together for one broker form a
[report set](#report-sets) when a report-set plugin reads them.

## 🔎 2. Plugin detection

1. BRIM discovers the `BRIMProvider` classes in the plugin folders of `backend/app/services/brim_providers/`
   (`<code>/plugin.py`, see [Plugin layout](parse_contract.md#plugin-layout)).
2. It asks every plugin's `can_parse(file_path)`. The plugins that accept the file are stored in its sidecar as
   `compatible_plugins`, highest `detection_priority` first.
3. The wizard pre-selects one plugin per file: the report-set plugin that recognises it, else the broker's
   `default_import_plugin` when compatible, else the first compatible plugin.

The Generic CSV provider (`broker_generic_csv`, `detection_priority` 0) is no catch-all. It recognises columns by
header names and aliases (`HEADER_MAPPINGS`, no manual mapping), and its `can_parse` accepts only a `.csv` whose header
names both a date and a type column.

A file that no plugin recognises is offered every plugin. Parsing it with a single-file plugin re-runs that plugin's
`can_parse`: a refusal answers HTTP 400 with the plugin's reason
([`cannot_parse_reason`](../../../architecture/patterns/brim_plugin_guide/refusals.md#cannot-parse-reason)) and moves the file
to `failed/`.

The list of compatible plugins is stored with the app version that detected it (`plugins_signature`). The first read
of an original detected by another version detects it again and saves the new list, so a plugin added or changed after
the upload is offered for older files. Combined files are never detected again. See
[The lifecycle of `compatible_plugins`](../../../architecture/patterns/brim_plugin_guide/index.md#compatible-plugins-lifecycle).

## 📋 3. Parse and preview

The selected plugin's `parse()` returns a `BRIMParseOutput`: standardised `TXCreateItem` objects, warnings, extracted
assets, optional field todos and optional per-asset notices ([Parse contract](parse_contract.md)). **Nothing is saved
yet**: the user sees a table of the parsed transactions.

A report set is first combined into one file (step 3a, [Report sets](#report-sets)), and that file is what gets
parsed. Its parse also returns the bank's truth points (`checkpoints`, `verifications`) and the broker's
`history_start`.

## 🧩 4. Unify assets

When several files or rows describe one security under different spellings, the extractions are merged into one group
with one elected primary identifier. The step opens only when there is something to merge.

## 🛠️ 5. Fix flagged rows

The rows the plugin booked but could not fully understand, its `field_todos`. The user settles each one (correct it,
split it, or keep it as read), in three foldable panels by the nature of the question: misread trade, bundled amount,
charge with no instrument.

!!! warning "This step runs before the duplicate check"

    A purchase the plugin could only record as a cash withdrawal would be compared with cash withdrawals: a real
    duplicate is missed, an imaginary one invented. Correcting it afterwards cannot repair that.

## 👯 6. Duplicate check

Each parsed transaction is compared with the saved rows ([Deduplication](#deduplication-logic)). Matches carry a
confidence level, so the user can skip or force-import them. Cross-file collisions (one movement in two files imported
together) get their own arbitration step; database collisions arrive deselected at the review.

## 📅 7. Opening-date gate {: #opening-date-gate }

In the frontend wizard only, a row dated strictly before the broker's `opened_at` gets the status key
`before_opening`: deselected and not importable. The comparison is `txDate < info.openedAt`, so the opening day itself
is valid. There is no backend enum for this status.

## ✅ 8. Review and confirm

The user reviews the final list. Import is blocked while a selected row still points at an unresolved asset. On
**Import**, the wizard hands the selected rows to the bulk transaction editor (`TransactionBulkModal`), whose save
(`POST /api/v1/transactions/commit`) goes through the standard `TransactionService`.

## 🏦 9. Align with the bank (`gapFix`) {: #gapfix-step }

Report sets only, reached from the review's **Import**. Before the hand-off, the wizard sends the truth points to
`POST /api/v1/brokers/import/gap-fix` (`backend/app/services/brim/brim_gap_fix.py`).

- **Checkpoints**, in date order: the backend compares the cash and positions the bank states with what LibreFolio
  will know at that date. That is the saved transactions, minus the ones the bulk editor deletes, plus its unsaved
  rows, the wizard's selection and the corrections of earlier checkpoints.
- **Only the difference** is proposed, as ordinary transactions tagged `gap_fix`. Verifications are compared, never
  corrected, and the endpoint writes nothing.
- **The step opens** only when there is something to show: a correction, a failed verification, an error. Every
  correction starts selected; the ones kept join the review's rows in the editor.

---

## 🧺 Report sets {: #report-sets }

Some banks split one account across several exports. Danske Bank (`broker_danske_bank/plugin.py`) is read from a
custody export and a cash export; Crédit Agricole (`broker_credit_agricole/plugin.py`) from a securities export and an
account export. Both build on `brim_report_set_core.py`
([BRIM Plugin Guide → The shared core](../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-set-core)).

A **report-set plugin** declares the export roles it combines (`report_roles`; `is_report_set_plugin` is true when the
list is not empty). Its exports are imported as one set:

- **Membership** — the original files of one upload batch (`batch_id`) for one broker that the plugin can read
  (`collect_members` in `backend/app/services/brim/brim_report_sets.py`). Parsing an original on its own answers 422
  `set_required`, and the file is **not** moved to `failed/`.
- **Preview** — `POST /api/v1/brokers/import/sets/preview` reads the members through the plugin (`detect_role`,
  `describe_member`, `describe_set`). It reports roles, missing roles, coverage, segments, gaps and the broker history
  already in LibreFolio, and writes nothing.
- **Combine** — `POST /api/v1/brokers/import/sets/combine` refuses an incomplete set (422 with the missing roles). It
  reuses the combined file already built from exactly these members by this plugin version, or calls the plugin's
  pure `combine()` and saves the result beside the originals, with `kind = "combined"`.
- **History** — the parse of a combined file applies the broker history already saved (`apply_history`). Checkpoints
  older than the eve of the history start are dropped, since what precedes it is already represented
  ([The history start (H0)](../../../architecture/patterns/brim_plugin_guide/report_set_zones.md#report-set-history)). On a later import,
  a checkpoint from the history start on closes a gap.

The analysis step then parses the combined file, and the review continues to [`gapFix`](#gapfix-step).
The plugin contract and the API payloads:
[Multi-report plugins (report sets)](../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-sets).

---

## 🔍 Deduplication {: #deduplication-logic }

Before the import, BRIM compares each parsed transaction with the database:

| Field | Used in the match |
|-------|-------------------|
| `broker_id` | ✅ |
| `date` | ✅ |
| `type` | ✅ — a `DEPOSIT` or `WITHDRAWAL` also meets saved transfer and exchange legs ([below](#dedup-merged-legs)) |
| `quantity` | ✅ — equal once both are rounded half-up to the decimals of the less precise one, and never more than 0.0001 apart (`_same_quantity`); a stored quantity that reads back unreadable matches nothing |
| `amount` | ✅ — within 0.01, same currency |
| `description` | Raises the confidence |
| `asset_id` | Raises the confidence |

!!! example "Rounded quantities"

    A report that rounds states 0.00015; the saved row holds 0.000153. Rounded to five decimals both read 0.00015, and
    they differ by less than 0.0001: one duplicate. Two crypto buys of one day, 0.00015123 and 0.00015098, stay two rows.

| Level | Meaning |
|-------|---------|
| `POSSIBLE` | Key fields match |
| `LIKELY` | Key fields + description match |
| `POSSIBLE_WITH_ASSET` | Key fields + asset resolved |
| `LIKELY_WITH_ASSET` | Key fields + description + asset all match |

### 🔗 Merged transfers and exchanges {: #dedup-merged-legs }

An incoming `DEPOSIT` or `WITHDRAWAL` is also compared with the saved legs of `CASH_TRANSFER` and `FX_CONVERSION` pairs
(`_MERGED_LEG_TYPES`, read by `detect_tx_duplicates` in `backend/app/services/brim/duplicates.py`). Broker, date,
quantity, amount (sign included) and currency must match: a deposit meets the leg that received the money, a withdrawal
the leg that sent it.

On a merged leg the description matches when it **contains** the incoming one, both normalised by `_description_key`
(whitespace removed, upper case): merging a pair joins the descriptions of its two sides with a newline. The row is
then a `LIKELY` duplicate and arrives unticked.

!!! example "An export «since the last one»"

    The Scalable exporter starts on the last day it covered, so it delivers that day again, with a 100.00 EUR deposit
    already merged into a transfer. Matched on its own type only, the deposit would come back as new; matched without
    the containment, as a `POSSIBLE` duplicate, ticked by default. Either way its cash would count twice.
