# 🗺️ Report sets: zones and truth points

How a report-set plugin places each row of a set, which truth points it derives, where LibreFolio's history starts,
and how the gap-fix turns truth points into corrections. Part of the [BRIM Plugin Guide](index.md); the roles, the set
and its API are in [Multi-report plugins](report_sets.md). The examples are Danske Bank's; Crédit Agricole's
differences are [at the end](#report-set-ca).

---

## 🗺️ Zones and outcomes

Danske places every row on the **value-date** axis:

- a **segment** is the continuous span covered by the custody files (by trade date). Files that overlap or touch form
  one segment; two segments stay apart only when the cash statement **proves** trades between them (a cash trade row
  without counterpart);
- the **window** of a segment runs from the day after its checkpoint to its last day plus the settlement lag (5
  business days), capped at the next checkpoint. Its **border** is the first 5 business days after the checkpoint;
- **before** is up to the first checkpoint, a **gap** lies between a window and the next checkpoint, and **after** is
  beyond the last window.

```mermaid
flowchart LR
    B["before"] --> C1(["checkpoint<br/>eve of segment 1"])
    C1 --> W1["window 1<br/>border = first 5 business days"]
    W1 --> G["gap"]
    G --> C2(["checkpoint<br/>eve of segment 2"])
    C2 --> W2["window 2"]
    W2 --> A["after"]
```

The axis places the rows; it does not date them. The parse records each transaction on its operation date, under the
rule *The operation date, and only settled rows* ([Import philosophy](import_rules.md#import-philosophy-currency-rules)):
the custody trade date (`Kauppapäivä`) for a pair, or the `Pvm` of a cash-only row, its only date. Pairing, zones,
`not_yet_settled` and `deferred` read the value date, because the bank moves the cash on that day.

Every row gets exactly one outcome, with a reason when it is excluded: no row leaves the set's accounting, not even one
left out without a notice (`reservation`).

| Row | before | window | gap | after |
|---|---|---|---|---|
| Cash with no counterpart by nature (deposit, withdrawal, tax, fee, interest) | `standalone`, absorbed by the first checkpoint | `standalone` | `standalone`, imported with its own date | `standalone` |
| Cash trade or income **with** its custody row | — | `pair`: one transaction | — | — |
| Cash trade or income **without** its custody row | `summarized` in the first checkpoint | see below | `summarized` in the next checkpoint | `deferred`: it comes with the next import |
| Custody trade or income without its cash row | — | `excluded`: `not_yet_settled` (settled after the last cash row), `outside_cash_coverage` (outside the cash statement), otherwise `no_counterpart` | — | — |
| Custody demerger line | — | `standalone`: a cashless `ADJUSTMENT` | — | — |
| Not executed or not booked; reserved (`Varaus`); unknown type; invalid | `excluded` (`status`, `reservation`, `unknown_type`, `invalid`) | same | same | same |

A cash trade or income **without** its custody row, inside a window:

- in the border: `summarized` in that checkpoint (a trade made before the custody export, settled after its start);
- after the segment's last day: the outcome of the next zone;
- elsewhere: `excluded` (`no_counterpart`).

**Pairing** keys on value date, amount to the cent, currency and direction (`Osto` with a positive quantity, `Myynti`
with a negative one, income with a positive amount).

- The name is only a consistency check: the cash statement truncates its labels, so one name must be a prefix of the
  other. A unique key with a different name still pairs, with a `name_mismatch` notice.
- Pairing is one to one: identical candidates pair in file order; candidates that cannot be told apart are all
  `ambiguous` (so are more than 8 per side). The plugin never guesses.

**Several files of one role** (rule M): each day belongs to the latest file covering it. Identical rows count once
(identical partial fills inside one file stay two rows). Where the files disagree on a day, the losing file's rows are
`excluded` (`superseded`) and `describe_set` reports `overlap_mismatch`.

---

## 📍 Truth points and the safety rule

A truth point is what the bank states at a date. The plugin returns two kinds in `BRIMParseOutput`:

| Kind | Fields | Use |
|---|---|---|
| **`BRIMCheckpoint`** | `as_of`; `kind` (`opening` for the earliest, `gap` for later ones); `cash` (one `BRIMTruthCash` per currency); `positions`; `absorbed`; `evidence` | The gap-fix compares it with LibreFolio and proposes corrections |
| **`BRIMVerification`** | `as_of`, `cash`, `evidence` | Compared, never corrected |

- `positions` are `BRIMTruthPosition`: the parse's fake `asset_id`, a `quantity`, `exactness` `exact` or `at_least`,
  an optional `unit_cost`.
- `absorbed` is `BRIMAbsorbed`: how many rows the checkpoint summarises, their net cash, the rows themselves and, for
  the opening, the balance before them.

!!! warning "The safety rule"

    A truth point may become a **checkpoint** (produce corrections) only if **no future import will bring, one by one,
    the rows it summarises**. Otherwise it is a **verification**.

    Danske's eve of a segment qualifies: it summarises only trades no custody file of the set covers, plus, when the
    cash statement starts after the custody export, the trades settled before the statement's first day, which the set
    leaves out (`outside_cash_coverage`). The end of the last segment does not: the next import brings its
    `not_yet_settled` and `deferred` trades, and a correction there would count them twice.

```mermaid
flowchart TD
    T["Truth point"] --> Q{"Will a future import<br/>bring its rows one by one?"}
    Q -->|no| CP["Checkpoint<br/>gap-fix may correct"]
    Q -->|yes| V["Verification<br/>compared only"]
```

### 📌 Danske's checkpoints

Danske puts a checkpoint on the eve of each segment, the day before its oldest trade date; the first segment's too,
even when the cash statement starts after the custody export.

- **Cash**: the statement's running balance at the end of that day plus the cash of the segment's border rows. For an
  opening that precedes the statement, that balance is the statement's first balance, the one before its first booked
  row.
- **Positions**: from proofs inside the segment, each brought back to the checkpoint by removing the movements imported
  in between.

| Proof | States | Exactness |
|---|---|---|
| **E1** | a `Tuotto` (income) states the shares held | exact, unless a movement of that security falls in the 30 days before it |
| **E2** | the old line of a demerger states the whole holding | exact |
| **E3** | selling more than was bought since the segment started | **at least** the largest shortfall |
| **E4** | an excluded row of the same security between the checkpoint and the proof | discards the proof, except a trade settled before the cash statement starts (`outside_cash_coverage`): that one belongs to the opening |

- **In flight.** Every truth (a checkpoint's cash and positions, every verification) also adds the cash and, for a
  position, the quantity of the trades the set imports with a trade date up to that day and a value date after it.
  LibreFolio records them on their trade date and the bank books them on their value date, so both sides compare in
  operation-date terms.
- Discarded proofs are reported (`proof_discarded`).
- A final verification compares the cash at the end of the last segment, or of the cash statement if it ends first.
- The running balance is checked day by day. When it does not add up, the cash of every checkpoint becomes a
  verification (`balance_chain_broken`).

!!! example "Cash in flight"

    The set imports a purchase with trade date 30 June and value date 2 July, for 1,000.00 EUR. The bank's balance at
    the end of 30 June does not include it yet; LibreFolio's does. The truth for 30 June therefore adds the
    −1,000.00 in flight to the bank's figure, and both sides compare the same money.

---

## ⏮️ The history start (H0) {: #report-set-history }

`history_start()` in `backend/app/services/brim/brim_report_sets.py` is the first day of the broker history LibreFolio
already holds for the plugin: the date of the oldest broker transaction carrying the plugin's `history_tag` as an exact
tag. A `gap_fix` correction counts from the **day after** its date, since it summarises everything up to the end of
that day. The preview's `history_end` and `history_count` come from the same read of the tagged transactions.

With no such transaction this is the **first import**, and `apply_history()` sets H0:

- to the day after the first checkpoint;
- with `pre_checkpoint_policy == "import"`, to the date of the oldest parsed transaction, but never later than the day
  after the first checkpoint (the opening checkpoint belongs to the history).

At parse time `apply_history()`:

- keeps only the checkpoints dated on or after the eve of H0, so a first import keeps its opening checkpoint and a
  segment entirely before the history is dropped;
- when a checkpoint is dropped for that reason, turns each verification with `corrects_if_opening_dropped` (dated from the
  eve of H0 on) into a `gap` checkpoint of cash only: a plugin that worked its opening back from a later stated balance
  (Crédit Agricole's [computed opening](../../../backend/brim/credit_agricole/pairing_and_balances.md#computed-opening))
  keeps the correction that balance made before;
- on a later import, removes from the kept checkpoints their `opening_cash` and the absorbed rows dated before H0,
  which are already represented, and turns each kept checkpoint dated from H0 on into a `gap` checkpoint (the plugin
  cannot know H0);
- returns H0 as `BRIMParseResponse.history_start`: the wizard never selects a row dated strictly before it.

A plugin that imports rows with no account export tags them (`BRIMProvider.no_account_tag`). On a later import
`represented_indexes()` lists, in `BRIMParseResponse.represented_indexes`, the tagged rows dated up to **L**, the last
saved day the account backed (the most recent saved transaction of the plugin without that tag, a gap-fix correction
included). The wizard shows them and never selects them; they stay in the output so the indexes of todos and links do not
move. With no such day, or no tag, nothing is listed: the duplicate search decides. A plugin that writes a neutral cash
leg beside a row also fills `BRIMParseOutput.neutral_leg_of` (leg index → row index), so the wizard selects the two
together.

The preview reads the same history:

- `before_history_segment` warns about a segment older than the history (it will not be imported);
- `covers_gap_fix` warns about an earlier `gap_fix` correction inside a segment of the set (remove it by hand, or the
  cash counts twice);
- `covers_no_account_rows` warns when saved rows made with no account export fall inside a period one cash file covers (the
  trade-axis coverage items of the roles with `must_cover`, each file on its own: a day between two files is not covered, and
  a re-import of the same set must not warn). The advice is to delete this broker's transactions and import all its files again
  together: a gap-fix correction saved later sums up the cash of the days before it, so deleting only the `no_account` rows leaves
  that cash counted twice. `count` is operations, never the legs; `start` and `end` are the periods of the files that hold a
  counted day.

The days around H0 and around a role's coverage (H0's eve, the day after a correction, the eve of the period a role
must cover) move with `shift_date()` (`backend/app/utils/datetime_utils.py`), which holds them at the calendar's ends.
A report dated 0001-01-01 or 9999-12-31 is read, and its rows are refused at **Save All** like any date out of range,
instead of failing the whole parse.

---

## 🧭 Where Crédit Agricole differs from Danske {: #report-set-ca }

The second plugin shows which parts of the pattern are the plugin's own. Details:
[Crédit Agricole Importer](../../../backend/brim/credit_agricole/index.md).

| | Danske Bank | Crédit Agricole |
|---|---|---|
| Roles | `custody` XLSX, `cash` CSV | `securities` and `account`, each CSV or XLSX |
| Rule M | `latest` / `differs` | `most_rows` / `not_contained` |
| Pairing key | trade kind + value date + amount + currency + direction | kind of fact + amount to the cent (half-up) + **same value date** + currency; dividends never pair |
| Axis of zones | value date, over segments of the custody history | operation date, over the balances of the account (`before`, `window`, `gap`) |
| Truth points | the eve of each segment, positions from proofs E1–E4 | the opening balance, the end of each **hole**, positions of the opening from the transfers; every closing balance is a verification |
| Cash correction | at the eve of a segment | only for a `hole` (balances differ and no row lies between them); a `broken` interval is a warning |
| `pre_checkpoint_policy` | `summarize` | `import` |
| Cash in flight | trades with a trade date up to the day and a value date after it | pairs recorded (securities date) and not booked (account date), **and the opposite** |
| Combined `lf_row_kind` | `pair`, `standalone`, `excluded`, `summarized`, `deferred`, `truth_cash`, `truth_position`, `verification` | `pair`, `standalone`, `excluded`, `truth_cash`, `truth_position`, `verification` |
| Automatic cash legs in the parse | none | none, except a neutral `DEPOSIT` / `WITHDRAWAL` for a row with no account export (`no_account`) |

The shape of the analysis is the same in both: read the members, apply rule M, classify, pair, decide the outcome of
**every** row, derive the truth points, write the combined file, parse only that file.

---

## 🧮 `POST /brokers/import/gap-fix`

The wizard calls it after the review, once per broker and plugin, with `BRIMGapFixRequest`
`{broker_id, plugin_code, checkpoints, verifications, selection, pending_creates, pending_delete_tx_ids}`:

- the truth points of the parse, positions already resolved to real assets by the wizard;
- the transactions it is about to hand to the editor (`selection`);
- the editor's unsaved rows and pending deletions.

The answer, `BRIMGapFixResponse`, has one `BRIMGapFixCheckpointResult` per checkpoint in date order, then the
verifications. **It writes nothing.** The endpoint accepts any registered plugin, since it reads only `history_tag` and
`provider_name`.

For each checkpoint, LibreFolio's state at the end of `as_of` is the sum of:

- the broker's saved transactions (`TransactionService.get_balances_at_end_of`, without `pending_delete_tx_ids`);
- the unsaved rows, the selection and the corrections proposed at earlier checkpoints (counted as accepted), dated up
  to `as_of`.

Then:

| Part | Result |
|---|---|
| **Cash**, per currency the bank states | A difference above 0.01 becomes a `DEPOSIT` (positive) or a `WITHDRAWAL` (negative) dated `as_of` |
| **Position**, `exact` | An `ADJUSTMENT` of the difference, positive or negative |
| **Position**, `at_least` | Only the missing part, never negative |
| **Position** on an asset still a fake id | Left out, with an `unresolved_asset` note |
| **Explanation** | How many absorbed rows LibreFolio does not have yet (matched on date, currency and amount, one transaction per row) and their cash; the opening balance (opening checkpoint only); the part of the difference these do not explain |

- A positive adjustment without a known `unit_cost` gets a blocker todo `gap_fix_cost` on `cost_basis_override` (its
  `tx_index` counts within that checkpoint's proposals). A negative one carries no cost.
- Each verification gets the same cash comparison, `ok` when every currency is within 0.01, and never a proposal.
- Proposals are ordinary `TXCreateItem`s described as
  `Gap-fix <date> — <provider_name>: <what> at the end of the day, as stated by the bank`; the bulk editor saves them
  like any other row.

!!! example "A cash correction at a checkpoint"

    The bank states 5,000.00 EUR at the end of 31 March. LibreFolio's saved rows plus the selection give 4,800.00 EUR,
    and two absorbed rows LibreFolio does not have sum to 150.00. The proposal is a 200.00 EUR `DEPOSIT` dated
    31 March; the explanation shows the 150.00 from the absorbed rows and 50.00 they do not explain.

### 🛑 When LibreFolio's side cannot be summed

The endpoint answers **409** `{"code": "ledger_unreadable", "message": …}` instead of comparing, because a wrong
balance would propose a correction duplicating the money it cannot read. Two causes, both on the broker's transactions
dated up to a checkpoint's `as_of` and not among `pending_delete_tx_ids`:

- **A value that is no number**: a quantity or an amount reading `None`, left by another tool or an older release.
  `get_balances_at_end_of` raises `UnreadableLedgerError`; `brim_gap_fix` turns it into `BRIMLedgerUnreadable`.
- **A cash currency that is not a canonical ISO 4217 code**: a name or number saved as written (`978`, `EURO`), or a
  code in another case (`eur`). Such a balance is a bucket of its own the bank's `EUR` never meets. The refusal names
  at most five such codes, each with the code it stands for (`'978' (EUR)`), checked by `_refuse_non_iso_cash` in
  `brim_gap_fix.py` after the unreadable-value check. Only `Transaction.currency` counts: the cost basis is no cash.

The wizard shows the refusal in that broker's group, in the UI language
([how it is translated](refusals.md#gap-fix-failure)).
