# 🔗 Pairing, zones and the combined file

How trades meet their cash, where every row goes, and the combined CSV. Part of the
[Danske Bank Importer](index.md).

---

## 🔗 Pairing trades with their cash

`_pair_rows()` pairs `buy`, `sell` and `income` rows only, on a key of **value date, amount to the
cent, currency and class** — `Arvopäivä`, `Summa` and the custody currency against `Pvm`, `Määrä`
and EUR. The class carries the direction. Within one key (`core.assign`):

- One custody row and one cash row pair.
- More than 8 candidates on either side (`MAX_MATCH_CANDIDATES`) are all `ambiguous`.
- Interchangeable candidates — the same name, quantity, price, trade date and order type on the
  custody side, one label on the cash side — pair in file order, so identical partial fills stay
  two trades.
- Otherwise `core.best_assignment()` keeps the assignment with the most compatible names, but only
  when every best assignment imports the same trades. If not, every candidate of the key is
  `ambiguous`: the plugin never guesses.

Two names are compatible when one normalised name is a prefix of the other, because the cash
statement truncates its labels (`core.compatible`). The name is a check, not a key: a pair whose
names differ still pairs, and the parse lists it in the `name_mismatch` notice.

**Several files of one role** (`core.RoleMerge`, the «rule M» of `TestRuleM`): each day belongs to
the file whose coverage covers it and ends last — custody files by trade date, cash files by value
date. The other files' rows of that day count once when identical, and become `excluded`
(`superseded`) when they differ; `describe_set` then warns `overlap_mismatch`.

---

## 🗺️ Segments and zones

```mermaid
flowchart LR
    B["before<br/>up to checkpoint 1"] --> W1["window 1<br/>starts with the border"]
    W1 --> G["gap<br/>up to checkpoint 2"]
    G --> W2["window 2"]
    W2 --> A["after"]
```

- **Segments** — the custody files' trade-date spans, merged when they overlap or touch
  (`_raw_segments`).
- **Proven holes** — two spans with a hole between them stay apart only when the cash statement
  proves trades in the hole: an unmatched cash trade valued after the first span and no later than
  5 business days after the eve of the second (`_proven_segments`). Otherwise they merge, hole
  included.
- **Gap** — each hole left between two segments (`gaps()`, the preview's `gap` warning).
- **Checkpoint** — the eve of each segment, the day before its oldest trade date
  (`core.build_timeline`). The first one too, also when the cash statement starts later
  ([A cash statement that starts later](truth_points.md#a13-opening)).
- **Window** — from the day after the checkpoint to the segment's last day plus 5 business days
  (`LAG_BUSINESS_DAYS`), capped at the next checkpoint. Its **border** is the first 5 business days
  after the checkpoint. Business days skip weekends only: holidays are not known.
- **Zones** of a value date (`core.zone`): `before` (up to the first checkpoint), `window`, `gap`
  (after a window, up to the next checkpoint) and `after` (beyond the last window).

## 🎯 Outcomes

Every row gets exactly one outcome (`_Analysis._settle`):

| Row | Outcome |
|---|---|
| Custody row and cash row on one key | `pair` |
| Deposit, withdrawal, tax, fee or interest | `standalone`, imported with its own date |
| Demerger line | `standalone` |
| Cash trade or income without counterpart | `summarized`, `deferred` or `excluded`: see the list below |
| Custody trade or income without counterpart | `excluded`: `not_yet_settled` (valued after the cash statement's last day), `outside_cash_coverage` (outside the statement's spans), else `no_counterpart` |
| Ambiguous; superseded; `status`, `reservation`, `unknown_type`, `invalid` | `excluded` with that reason |

A cash trade or income without counterpart (`_unpaired_cash_outcome`) is:

- in `before` or `gap` — `summarized` in that zone's checkpoint;
- inside its segment's border — `summarized` in its own segment's checkpoint;
- valued after the segment's last day — `summarized` in the next segment's checkpoint, or
  `deferred` when there is none;
- in `after` — `deferred`;
- elsewhere in the window — `excluded` (`no_counterpart`).

The cash rows of the `before` zone — standalone, `ambiguous` or `unknown_type` — are also absorbed
by the first checkpoint. The full matrix, zone by zone, is in the plugin guide, under *Zones and
outcomes*.

The wizard's **Matching securities ↔ cash** reads the combined summary: the outcomes as chips
(*pairs*, *standalone rows*, *summarised in a checkpoint*, *with the next import*, *excluded*) and
one row per reason
([Import Wizard → Step analyze](../../../frontend/components/features/import-wizard/report-sets.md#set-analysis)):

| `lf_reason` | Wizard label | For Danske |
|---|---|---|
| `no_counterpart` | no counterpart | a trade or income in one file only, inside a window |
| `ambiguous` | ambiguous | candidates that cannot be told apart |
| `not_yet_settled` | not settled yet | a custody trade valued after the cash statement's last day |
| `outside_cash_coverage` | settled before the cash statement starts | a custody trade valued outside the cash statement's spans; valued before its first day, it belongs to the opening ([A cash statement that starts later](truth_points.md#a13-opening)) |
| `status` | not executed or not booked | a custody `Tila` other than `Toteutettu`, or a cash `Tila` other than `Toteutunut` on a row that is no `Varaus`: the `excluded_status` warning, with the link to open an issue |
| `reservation` | reserved, not booked | a cash row labelled `Varaus`: no notice, one log line |
| `unknown_type` | unknown type | an order type or a label the plugin does not know |
| `invalid` | invalid | missing or inconsistent values |
| `superseded` | replaced by a newer file | several files of one role disagree on a day |

---

## 📄 The combined file {: #danske-combined-file }

`_TableBuilder` writes one line per source row — a pair is one line — plus the truth rows
(`truth_cash`, `truth_position`, `verification`), sorted by day, the data lines before the truth
rows of the same day. The columns are the nine `lf_*` columns, then the verbatim `custody:<column>`
and `cash:<column>` values; the custody account (`Säilytystili`) is never copied.

The core writes the file (`write_combined_csv`: UTF-8 with BOM, `;`) under a generated name,
`Danske Bank — combined <first day>…<last day>.csv`, because the cash statement's own file name may
carry an account number. What each `lf_*` column holds is in the plugin guide, under *`combine` is
pure*.

`summary`, kept in the sidecar as `combine_summary`, holds `rows` per role, `outcomes`, `zones`,
`reasons`, `segments`, `gaps`, `checkpoints`, `verifications`, `balance_chain` (`ok` or `broken`)
and `overlap_mismatch_days`. `combine` refuses custody files without a dated row
(`BRIMParseError`, so a 422 `combine_failed`).

`plugin_version` covers `combine` and `parse` alike: bump it whenever either output changes for the
same files. The existing combined files then show **To re-combine**, and the next analysis rebuilds
them.
