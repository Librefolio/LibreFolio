---
title: "A broker's new export goes into the same plugin; the old format stays only while the broker still produces it"
category: decision
status: resolved
date: 2026-11-24
tags: [backend, brim, import, trade-republic, xtb, xlsx, csv, excel, samples, breaking-change, release-1.4, lane-73, lane-83]
related:
  - decisions/brim-tax-refund-is-interest
  - decisions/brim-file-time-zone-unknown
  - decisions/brim-maturity-labels-by-data-origin
  - concepts/brim-unknown-rows-listed-not-guessed
  - decisions/linked-charges-child-to-parent
  - features/F-013
  - sources/release14-broker-imports
---

# Decision: new export, same plugin; old format kept only if the broker still makes it

## Context

Two brokers changed their export in 2026, and in both cases our plugin read a format that was **not** what the broker
gives today:

- **Trade Republic** has offered its own CSV, «Transaction export» (23 English columns), only since April 2026. Our
  1.1.0 plugin read an 8-column Dutch CSV (`Datum;Transactietype;Waarde (netto);…`). Lane 73 traced it (11/11/2026):
  the sample is byte-identical to Export-To-Ghostfolio's, and that file is the output of the community tool **pytr**
  in Dutch, not a Trade Republic export. Today's pytr writes 10 columns, which the exact 8-column header already
  refuses.
- **XTB** generates only an `.xlsx` «History report» (desktop and app, no format choice since 2026; XTB's own help
  page on CSV answers 404; issue #86). Our 1.x plugin read the old xStation 5 «Cash Operations» CSV, also from an
  Export-To-Ghostfolio sample.

## Options Considered

1. **A second plugin** per new format. The user would have to choose; the developer guide wants one plugin per
   broker that recognises its variants («One plugin, several export formats»).
2. **Same plugin, new module, old parser kept.** Nothing breaks for anyone.
3. **Same plugin, new module, old parser removed.** Simpler code; a breaking change for anyone holding old files.

## Decision

**Always the same plugin, with the new format in a module of its own**; whether the old parser stays depends on
whether the broker still produces that format.

- **Trade Republic 1.2.0** (lane 73, `27c456290`): option 2. `broker_traderepublic/_transactions_export.py` (a private
  `_*.py` helper, by the project's rule), `can_parse` accepts either format, `parse` dispatches. The Dutch parser
  stays, with the developer's comment above it: «built on an export found online, not reliable: no real export of
  this layout has ever been checked». Widening it to today's pytr was left out.
- **XTB 2.0.0** (lane 83, `888fd036b`, 24/11/2026): first option 2 was built (1.1.0, CSV and xlsx with a common row
  loop), then the developer turned it into option 3 the same day: «if XTB no longer exports a CSV, the CSV is not a
  standard» → the CSV reader, its currency note and its sample are removed; a **⚠️ Breaking changes** line in the
  CHANGELOG; transactions already imported from a CSV stay as they are. The old CSV labels stay in `TYPE_MAPPINGS` as
  candidates for workbook types not seen yet.

### How each new format is read

**Trade Republic «Transaction export».**
- Columns **by name**; the file is recognised by a required subset (`REQUIRED_COLUMNS`), never by the exact header —
  public sources show a variant ending with `value_date` instead of the four counterparty columns.
- **The Excel re-save**: a user who opens the file in Excel and saves it gets each line as **one quoted cell** with
  doubled inner quotes. A row of one cell holding the delimiter is read again with `csv.reader`; a hand split would
  break, because descriptions contain commas.
- `amount` is the gross (`shares × price`), `fee` and `tax` are separate, already signed: each non-zero column is
  one transaction (BUY/SELL + FEE + TAX), nothing is summed. Classification is on (category, type), not type alone.
- Rows of another account (`account_type` ≠ `DEFAULT`, e.g. a child's JUNIOR depot) are left out with an info note:
  export that account from its own login into a broker of its own (developer, 11/11/2026).

**XTB History report** (three sheets, each with a 4-line header, then its table):

| Sheet | Used for |
|---|---|
| *Cash Operations* | **The only source of transactions** (header row found by the columns `Type`, `Time`, `Amount`, `Comment`, never by position; the `Total` row skipped) |
| *Open Positions* | **The account currency** (its summary's `Currency` column is the only place that names it: missing or ambiguous → the file is refused, no default), and a check: if the quantity imported per ticker differs from the open `Volume`, an info note `xtb_positions_outside_period` says the report starts too late |
| *Closed Positions* | Never imported: it repeats the sales already in Cash Operations; reading it would count each sale twice |

- Every `Amount` is in the account currency, also for an ETF quoted in USD: the cash is **never** quantity × price,
  and the currency written in a dividend comment (`USD 0.66/ SHR`) is the per-share dividend's. The 1.x CSV took the
  first currency code of the comment, booking such a dividend in USD — a bug that left with the CSV.
- Transfers between the *My Trades* and *Investment Plans* sub-accounts are pairs +X / −X within 2 s: left out quietly;
  a half without its opposite is unknown.

### Samples

Neither user's file entered the repository. Trade Republic has a **synthetic** sample plus its Excel variant. XTB's
`xtb-export.xlsx` is an **anonymised derivative** of a real export, with the owner's consent, **rebuilt from scratch**
by a script kept in the journal (never load-modify-save: document properties may hold a name): new amounts, account
and ids, quantities recomputed, days kept, times shifted; the sample README states its provenance. The old XTB CSV
sample (copied from Export-To-Ghostfolio) was first replaced by a synthetic one, then removed with the CSV.

## Consequences

- Trade Republic left the beta in 1.2.0; XTB became 🔬 Alpha on 01/12/2026
  ([[decisions/brim-maturity-labels-by-data-origin]]).
- Lesson recorded by lane 73: a sample in our repository may come from a third-party tool, not from the broker. Before
  extending a plugin, check where its sample came from.
- The fee and tax legs of the Trade Republic export were linked to their booking later (1.3.0, `986ba64ab`, project
  66): see [[decisions/linked-charges-child-to-parent]].

## Source files

| Role | Path |
|------|------|
| Trade Republic plugin (dispatch, Dutch parser) | `backend/app/services/brim_providers/broker_traderepublic/plugin.py` |
| Trade Republic Transaction export | `backend/app/services/brim_providers/broker_traderepublic/_transactions_export.py` |
| Trade Republic samples | `backend/app/services/brim_providers/broker_traderepublic/sample_reports/traderepublic-transactions.csv`, `backend/app/services/brim_providers/broker_traderepublic/sample_reports/traderepublic-transactions-excel.csv` |
| XTB plugin | `backend/app/services/brim_providers/broker_xtb/plugin.py` |
| XTB workbook reader | `backend/app/services/brim_providers/broker_xtb/_workbook.py` |
| XTB sample and its provenance | `backend/app/services/brim_providers/broker_xtb/sample_reports/xtb-export.xlsx`, `backend/app/services/brim_providers/sample_reports/README.md` |
| Tests | `backend/test_scripts/test_external/test_brim_traderepublic.py`, `backend/test_scripts/test_external/test_brim_xtb.py` |
| Journal (not checked) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/73_tradeRepublic/analisi-TR.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/83_xtbExcel/analisi-XTB.md` |
