# 💶 Charges, demergers and notices

Commissions, linked taxes, demergers, and the notices the parse writes. Part of the
[Danske Bank Importer](index.md).

---

## 💶 The commission split {: #danske-commission-split }

The exports give one total per trade: the fee column (`Palkkio sis. Alv`) is always 0, and the
commission is inside `Summa`. The plugin splits it by itself when the file explains it
(`_trade_split`); dividends have none. The FEE row takes the description `Fee: <title> (<order type>)`; imports
before 1.2.1 wrote `Palkkio: …` and are not migrated.

- **Estimate** — gross = absolute quantity × `Kurssi`, rounded to the cent; charges = absolute
  amount − gross for a purchase, gross − absolute amount for a sale. The file explains the sum when
  0 ≤ charges ≤ max(15 €, gross ÷ 100) and the gross is above zero.
- **Explained, charges above zero** — the trade is booked at the gross, and the charges become a
  `FEE` of the same day, asset and currency, **linked** to the trade (`parent_ref`, through
  `_create_linked_charge`). Trade + fee is the sum the bank moved, so the cash, the truths and the
  gap-fix do not change. The info notice `danske_trade_charges_split` lists the split trades.
- **Explained, charges zero** — the trade is already its own figure: no fee, no todo.
- **Not explained** (the price is in another currency, or zero) — the trade keeps the whole sum and
  gets the `warning` todo `danske_trade_charges_included` on `cash` (`_charges_todo`), described
  below.

The todo `danske_trade_charges_included` carries `split_hint: "trade_charges"`, so the
**Corrections** step owns the row (`isCashSplitWarning`); `compare_nominal: false`; and `cash`,
`currency`, `row`, `split_suggestions` with their codes in the same order
(`split_suggestion_codes`: `price_currency_unknown`, `trade_confirmation`). The fee the user splits there is born
linked to the trade.
The suggestions say the price may be quoted in another currency, and point to the trade
confirmation in eBanking.

!!! example "A purchase whose sum the file explains"

    A purchase of 20 shares at a `Kurssi` of 50.00 has a `Summa` of −1,009.00 EUR. The gross is
    1,000.00, the charges 9.00, within max(15, 10): the plugin books a `BUY` of 1,000.00 EUR and a
    linked `FEE` of 9.00 EUR.

A set imported with plugin 1.1.x holds trades at the whole sum: see
[Sets imported with an earlier plugin version](detection_and_rows.md#danske-parse-output).

### 🔗 The tax of a withdrawal

A `TAX` row of the account (`vero osakesäästötililtä`) is linked to the `WITHDRAWAL`
(`nosto osakesäästötililtä`) of the same day when there is exactly one (`_link_cash_taxes`). The
link is made after every row is read, since the statement lists the newest first and the output
keeps its order. With none or several withdrawals the tax stays free. Service fees
(`palvelumaksut`) are account charges: never linked.

---

## ✂️ Demergers

`Jakautuminen, vanha` and `Jakautuminen, uusi` lines are never paired: booked, with the right
signs, they become cashless `ADJUSTMENT`s in any zone, dated on `Kauppapäivä` (equal to
`Arvopäivä` in the bank's exports) and tagged `demerger`.

- **New line** — blocker todo `demerger` on `cost_basis_override`: the file gives no acquisition
  cost. A demerger is tax-neutral in Finland, and the old cost is split among the new shares in the
  ratio the Tax Administration publishes. The bulk editor's **Save All** waits for it.
- **Old line** — warning todo `demerger_old_leg` on `quantity`: it removes the whole holding without
  moving its cost to the new lines, so invested capital does not drop by itself.

Neither todo enters the **Corrections** step: a cost-basis blocker belongs to the bulk editor, and
the old-line warning has no `split_hint`. The old line is also proof E2 of the holding
([Truth points → Positions](truth_points.md#danske-positions)).

---

## 🗣️ Notices {: #danske-notices }

The files are Finnish; the plugin's own words are **English**: notice and todo messages, evidence
titles and comments, split suggestions. The wizard words a note by its code and context when it has
the `importWizard.brimNotice.<code>` key; otherwise the English text is what the user reads.

Evidence tables are titled `Securities transactions` (custody columns) and `Cash transactions`
(cash columns), with the line numbers of the combined file. Their column names and cells stay as
in the files.

| Notice | Severity | Says |
|---|---|---|
| `excluded_<reason>` | warning | One per exclusion reason, with its rows: they are not imported. Every reason but `not_yet_settled` (an info note), `status` (its own row) and `reservation` (no notice). No `report_issue` |
| `excluded_status` | warning | The rows whose `Tila` the plugin does not know (`status`): not imported. `context.report_issue` is `true`: the wizard shows the link *open an issue on GitHub* under the message |
| `excluded_not_yet_settled` | info | Custody trades valued after the cash statement's last day: not imported this time, they come with the next import. Nothing is wrong |
| `deferred_rows` | info | Cash trades after the last custody day come with the next import |
| `name_mismatch` | warning | Paired trades whose names differ: check them |
| `proof_discarded` | info | Holdings the files could not prove reliably (`context.proofs`) |
| `balance_chain_broken` | warning | The statement's balances are only compared, never used for corrections |
| `deposit_assumed` | info | Credits read as deposits: check them |
| `danske_trade_charges_split` | info | The trades whose commission was split from the sum and linked to them ([the commission split](#danske-commission-split)) |

Two rules of the plugin guide's
[Import philosophy](../../../architecture/patterns/brim_plugin_guide/import_rules.md#import-philosophy-currency-rules)
shape this table:

- *Known rows quietly, unknown rows loudly* — `excluded_status` asks the user to open an issue if
  the rows are real movements, so that the plugin learns the case.
- *The operation date, and only settled rows* — a trade not settled yet is a note, not a warning.

A reservation (`reservation`, in `_SILENT_EXCLUSIONS`) gives no notice: the parse writes one
backend log line, `logger.info` with its `reason` and `count`. The rows keep their place in the
set's accounting: `excluded` lines of the combined file, counted in the summary's `reasons` and
labelled *reserved, not booked* (`importWizard.reportSet.reason.reservation`). `status` is the one
reason in `_REPORTED_EXCLUSIONS`, the only `excluded_<reason>` notice with `report_issue`.

The todo codes — `danske_trade_charges_included`, `demerger`, `demerger_old_leg` — are in the
contract suite's `KNOWN_REASON_CODES`. Some codes are written in English and localised by the
wizard:

- the set warnings of `describe_set` (`empty_member`, `mixed_accounts_in_file`, `overlap_mismatch`,
  `gap`, `balance_chain_broken`), through `importWizard.reportSet.warning.<code>`;
- the gap-fix todo `gap_fix_cost`, through `importWizard.reportSet.gapFix.todo.<code>`.
