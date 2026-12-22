# 🧺 Multi-report plugins (report sets) {: #report-sets }

How a BRIM plugin reads one account that the bank splits across several exports: roles, the set, the combined file
and its API. Part of the [BRIM Plugin Guide](index.md); zones, truth points and the gap-fix are in
[Report sets: zones and truth points](report_set_zones.md).

---

## 🧩 What a report set is

Some banks split one account across exports that only make sense together. Danske Bank Finland exports its equity
savings account as a **custody** XLSX (trades with quantity and price, no deposits, no balance) and a **cash** CSV
(every cash movement with the running balance, no quantities).

| Term | Meaning |
|---|---|
| **Role** | One kind of export the plugin declares (`custody`, `cash`) |
| **Set** | The files uploaded together for one broker and recognised by the plugin |
| **Combined file** | The one file the plugin builds from the set; the wizard parses it like any other |

Every default of the contract keeps a plugin single-file, so single-file plugins change nothing. There are two
report-set plugins, sharing a core ([below](#report-set-core)) and differing in how they place rows and truth points
([Where Crédit Agricole differs](report_set_zones.md#report-set-ca)):

- Danske Bank, `backend/app/services/brim_providers/broker_danske_bank/plugin.py`, the first;
- Crédit Agricole, `backend/app/services/brim_providers/broker_credit_agricole/plugin.py`: a securities export and an
  account export.

| Where | What |
|---|---|
| `backend/app/services/brim/brim_report_sets.py` | Members, preview, combine, history start |
| `backend/app/services/brim/brim_gap_fix.py` | The corrections |
| `backend/app/services/brim/combined_files.py` | Writing, saving and reusing the combined file |
| `backend/app/schemas/brim.py` | The schemas |
| [Import Wizard → Report sets](../../../frontend/components/features/import-wizard/report-sets.md#report-sets) | The wizard side |

```mermaid
sequenceDiagram
    participant W as Import wizard
    participant A as API brokers/import
    participant P as Plugin
    participant C as Core and database
    W->>A: POST upload with batch_id, one file per call
    A->>P: can_parse
    W->>A: POST sets/preview
    A->>P: detect_role, describe_member, describe_set
    A->>C: history start of the broker
    A-->>W: roles, missing exports, segments, gaps, warnings
    W->>A: POST sets/combine
    A->>P: combine, a pure function
    A->>C: write the combined file, or reuse it
    A-->>W: the combined file and its summary
    W->>A: POST files/ID/parse on the combined file
    A->>P: parse
    A->>C: history start, asset candidates, duplicates
    A-->>W: transactions, checkpoints, verifications, history_start
    Note over W: unify assets, corrections, duplicates and review as usual
    W->>A: POST gap-fix, one per broker and plugin
    A->>C: LibreFolio state at each truth point
    A-->>W: comparisons and gap_fix proposals
    Note over W: the bulk editor saves, as usual
```

---

## 🧱 The shared core: `brim_report_set_core.py` {: #report-set-core }

`backend/app/services/brim/brim_report_set_core.py` holds what every report-set plugin needs whatever the bank. All of
it is pure and parameterised by what the bank changes (a delimiter, a day accessor, a candidate cap). The plugin passes
its own constants and keeps what is bank-specific: the columns, the classification of the rows, the pairing key, the
truth points.

| Area | Functions | Note |
|---|---|---|
| Text, numbers, dates | `norm`, `plain`, `money`, `source`, `compatible`, `match_key_text`, `add_business_days`, `CENT` | `source` builds the `lf_source` text; `compatible` is the prefix test for a truncated name |
| Reading | `xlsx_rows`, `sheet_rows`, `csv_rows`, `layout`, `find_layout` | first worksheet with data, whatever size it declares; header scan by normalised label |
| Rule M | `RoleMerge`, `coverage`, `by_day`, `same_rows`, `contained_rows` | several files of one role, day by day (below) |
| Pairing | `assign`, `best_assignment`, `pair_by_key`, `assignments` | one to one, never a guess |
| Timeline | `Segment`, `build_timeline`, `zone` | segments, checkpoint on the eve, windows; used by Danske |
| Combined table | `LF_COLUMNS`, `lf_cells`, `SourcedRow`, `CombinedTableBuilder`, `paired_ids`, `outcome_counts`, `empty_member_notices`, `overlap_mismatch_notices` | the mechanical half every set writes the same way: the `lf_*` cells, a row's `lf_source` from its class's `ROLE`, the lines sorted by key, the summary's counts, two notices of the set's shape. How a bank finds its truth points stays in the plugin |

**Rule M: `RoleMerge(files, day_of, owner=…, contradiction=…)`.** Two policies, both defaulting to Danske's:

| Parameter | `"latest"` / `"differs"` (default, Danske) | `"most_rows"` / `"not_contained"` (Crédit Agricole) |
|---|---|---|
| `owner` — who owns a day covered by several files | the file that **ends last** | the file with the **most rows that day** (ties: the file that ends last) |
| `contradiction` — when a day is a mismatch | two files do not hold the same rows | a file holds a row the owner **lacks**; a file cut mid-day whose rows are all in the owner is no contradiction |

Rows must expose `signature`. `kept` holds the owners' rows; `superseded` the rows of a losing file that is not
identical to the owner; `mismatch_days` feeds the `overlap_mismatch` notice.

**Pairing.**

- `pair_by_key(left, right, left_key, right_key, assign_group)` groups both sides by key and hands each group to
  `assign`, which answers a list of pairs or `None` (ambiguous).
- `assign` pairs one against one. With more rows it pairs identical twins, or lets `best_assignment` choose the
  assignment with the most compatible names.
- It gives up when more than `max_candidates` rows are on a side, or when two assignments would **import different
  things**. `outcome_of(left)` says what a left row imports.
- **`pair_outcome_of(left, right)`** says it for a *pair*, when the right-hand row also decides what is imported
  (Crédit Agricole: the ISIN, the withholding, the account-side name). With it, the twin shortcut is skipped, and two
  assignments giving the left rows different partners are ambiguous unless the partners are interchangeable.

### 🆕 What a new report-set plugin provides {: #report-set-checklist }

1. **Roles** (`report_roles`) with `required`, `multiple`, `extensions`, and `max_history` / `must_cover` when the bank
   limits how far back an export goes.
2. **`detect_role`**, **`describe_member`**, **`describe_set`**: pure and cheap, no combining.
3. **A reader** that keeps every figure as the file wrote it (`cells`) next to the parsed value, so the combined file
   carries the verbatim values. A numeric or date XLSX cell is written back in a form the parse reads (`dd/mm/yyyy`,
   the bank's decimal convention).
4. **An analysis** (a class that reads the members once): rule M through `RoleMerge`, the classes, the pairing key and
   `assign`, the outcome of **every** row, the truth points.
5. **`combine`**: the analysis written as a `BRIMCombinedTable`: columns `lf_*`, then the verbatim `<role>:<column>`,
   with `COMBINED_REQUIRED_HEADERS` (`lf_row_kind`, `lf_source`); a `summary`.
6. **`parse` of the combined file only**, plus `BRIMSetRequiredError` naming `missing_roles` for a member read alone,
   and `BRIMParseError` with a code for anything else.
7. **`pre_checkpoint_policy`**, **`history_tag`**, `test_sample_sets` and the synthetic samples.

!!! warning "Where not to copy Danske"

    Danske's choices follow from its data, not from the pattern. Check each against your bank's
    ([zones and truth points](report_set_zones.md)):

    - **the axis**: Danske pairs rows and places them in zones on the **value date**, yet records each transaction on
      its trade date (`Kauppapäivä`). Crédit Agricole's zones, intervals and balances are on the **operation date**;
      the value date only pairs rows;
    - **the zones** tied to *segments* of the custody history, the settlement lag of 5 business days and the
      `deferred` outcome: Crédit Agricole has none (its zones come from the account's balances);
    - **`summarize`**: rows before the first checkpoint are summarised there. Crédit Agricole uses `import`, and a
      checkpoint absorbs nothing;
    - **proofs of positions** (E1–E4): Danske proves positions from its own rows; Crédit Agricole proves only the
      opening, from the transfers;
    - **account numbers**: whatever the original carries (Danske's cash statement; Crédit Agricole's securities
      header, dossier and supporting account) is never copied into the combined file.

    The core above and the contract below are common; what is bank-specific stays in the plugin.

---

## 🎭 Roles and the contract

A report-set plugin overrides `report_roles` with one `BRIMReportRole` per export. The examples are Danske's;
Crédit Agricole declares `securities` (required) and `account` (optional: a securities export alone is a complete set), both
multiple, `.csv` and `.xlsx`, with `account` at `max_history` `P2Y` and `must_cover` `securities`.

| Field | Meaning | Danske `custody` | Danske `cash` |
|---|---|---|---|
| `code` | Role id, unique within the plugin | `custody` | `cash` |
| `required` | The set cannot be combined without at least one file of this role (default `True`) | `True` | `True` |
| `multiple` | Several files of this role are allowed in one set (default `False`) | `True` | `True` |
| `extensions` | Accepted file extensions | `[".xlsx"]` | `[".csv"]` |
| `description` | English description of the export; the UI falls back to it when `importWizard.reportSet.roleName.<code>` has no translation | `"Custody transactions (Sijoitukset → Tapahtumat), …"` | `"Cash account statement of the equity savings account, …"` |
| `max_history` | How far back the bank exports this role, as an ISO 8601 duration | `P1Y` | `P5Y` |
| `must_cover` | The role whose period this role must cover: it gives the period of a missing export and drives the `coverage_starts_late` / `coverage_ends_early` warnings | — | `custody` |
| `may_start_late` | The role may start after the period it must cover without a warning: `coverage_starts_late` is not raised, `coverage_ends_early` still is (default `False`) | `False` | `False` |

The rest of the contract lives on `BRIMProvider`. `members` is always `Dict[str, List[Path]]`, role code → the files of
that role:

| Member | Default | In a report-set plugin |
|---|---|---|
| `report_roles` | `[]` | Non-empty: `is_report_set_plugin` becomes `True` |
| `can_parse(path)` | — | `True` for every member **and** for the plugin's own combined files |
| `detect_role(path)` | `None` | The role of a member; `None` for a combined or a foreign file |
| `describe_member(path)` | raises `NotImplementedError` | `BRIMMemberSummary`: role, data rows, coverage per date axis (`trade` or `value`), and an `account_fingerprint` compared in memory only (never serialised) |
| `describe_set(members)` | raises `NotImplementedError` | `BRIMSetShape`: segments, proven gaps and notices, **without** combining |
| `combine(members)` | raises `NotImplementedError` | The combined table, from a **pure** function ([below](#combine-is-pure)) |
| `parse(path, broker_id)` | — | Parses the **combined** file; a member alone raises `BRIMSetRequiredError` |
| `pre_checkpoint_policy` | `"summarize"` | What happens to the rows before the first checkpoint: `summarize` (Danske) or `import` (Crédit Agricole) |
| `history_tag` | `provider_code` without `broker_` | The tag that marks the plugin's transactions (`danske_bank`, `credit_agricole`) |
| `settlement_lag_business_days` | `0` | The longest settlement delay (Danske: `5`). Informational: the framework does not read it; Danske's zone rules use the same constant |
| `test_sample_sets` | `[]` | The sample sets of the generic test suite ([Testing](#report-set-tests)) |

---

## 📦 The set and its API {: #the-set-and-its-api }

A set is the files **uploaded together** (same `batch_id`) for **one broker** and recognised by **one** report-set
plugin. Nobody declares which files go together, and the server never looks for members among the broker's other
files.

The user can only leave originals of the upload out: read alone with another plugin, or removed from the set. Every
set request then names them in `exclude_file_ids`. The server stores no such choice:

- the wizard derives the list from the user's choices and the memory of the last analysis;
- `FilesTable` (the Files page, a broker's *Uploaded Reports*) derives it from the memory alone;
- the memory is read back from `GET /files` (notably `derived_from`, `status`, `processed_at`, `parsed_plugin_code`):
  [Import Wizard → The memory of the last analysis](../../../frontend/components/features/import-wizard/set-reading.md#set-memory).

### 🖱️ How the user changes a set

One rule for every report-set plugin. The wizard applies it, so a plugin implements nothing, but every set lives in it:

- choosing a report-set plugin for a file puts the file in that plugin's set, the one of its broker and upload batch;
- taking a file out of its set never changes its tick: the file keeps its tick and loses its plugin, waiting for a new
  choice («not with this plugin» is not «not at all»);
- *Read as* (another report-set plugin, or the files one by one) and *Read alone with ‹plugin›* change only how the
  files are read, never which are ticked;
- a set ticked only in part is not analysed: the analysis waits until the user ticks or unticks the whole set, and
  nothing ticks it for them. `exclude_file_ids` names only files taken out of the set, so `/sets/preview` and
  `/sets/combine` would read its unticked members too.

A file taken out by mistake goes back when the set's plugin is chosen for it again
([Import Wizard → How a set is read](../../../frontend/components/features/import-wizard/set-reading.md#set-read-as)).

### 🔌 The routes

All routes live under `/api/v1/brokers/import`. The upload, `/sets/preview`, `/sets/combine` and the parse require
EDITOR or OWNER access on their broker (the parse on the file's broker and on the `broker_id` it imports into); the
administrator passes. `GET /files` lists only the files the caller may see
([Who reaches a report file](../../../backend/brim/architecture/files.md#file-access)).

**`POST /upload`** takes an optional form field `batch_id`, a UUID (anything else is a 422), stored in the file's
sidecar.

- The wizard sends one per session; the Files page and a broker's *Uploaded Reports* one per upload action;
  *Upload the missing file* reuses the set's own.
- A file uploaded without one belongs to no set: the wizard lists it as a single file, and its parse answers that the
  exports must be uploaded together.

**`GET /files`** returns `BRIMFileListItem` (`BRIMFileInfo` plus `can_delete`) with `batch_id`, `kind` (`original` or
`combined`), `derived_from` (`file_id`, `role`, `filename` and `deleted` of each original), `combined_into` and
`combine_is_stale`. **`GET /plugins`** returns each plugin's `report_roles`.

**`POST /sets/preview`**, body `BRIMSetRequest` `{broker_id, plugin_code, batch_id, exclude_file_ids}`
(`exclude_file_ids` defaults to `[]`). It writes nothing.

1. `collect_members` gathers the original, non-failed files of that batch and broker whose
   [`compatible_plugins`](index.md#compatible-plugins-lifecycle) name the plugin, minus `exclude_file_ids`.
2. The plugin answers `detect_role`, `describe_member` and `describe_set`.
3. The broker history is read from the database.
4. The answer is `BRIMSetPreview` (table below).

| `BRIMSetPreview` part | Content |
|---|---|
| members | role, rows and coverage of each |
| role status | one per role: `present`, `missing` or `excess` |
| `missing` | with the period the missing export must cover when `must_cover` gives one: from the day before the covered role starts to its last day |
| segments, gaps | from `describe_set` |
| `history_start` | [H0](report_set_zones.md#report-set-history) |
| `history_end` | date of the broker's most recent transaction carrying the plugin's `history_tag` as an exact tag |
| `history_count` | how many of the broker's transactions carry that tag, gap-fix corrections included (default 0) |
| warnings, `complete` | stable codes ([below](#complete-and-the-warning-codes)) |

The three history fields come from one read of the tagged transactions (`_tagged_dates`), which also gives the dates
of earlier gap-fix corrections. The wizard's set card draws that history from H0 to `history_end`, with its count
([Import Wizard → Report sets](../../../frontend/components/features/import-wizard/report-sets.md#report-sets)).

| Preview error | Answer |
|---|---|
| Unknown plugin, or a batch without members | 404 |
| `exclude_file_ids` leaves no member | 404 `members_not_found` |
| A single-file plugin | 400 |
| An id in `exclude_file_ids` that is not an original of that broker and batch (refused, not ignored, so a stale request never passes silently) | 422 `exclude_unknown` (`BRIMSetExcludeUnknown`) |

**`POST /sets/combine`**, same body, repeats the preview with the same exclusions. Unless the set is complete it
answers 422 `set_incomplete`, with `missing_roles`.

- **Reuse.** A combined file of exactly these members, built by the same plugin version, is returned as is
  (`reused: true`). Reuse keys on the exact members (`members_key`): a set with a file left out gets its own combined
  file, and putting the file back reuses the one built with it.
- **Build.** Otherwise the core runs `plugin.combine` off the event loop, writes the table with `write_combined_csv`
  (UTF-8 with BOM, `;`-separated) and its sidecar with `save_combined_file` (`kind: "combined"`, `derived_from`,
  `combine_plugin_code`, `combine_plugin_version`, `combine_summary`). The new file joins each original's
  `combined_into`.
- **One step under the lock.** Reuse check, combine and save run under the broker's
  [metadata lock](index.md#broker-metadata-lock), in a worker thread (`_combine_under_broker_lock`). Two analyses of
  one set at once (a double click, two tabs) leave one file: the second waits, finds the first one's file and answers
  `reused: true`. The broker's other metadata writes wait while `plugin.combine` runs.
- The answer is `BRIMSetCombineResponse` `{combined, summary, reused}`. A `BRIMParseError` or `ValueError` raised by
  the plugin becomes a 422 `combine_failed`; the members stay as they are.

**`POST /files/{file_id}/parse`** on a member alone answers 422 (`code: "set_required"`, with `missing_roles`) and does
**not** move the file to `failed`. On the combined file it adds `checkpoints`, `verifications`, `history_start`, `represented_indexes` and
`neutral_leg_of` to `BRIMParseResponse` (the last two: [report-set history](report_set_zones.md#report-set-history)).

### 🚦 `complete` and the warning codes {: #complete-and-the-warning-codes }

`complete` is `True` when every required role has a file, no single-file role has several (`excess_files`), and the
members do not come from different accounts (`mixed_accounts`, decided on the account fingerprints). No other warning
blocks. The wizard localises `importWizard.reportSet.warning.<code>` and falls back to the English `message`.

| Source | Codes |
|---|---|
| Core | `unknown_role`, `excess_files`, `coverage_starts_late`, `coverage_ends_early`, `mixed_accounts`, `before_history_segment`, `covers_gap_fix`, `covers_no_account_rows` |
| Danske (`describe_set`) | `empty_member`, `mixed_accounts_in_file`, `overlap_mismatch`, `gap`, `balance_chain_broken` |
| Crédit Agricole (`describe_set`) | `empty_member`, `overlap_mismatch`, `account_gap`, `balance_chain_broken`, `ambiguous`, `no_counterpart`, `no_balance` |

??? note "Combined files: generated names, stale versions, deleted originals"

    - A combined file gets a generated name, `<provider_name> — combined <first day>…<last day>.csv`, never an
      original's: those may carry an account number (Danske's cash statement does).
    - `combine_is_stale` is `True` once the plugin version has changed since the combine. The next combine of the set
      builds a new file, because reuse needs the same version; the old one stays.
    - Deleting an original marks it `deleted` in the `derived_from` of its combined files, which stay readable because
      they carry the verbatim values. Deleting a combined file removes it from its originals' `combined_into`.

---

## 🧪 `combine` is pure {: #combine-is-pure }

`combine` is a **pure function of the members and of the plugin version**: it never reads the database. The same set
always yields the same combined file, which makes reuse safe and the file reproducible.

- Whatever depends on the broker's history in LibreFolio is applied by the core at parse time
  ([History start](report_set_zones.md#report-set-history)).
- `plugin_version` covers both `combine` and `parse`: bump it when either output changes for the same files.
- `combine` returns a `BRIMCombinedTable` (`headers`, `rows`, `summary`): unique headers including `lf_row_kind` and
  `lf_source` (`COMBINED_REQUIRED_HEADERS`), rows as wide as the headers.
- The plugin never writes the file; the core does, so the format is one for every plugin.
- `summary` is free-form and kept in the sidecar; the wizard's analysis detail reads its `outcomes` and `reasons`
  counters.

Danske's combined file has one line per source row (a pair is one line) plus the truth rows, sorted by value date:

| Column | Content |
|---|---|
| `lf_row_kind` | `pair`, `standalone`, `excluded`, `summarized`, `deferred`, `truth_cash`, `truth_position` or `verification` |
| `lf_zone` | `before`, `window`, `gap` or `after` |
| `lf_reason` | Why a row is excluded: `no_counterpart`, `ambiguous`, `not_yet_settled`, `outside_cash_coverage`, `status`, `reservation`, `unknown_type`, `invalid` or `superseded`; a `standalone` row may carry `in_gap` or `no_account` (Crédit Agricole) |
| `lf_checkpoint` | The checkpoint that absorbs the row, or the date of a truth row |
| `lf_source` | Role and line of the source row: `custody:12`, `custody#2:12` when the role has several files, `custody:12 + cash:40` for a pair |
| `lf_match_key` | The pairing key: value date, amount, currency |
| `lf_value`, `lf_currency`, `lf_proof` | Truth rows: the cash or the quantity, its currency, and the proof (`exact:E1`, `exact:E2`, `at_least:E3` or `discarded:<rule>:<reason>`) |
| `custody:<column>`, `cash:<column>` | The verbatim source values, except the custody account column, which is never copied |

---

## 🏷️ Tags

- Every transaction of a report-set plugin carries `import` and its `history_tag` (the generic suite checks it);
  Danske adds `demerger` on demerger lines.
- H0 is computed from `history_tag`, so the tag stays stable once users have imported with it. The default, the
  provider code without `broker_`, is the tag the existing plugins already write.
- Gap-fix corrections carry `import`, the `history_tag` and `gap_fix`.

---

## 🧪 Testing a report-set plugin {: #report-set-tests }

1. Put **synthetic** members (invented values, the real column layout) in `sample_reports/`, describe them in its
   `README.md`, and declare the sets in `test_sample_sets`, one `{role: [file names]}` per set:

    ```python
    @property
    def test_sample_sets(self) -> List[Dict[str, List[str]]]:
        return [{"custody": ["danske_bank-custody.xlsx"], "cash": ["danske_bank-cash.csv"]}]
    ```

2. The generic suite (`./dev.py test external brim-providers`) never parses a member alone: it combines every declared
   set and parses the combined file. `TestReportSetPlugin` checks (table below); `TestBRIMPlugin` then runs its usual
   checks on the combined files.
3. To put a set under `TestPluginFrontendContract` too, add it to `CONTRACT_SAMPLES` as a `_ContractSampleSet` (and any
   new todo reason code to `KNOWN_REASON_CODES`).
4. Pin the plugin's own rules in a dedicated module, like `test_external/test_brim_danske_bank.py`
   (`./dev.py test external brim-danske-bank`), registered in the test runner.

| `TestReportSetPlugin` checks | |
|---|---|
| Samples | exist and cover the required roles |
| Members | each recognised with its role and auto-detected for the plugin; `describe_member` and `describe_set` |
| `combine` | pure: two runs give the same table and leave the members untouched |
| Combined files | recognised without a role |
| A member alone | raises `BRIMSetRequiredError` |
| Parse contract | positions point at extracted assets; every transaction carries `import` and the history tag; exactly one `opening` checkpoint, the earliest |

The framework has its own suites: `./dev.py test services brim-report-sets`, `./dev.py test services brim-gap-fix` and
`./dev.py test api brim`.
