# 📍 Truth points {: #truth-points }

What the files prove about cash and holdings, written as lines of the
[combined file](pairing_and_zones.md#danske-combined-file), and the corrections built from it. Part
of the [Danske Bank Importer](index.md).

---

## 🏁 Starting point and «After the gap»

One checkpoint per segment, on its eve: the first is `opening`, the others `gap`. The wizard titles
them *Starting point · ‹date›* and *After the gap · ‹date›*. On a later import, `apply_history()`
drops the checkpoints before the eve of H0, turns the ones from H0 on into `gap` checkpoints and
removes what H0 already represents
([The history start (H0)](../../../architecture/patterns/brim_plugin_guide/report_set_zones.md#report-set-history)).

**Cash** — the cash statement's running balance at the end of the checkpoint day, plus:

- the cash of the border rows summarised in it: trades made before the custody export and settled
  after the checkpoint (`border_cash`);
- the cash in flight that day ([In flight](#in-flight)).

For an opening that precedes the statement, the balance is the statement's first balance
([A cash statement that starts later](#a13-opening)). Any other day the statement does not cover
gets no cash (`not_covered`).

**Absorbed rows** — every cash row the checkpoint summarises (`lf_checkpoint`), with date, amount
and label. For the opening checkpoint, `opening_cash` is the checkpoint's cash minus their total:
the balance before them. The gap-fix explanation reads both.

### 📦 Positions {: #danske-positions }

Positions come from proofs inside the segment's window. Each is brought back to the checkpoint by
removing the movements imported in between (by value date), then adding the quantity of the
security in flight that day. At most one proof per security:

- **E1** — a `Tuotto` states the shares that earned it: exact. Discarded when another movement of
  the security falls in the 30 days up to its trade date (`recent_trades`), when those 30 days
  start before both the segment and the cash statement (`window_not_covered`), or when an excluded
  row of the security lies between the checkpoint and the proof (`excluded_rows`).
- **E2** — the old line of a demerger states the whole holding: exact. Discarded on a same-day
  movement of the security (`same_day_movement`) or on excluded rows.
- **E3** — when no exact proof holds, selling more than was bought since the checkpoint proves
  **at least** the largest shortfall (`at_least`). Discarded on excluded rows.
- Exact proofs that disagree, or that give a negative quantity, are all discarded (`conflict`), and
  E3 is tried instead.

An excluded row never discards a proof when it belongs to the opening: a custody trade settled
before the cash statement starts (`_absorbed_by_opening`,
[A cash statement that starts later](#a13-opening)). A discarded proof is written
`discarded:<rule>:<reason>` in `lf_proof` and listed by the `proof_discarded` notice. Danske never
states a `unit_cost`.

---

## ✅ End-of-period check

One `verification`, on the last day of the last segment — or on the cash statement's last day when
it ends first — provided the running balance covers that day. Its cash is the running balance plus
the cash in flight that day ([In flight](#in-flight)), and the wizard titles it
*End-of-period check · ‹date›*.

It is never a checkpoint: the next import brings the `not_yet_settled` and `deferred` trades one by
one, and a correction there would count them twice (the safety rule of the plugin guide).

The running balance (`_chain`) takes the booked rows (every class but `status`, `reservation` and
`invalid`: `_UNBOOKED_CLASSES`) by value date. Within a day it goes in reverse file order, since the
statement lists the newest rows first, and checks each day against `Saldo`, row by row or at least
as a day total.

A day that does not add up is a break: the chain goes on from that day's last `Saldo`, and the cash
of every checkpoint becomes a verification instead (`balance_chain_broken`, warned by both
`describe_set` and the parse).

---

## ✈️ In flight {: #in-flight }

A pair is recorded on its trade date, while the bank moves its cash on its value date, a few
business days later. In between, the trade is **in flight**: LibreFolio already holds it, the
bank's balance does not yet.

So every truth at a day D adds what is in flight at D (`_Analysis.in_flight(day)`): the paired
purchases and sales with trade date ≤ D < value date — their cash, a purchase negative and a sale
positive, and their quantity per security. It applies to:

- the cash of every checkpoint, and the verification a broken chain gives in its place;
- the positions of every checkpoint, each for its own security;
- the end-of-period verification.

The gap-fix then compares LibreFolio, in operation-date terms, with the bank, whose balances are in
value-date terms, without false corrections.

Only the imported purchases and sales count. A trade left out (`not_yet_settled`,
`outside_cash_coverage`…) or summarised is never in flight, nor is a `Tuotto`, whose two dates are
equal. The opening never has anything in flight, since every trade of the set comes after it; a gap
checkpoint or the end-of-period check may.

!!! example "A purchase in flight at the end of the period"

    The period ends on Friday the 28th. A purchase of 10 shares for 1,000.00 EUR is made on the
    27th and settles on Tuesday the 3rd. The statement's balance on the 28th still holds the
    1,000.00 EUR; the end-of-period check subtracts it, so it compares with LibreFolio, which
    already booked the purchase on the 27th.

---

## 🕰️ A cash statement that starts later {: #a13-opening }

When the cash statement starts after the custody export, the set still opens on the eve of the
custody export's oldest trade date, like any set (`core.build_timeline`): a trade is recorded on its
trade date, so the opening must come before every one of them.

- **The opening's cash** is the statement's first balance, in value-date terms: the balance before
  its first booked row, on the eve of its first booked day (`_checkpoint_lines`), plus the border
  rows as for any checkpoint.
- **A trade made before the statement starts and settled inside it** pairs as usual. It is imported
  as a `BUY` or `SELL` on its trade date, after the opening, with its true cost. The opening's
  positions subtract it, like any movement between the opening and a proof.
- **A trade settled between the opening and the statement's first day** has no cash row. It stays
  `excluded` (`outside_cash_coverage`, warning `excluded_outside_cash_coverage`). Its cash is inside
  the statement's first balance, so it lands in the opening, at most as many days early as the
  statement starts after the custody export. This is accepted.
- **Its units** belong to the opening too: such a row never discards a proof of its security
  (`_absorbed_by_opening`), so a later proof brings them into the opening's position. A security
  with no proof gets no opening position.
- **A sale straddling the statement's start, for a security with no exact proof** — the «at least»
  proof E3 gives the opening at least the shares sold, so the position never goes negative.
- **Only another excluded row** of that security between the opening (the custody export's eve) and
  the sale — a row of unknown status, an invalid or ambiguous one — discards E3. The security then
  has no opening position (`proof_discarded`), and saving refuses the sale's day with
  `balanceAssetNegative` unless the broker allows shorting.
- **A rare side effect.** The opening's border — the 5 business days after the checkpoint — starts
  on the custody export's eve too. A cash trade row with no custody counterpart, valued after that
  border and no later than the segment's last day, is `excluded` (`no_counterpart`, a warning)
  instead of summarised into the opening: the custody export covers its day, and its row is missing
  there.

!!! example "A statement that starts eight days later"

    The custody export starts on 2 March, the cash statement on 10 March. The opening is 1 March;
    its cash is the statement's balance before its first row of 10 March. A purchase valued on
    6 March has no cash row: it is excluded, and its cash is already inside that balance.

---

## 🧮 The `gap_fix` corrections

`compute_gap_fix()` (`backend/app/services/brim/brim_gap_fix.py`) is generic
([Plugin Guide → report sets](../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-sets),
[Import Wizard → Step gapFix](../../../frontend/components/features/import-wizard/gap-fix.md#gapfix-step)).
With this plugin's truth points it gives:

- **The state compared** — for each checkpoint in date order, LibreFolio's state at the end of the
  day: saved transactions (without pending deletions, hand-entered ones included), the editor's
  unsaved rows, the wizard's selection and the corrections proposed at earlier checkpoints.
- **Cash** — a difference above 0.01 € becomes a **Deposit** (`DEPOSIT`, the bank holds more) or
  a **Withdrawal** (`WITHDRAWAL`, it holds less), dated on the checkpoint. It brings the cash to
  the checkpoint's: the cash statement's balance, with what is [in flight](#in-flight).
- **Positions** — an `exact` position gets an `ADJUSTMENT` of the difference, positive or negative;
  an `at_least` one only the missing part. A position whose security is still unresolved is left
  out (`unresolved_asset`).
- **Cost** — with no `unit_cost` from Danske, every positive adjustment carries the blocker todo
  `gap_fix_cost` on `cost_basis_override`: the wizard tags it *cost to enter*, and the bulk editor
  waits for the cost. A negative adjustment carries no cost.
- Tags `import`, `danske_bank` and `gap_fix`; description
  `Gap-fix <date> — Danske Bank: <what> at the end of the day, as stated by the bank`.
- The end-of-period verification is compared (`ok` within 0.01 €), never corrected.

Once saved, a correction counts in H0 from the day after its date. A later set whose segment covers
its date gets the preview warning `covers_gap_fix`: delete the correction after the import, or the
cash counts twice. A segment that ends before H0 gets `before_history_segment` and is not imported.
