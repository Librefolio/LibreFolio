# 🧾 Per-file parse stats

`ParseDetailModal.svelte` (the `analyze` step of the [Import Wizard](../import-wizard.md)) shows each file's parse
outcome: total rows, the plugin's notices (warnings and notes apart), and the per-file duplicate counts (`unique` /
`possible` / `likely`) computed from [Layer 1](duplicates.md#duplicate-detection).

It is the fastest way to spot that a re-exported file overlaps an already-imported one before merging. For a report set
it also shows how the exports were matched ([Step `analyze`](report-sets.md#set-analysis)).

---

## ⚠️ Warnings and notes are counted apart

One rule decides:

- a notice whose `severity` is exactly `info` is a *note* (blue: the plugin explains a choice it made);
- any other severity, or none, is a *warning* (amber: something needs the user's attention).

The rule is `noticeSeverity` in `importNotices.ts`, the same rule as `severityOf` in `BrimNoticeList.svelte`, and the
step's four notice surfaces read it from there.

!!! example "A file with one note"

    A file whose only notice has `severity: "info"` shows, in the results column, a muted warning count of 0 and a
    blue note count of 1: the amber never lights for it.

## 🧩 The four surfaces

- **The results column** `noticeCount` (header `⚠️ ℹ️`): `noticeCountsCell` draws the two counts with
  `NoticeCounts.svelte`, each count named for screen readers. `noticeSortValue` sorts by warnings, then by notes, and a
  row with no parse result last.
- **The stats tile**: `NoticeCounts` again, fed by `parseAggregateStats()`'s `totalWarnings` (the warnings alone) and
  `totalNotes`.
- **The parse detail**: `splitNotices` gives one subsection per kind present, the warnings first.
- **The confirmation opened by Continue**: its intro counts only the kind it names — the warnings when there is one
  (`warningConfirmMessage`), otherwise the notes (`noticeConfirmMessage`).

The column's id is `noticeCount`: `DataTable` saves each column's width by id, and that width must fit the two numbers.
