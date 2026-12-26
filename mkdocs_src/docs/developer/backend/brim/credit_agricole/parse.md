# 🧾 Crédit Agricole — What the parse writes

Each line of the [combined file](pairing_and_balances.md#combined-file) as transactions, checkpoints, notices
and todos. Part of the [Crédit Agricole Importer](index.md).

---

## 🧾 From a line to transactions {: #parse }

`parse(combined)` books each line; the arms are in `_booking.py`.

- **Every transaction is dated with the operation date** — the securities `Data operazione` for a pair, `Data Op.`
  for an account row on its own — **never with the value date**, which only pairs the rows.
- There is **no `auto_cash` leg anywhere** in a combined file: the real cash is the account's.

| Line | Transactions |
|---|---|
| `pair`, coupon | `INTEREST`, quantity 0, on the asset named by the securities row; cash = the account amount **plus** the withholding when the account description spells it (`RITENUTA: 13,36`), then a linked `TAX` of minus the withholding tagged `withholding_tax`. Tags `import`, `credit_agricole`; description `CEDOLA: <name>` |
| `pair`, purchase (`ACQ.CONT.SU MERC.`, `SICAV: SOTTOSCR`) | `BUY` of the securities quantity; cash = minus the absolute account amount; no `DEPOSIT` |
| `pair`, fund redemption | `SELL` of minus the securities quantity; cash = the account amount |
| `pair`, maturity (`TITOLI SCADUTI`) | The shared `model_bond_maturity` with the securities price and the position held by the other securities rows: a `SELL` at par and, when the amount exceeds par, an `INTEREST` tagged `maturity_premium`; the cash is the account's; a `derived_quantity` todo when the nominal is derived |
| `standalone`, securities `transfer_in` | `ADJUSTMENT`, cashless, with `cost_basis_override` (a bond's `Prezzo` / 100, otherwise `Prezzo`), description `[CAUSALE — successione / transfer-in] …`; one `ca_succession_transfer_in` info notice for all |
| `standalone`, securities `in_gap` | the same arm as a pair, with the cash of the `Controvalore` (coupon `+`, purchase `−`, redemption `+`) and no counter-leg |
| `standalone`, securities `no_account` | the same arm as a pair, with the cash of the `Controvalore`, the tag `no_account_cover` and the marker `[senza estratto conto]` on every transaction it makes, and a [neutral leg](#neutral-legs) for a purchase, a redemption or a maturity |
| `standalone`, account | the [account arm](account_rows.md#account-arm) |
| `excluded` | no transaction; a [notice](#ca-notices-and-todos) |
| `truth_cash`, `truth_position`, `verification` | `checkpoints` and `verifications` of the output (`kind` is `opening` when `lf_zone` is `before`, else `gap`) |

An asset is a **fake id** keyed by the lower-cased security name (the securities export has no ISIN). The ISIN that
the account row of a pair names links to the same asset, so a coupon seen only on the account, with that ISIN,
uses the same id. A set has as many `INTEREST` as coupons, never double.

### 🧮 Neutral legs {: #neutral-legs }

No account export says where the money of a `no_account` row came from or went. So the parse writes the other half itself, on the
same day and in the same currency, with the description `Cassa neutra: <causale>: <name> [senza estratto conto]`, the tags
`import`, `credit_agricole`, `no_account_cover` and no parent:

- a **purchase** gets a `DEPOSIT` of its amount, placed **before** the `BUY`;
- a **redemption** gets a `WITHDRAWAL` of its amount, placed **after** the `SELL`;
- a **maturity** gets a `WITHDRAWAL` of the principal at par only; the premium above par stays an `INTEREST`, real money, with no leg;
- a **coupon** is the net amount the file shows, one `INTEREST` with no `TAX`: the withholding is written only by the account export.

The cash ends each day at the sum of the coupons and premiums, never below zero (the balance check walks the end of each day, so
the order inside a day is for the reader). The opening balance of the account export then corrects the rest, as for any set.
The tag `no_account_cover` marks every transaction of such a row: the history logic of a later import reads it.
The leg is not linked to its row in the database: it stays a free transaction. The parse says which leg belongs to which row in
`BRIMParseOutput.neutral_leg_of` (leg index → row index, paired by identity, so two equal purchases never mix), and the wizard
selects and deselects the two together; changing the amount of the row does not touch the leg.

On a later import the rows tagged `no_account_cover` and dated up to the last day an earlier import held **with** the account (the
latest saved row that moves cash and has no such tag; a gap-fix counts, a succession with no cash does not) are
listed in `represented_indexes`: they are already represented, so the wizard shows them and does not select them. Rows after that
day, and every row of a history of securities only, go to the usual duplicate search: a purchase and its leg that come back
identical are `likely` duplicates, both. A later account export that covers days of saved `no_account` rows gets the preview
warning `covers_no_account_rows`.

!!! info "Known limits"

    The cut is a date, not a match: a `no_account` row dated up to that day is listed even if no saved row matches it. A hole in the
    saved history (an earlier year loaded last, on a history that has the account only for later years) hides that year's rows too.

    The advice of `covers_no_account_rows` is to delete the broker's transactions and import all its files again together. Deleting
    only the `no_account` rows is not enough: the gap-fix correction saved after them sums up the cash of the days before it, and
    the start of the history (H0) moves forward, so the older period would be read as before the history.

### 🕰️ History and checkpoints

- `pre_checkpoint_policy` is `"import"`: the rows before the opening balance are positions (transfers) and cash that
  belong to the history, not cash to summarise, so a checkpoint absorbs nothing (`absorbed.count == 0`,
  `opening_cash == []`).
- On a first import `apply_history` sets H0 to the date of the oldest parsed transaction, but never later than the
  day after the opening checkpoint, so the opening checkpoint stays in the history even when the first row comes
  days after it.
- The tag of the plugin (`history_tag`) is `credit_agricole` in every version, so H0 is computed on the rows
  already saved with it, 1.x imports included.

The warnings of a parse are in **Italian** (the language of the export); the notices of a set (`describe_set`)
are in English and localised by the wizard.

### Evidence tables and their codes {: #ca-evidence-codes }

A table copied from the file keeps the file's column names and has no code. A table the plugin builds carries `title_code`
(and `header_codes` when it names its columns); the wizard translates them and falls back to the Italian text.

| `title_code` | Table | `header_codes` |
|---|---|---|
| `bank_balance` | the balance the bank states (checkpoints, verifications, `opening_balance_computed`) | `source`, `date`, `balance` |
| `securities`, `account` | the rows of one export in a notice (`name_mismatch`, `ca_no_account_neutral`, …) | none: the file's columns |
| `file_row` | the row a todo or a notice is about | none |
| `buy_row`, `sell_row`, `nominal_coupon` | the trade row and the coupon that gave its nominal | none |
| `transfer_rows`, `unknown_causale_rows` | rows of `ca_succession_transfer_in` and `ca_unknown_causale` | none |

A comment that the note's own code does not pick (the two tables of `ca_account_trade_bundled_amount` have different comments, and the
trade row has three variants) carries `comment_code`: `bundled_sell_net`, `bundled_buy_difference`, `bundled_buy_par` on the trade row,
`bundled_coupon` on the coupon.

The todos and notices that name a security (`ca_account_trade_sell_quantity_presumed`, `ca_account_trade_bundled_amount`,
`ca_account_trade_unresolved`, `derived_quantity`, `ca_account_maturity_unlinked`) carry `context.name`; the unresolved
trade also carries `context.candidates`, the names of the securities it could be, joined by `", "`.

---

## 🔔 Notices and todos {: #ca-notices-and-todos }

| Code | Channel | Severity | Raised when |
|---|---|---|---|
| `excluded_<reason>` | notice | warning (`info` for `not_yet_settled` and `superseded`) | rows left out of the set: one notice per reason, the rows as evidence (reasons in the [outcomes table](pairing_and_balances.md#outcomes)); `unknown_type` and `invalid` have their own codes below |
| `name_mismatch` | notice | warning | a pair whose two names are not compatible |
| `ca_securities_unknown_causale` | notice | warning | a securities causale is not in the table (reason `unknown_type`) |
| `ca_account_invalid_amount` | notice | warning | an account amount cannot be read (row skipped) |
| `rows_unreadable` | notice | warning | the row's currency code does not exist (row skipped): one notice for the securities rows, one for the account rows |
| `ca_succession_transfer_in` | notice | info | transfers from another dossier (one notice for all) |
| `ca_no_account_export` | notice | info | the set holds no account row at all (a securities export imported alone): the cash is the dossier's own, not compared with the bank (no `context`) |
| `ca_no_account_neutral` | notice | info | rows imported with no account export, each with its [neutral leg](#neutral-legs) (`context.count`, one notice for all, the securities rows as evidence) |
| `ca_account_maturity_unlinked` | notice | warning | an account maturity has no same-day coupon nominal |
| `ca_unknown_causale` | notice | info | tier-4 rows (one notice for all) |
| `ca_securities_empty` | notice | warning | the parse produced no transaction and no other notice |
| `derived_quantity` | todo on `quantity` | warning | a maturity nominal was derived from `Controvalore` / `Prezzo` |
| `ca_account_trade_unresolved` | todo on `asset_id` | blocker | every tier-2 row |
| `ca_account_trade_bundled_amount` | todo on `cash` | warning | every resolved account trade (`split_hint`) |
| `ca_account_trade_sell_quantity_presumed` | todo on `quantity` | warning | every resolved account sale |
| `ca_account_charge_unallocated` | todo on `asset_id` | warning | a securities charge names no ISIN and is not [linked](account_rows.md#linked-charges) to a sale |

`ca_securities_unknown_causale`, `ca_account_invalid_amount`, `rows_unreadable` and `ca_unknown_causale` carry `context.report_issue`,
so the wizard shows the link *open an issue on GitHub* under them: they are rows the importer does not know or
cannot read ([Rows left out](../architecture/parse_contract.md#brim-row-skips)).

The notices of the **set** (`describe_set`, English, localised by the wizard as
`importWizard.reportSet.warning.<code>`):

| Code | Raised when |
|---|---|
| `empty_member` | an export has no rows |
| `overlap_mismatch` | two downloads of one role contradict each other on a day ([several downloads](detection.md#rule-m)) |
| `opening_balance_computed` | the [opening is computed](pairing_and_balances.md#computed-opening) from the account rows (`context`: `date`, `amount`, `currency`, `statement_date`, `uncovered_from`, `uncovered_to`, `uncovered_days`) |
| `account_gap` | a [hole](pairing_and_balances.md#balances); `corrected` says whether a cash correction is proposed |
| `balance_chain_broken` | a `broken` interval or two statements of one day that disagree |
| `ambiguous` | rows that could not be paired with certainty (`context.rows`) |
| `no_counterpart` | rows with no matching row in the other export (`context.rows`) |
| `no_balance` | an account export is there and none states a balance (info) |

The `segments` of the set shape are the periods the securities exports cover; its `gaps` are the days of the
holes.
