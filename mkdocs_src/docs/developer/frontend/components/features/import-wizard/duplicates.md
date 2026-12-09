# 🧬 Duplicates in the Import Wizard

How the [Import Wizard](../import-wizard.md) decides that two transactions are the same, and the review UIs built on
that decision: the Batch Duplicate Resolver (step `duplicates`) and the N-way compare.

```mermaid
flowchart LR
    P[parse: vs database] --> M[merged rows]
    M --> B[in-batch + editor pass]
    B --> G{cross-file groups?}
    G -- yes --> D[duplicates step]
    G -- no --> R[review]
    D --> R
```

---

## 🧬 Duplicate detection {: #duplicate-detection }

Detection runs in **two independent layers**. Each merged row keeps the verdicts that come from outside the batch in
fields of their own:

- the database verdict in `dbDuplicateStatus` (`likely` / `possible`);
- the bulk-editor verdict in `pendingMatchStatus` (`pending_duplicate` / `pending_possible_duplicate`).

It still **displays one status**, `duplicateStatus`: the database verdict (or `unique`) unless the in-batch pass or an
editor match rewrote it.

`duplicateStatus` alone cannot tell whether a row collides with something *outside* the batch: the in-batch pass
rewrites it to `pending_duplicate` on the secondaries of a cross-file group. That pass never touches the two kept
fields, so the resolver reads those (`hasFirmOutsideCollision`, [below](#batch-duplicate-resolver)).

Every recheck starts them afresh (`rowAfterRecheck`): the database verdict is replaced, never carried over, because a
correction can clear a false duplicate and a stale `likely` would keep the row out of the keepers.

### 🗄️ Layer 1 — against the database (backend)

When a plugin parses a file, the backend compares each draft against transactions **already stored** in LibreFolio and
returns two index lists per file: `tx_possible_duplicates` and `tx_likely_duplicates`. The wizard maps them to:

- **`likely`** — a full match against a stored transaction. **Deselected by default.**
- **`possible`** — the numbers match but something soft (typically the description) differs. **Kept selected** for the
  user to verify.

### 🧺 Layer 2 — in-batch and against the editor (frontend)

The wizard also compares each merged row against **the other rows in this same import** and against **unsaved rows
already staged in the editor** (`TransactionBulkModal`). This catches the same movement in two overlapping exports, or
a file the user re-imports after staging it without saving. It produces:

- **`pending_duplicate`** — an exact in-batch/editor twin. **Deselected by default.**
- **`pending_possible_duplicate`** — same numbers, different description. **Kept selected** for review.

### 🔑 The dedup signature {: #dedup-signature }

Both frontend tiers are decided by `buildDedupKey` + `dedupKeysMatch`. The signature is built **only from fixed and
numeric fields**, never from the free-text description:

| Field | Notes |
|-------|-------|
| Broker id | Same broker only |
| Transaction type | `BUY` / `SELL` / `INTEREST` / … |
| Date | Day granularity (first 10 chars) |
| Quantity | `sameDedupQuantity`, the backend's rule (see the list below) |
| Cash code + amount | Amount within `AMOUNT_TOLERANCE` (`0.01`), computed exactly; an empty amount reads as `0` |
| Per-unit cost override | Distinguishes cashless `ADJUSTMENT` legs booked at different prices (e.g. succession transfers); compared by `sameDedupQuantity` too |
| Asset identity | ISIN / symbol / name / fake-id |

`sameDedupQuantity` follows the backend's rule:

- two quantities are equal once both are rounded half-up to the decimals of the less precise one, and never more than
  `QUANTITY_TOLERANCE` (`0.0001`) apart;
- they are read exactly from the decimal text, never as a float; a text that is no plain decimal forms no key, an
  empty one reads as `0`.

!!! example "Two quantities"

    `0.00015` meets a stored `0.000153`; `0.00015123` and `0.00015098` stay apart.

!!! note "Description decides the tier, not the match"

    Two rows are *candidates* when their signatures match within tolerance. The **normalized description**
    (`normalizeDedupDescription`: lower-cased, all whitespace stripped, so `DT EMISS.` == `DTEMISS.`) then decides the
    tier:

    - description **equal** → **sure** duplicate (`pending_duplicate`)
    - description **differs** → **possible** duplicate (`pending_possible_duplicate`)

    This mirrors the product rule: a duplicate is judged on all fixed/numeric data; an equal description makes it
    certain, a differing description only probable.

### 🚦 Status reference {: #status-reference }

| Status | Layer | Meaning | Default selection |
|--------|-------|---------|-------------------|
| `unique` | — | No match anywhere | ✅ selected |
| `possible` | vs DB | Numbers match a stored tx, description differs | ✅ selected (review) |
| `likely` | vs DB | Full match against a stored tx | ⬜ deselected |
| `pending_possible_duplicate` | in-batch / editor | Signature match, description differs | ✅ selected (review) |
| `pending_duplicate` | in-batch / editor | Signature **and** description match | ⬜ deselected |
| `before_opening` | opening-date gate | `date < broker opening date` | ⛔ blocked (not selectable) |
| `before_history` | report-set history start | `date < history_start` (H0) | ⛔ blocked and hidden behind a counter |

`duplicateStatusAllowsAutoSelect` implements the default-selection column above.

- `before_opening` is **not** a duplicate status: it comes from the broker's opening-date gate
  (`beforeOpeningIndices`) and is shown here only because it shares the review-step status filter.
- Neither is `before_history`: it marks the rows of a report set that are already in LibreFolio
  (`beforeHistoryIndices`, see [Step `review`: rows before H0](report-sets.md#rows-before-history)).

---

## 🧹 Batch Duplicate Resolver {: #batch-duplicate-resolver }

When several files overlap in time, deselecting twins one by one is tedious. The **Batch Duplicate Resolver** (the
`duplicates` step) automates it.

- **Grouping** — `buildDuplicateGroups` clusters merged rows by matching signature and keeps only clusters that span
  **≥ 2 source files** (a real cross-file overlap). Each cluster is then partitioned by normalized description.
- **Tier** — `DuplicateTier` is `'sure'` when every partition is cross-file (a *total* overlap) or `'probable'` when
  at least one partition is single-file (a *partial* overlap). It reaches the user as the similarity label
  (`duplicateSimilarityLabel` → *Total* / *Partial*).
- **File priority** — the user orders the source files with an **`OrderableList`** (our custom component). In each
  description-partition the primary (`groupPartitions`) is the **highest-priority copy without a firm outside
  collision**. `defaultKeeperIndices` keeps that primary; the rest are marked non-keepers and deselected.
- **Firm outside collision** — `hasFirmOutsideCollision`: a DB `likely` or an editor `pending_duplicate`; `possible`
  and `pending_possible_duplicate` do not count.
- **Every copy collides** — the primary is the highest-priority copy **for display only** and the partition keeps
  none: a copy already in the database or in the unsaved editor is never the default keeper. An explicit manual choice
  is still respected.
- **Recalculate** — after re-ordering priority, the user can recompute the keepers, discarding any manual per-row
  choices and re-deriving them from the new priority order.
- **Member table** — each group renders its members in a **`DataTable`** (`resolverMemberColumns`) with a keep
  checkbox, keeper/duplicate badges, and the file/description columns, so the same formatting and icons as the main
  transactions page are reused.

### 🔁 Recheck carry-over

A duplicate recheck (`refreshDuplicateReport`) does not reset the resolver.

- A group counts as *changed* when it has no same-member predecessor (new or reshaped), or when the user had
  arbitrated it and one of its copies started or stopped colliding firmly (`hasFirmOutsideCollision`).
- `carryResolverChoices` carries the choices of every arbitrated group that is not changed; every other group starts
  from its defaults, an untouched one even when a copy's status changed.
- Groups are matched by **member set, not by `key`**, because the key embeds the asset identity, which changes when an
  unresolved asset gets bound.

The status clause exists because the backend narrows its database match to the bound asset only once the asset is
resolved. Re-binding a group on the review step can turn a unique copy into a database duplicate, which a choice
carried from before would import.

### 🏁 Final recheck {: #final-recheck }

The recheck run by **Import N transactions** (`handleImport`) sends the user back to `duplicates` only when it finds
changed groups, with:

- a warning toast ("The final duplicate check found new or changed duplicates between your files. Review them before
  importing.");
- the app event `tx.import.duplicates.changed` (detail: each changed group's key and member indices).

Otherwise the import goes on. If the selection changed — e.g. a new DB verdict moved a default keeper — the
`tx.import.selection.changed` guard keeps the user on `review` with a warning. If not, the rows go to the bulk editor,
through [`gapFix`](gap-fix.md#gapfix-step) first when a report set brought truth points and the gap-fix has something
to show.

!!! tip "Why a row can still reach the review step as a duplicate"

    Only the **cross-file, auto-resolved** twins are removed up front: a group's secondaries, unless the user kept them
    (`isResolvedAwayDuplicate`). Two kinds of row still reach the review step flagged, so the user stays aware of them,
    both simply deselected by default:

    - the display primary of a partition whose every copy already exists, listed with its own database or editor
      badge, like any database twin;
    - a row whose duplicate lives in the *unsaved editor* (not in another imported file), shown as `pending_duplicate`.

---

## 🔍 N-way Compare Modal {: #n-way-compare }

`TransactionCompareModal.svelte` lets the user compare duplicate candidates **side by side** before deciding which to
keep. It is deliberately presentational (an *N*-column field-by-field grid) and takes:

- `title`, an optional `hint`, `open` and `onClose`;
- `fields` — the rows to show (`CompareField`: `key`, `label`, optional `align`): date, type, amount, description, …;
- `columns` — one per candidate (`CompareColumn`): the header's `title` carries the **provenance** (source file name,
  or the database `#id` when the counterpart is already stored), `subtitle` the broker, `selectable` whether it can be
  kept;
- each column's `cells`, keyed by field: the parent supplies both a human `display` value and a normalized `cmp` token,
  so purely cosmetic markup differences do **not** count as a real difference; differing cells are highlighted;
- `defaultKept` (the columns kept when the modal opens), `resetKept` (where the restore button goes back to) and
  `onKeep` — when it is given and ≥ 2 columns are `selectable`, each column gets its own keep toggle, as the resolver
  table does.

Because it is *N*-way (not limited to two transactions), it can compare a whole duplicate group at once, or a candidate
against several stored transactions.

On the review step, a row's status badge opens **the comparison it claims** (`compareTargetFor`, dispatched by
`openBadgeCompare`):

- a database badge (`likely` / `possible`) → the row against the stored transaction (`openDbCompare`), even when the
  row also belongs to a cross-file group; none when the row has no stored match to show;
- an editor match → the row against the unsaved editor row (`openPendingCompare`);
- an in-batch secondary → the whole group, *N*-way (`openLotCompare`);
- `unique` → none.
