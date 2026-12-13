---
title: "Investimental: an order filled in several parts was imported as its last part only, and its commission was lost"
category: problem
status: resolved
date: 2026-11-24
tags: [backend, brim, import, investimental, partial-fills, fee, order-log, release-1.4, project-66]
related:
  - concepts/brim-unknown-rows-listed-not-guessed
  - decisions/linked-charges-child-to-parent
  - features/F-013
  - sources/release14-broker-imports
---

# Problem: Investimental read only the last row of an order

## Symptom

An order filled in several parts came in with the quantity and amount of its **last** fill: on the repository's
sample, a sale of 210 shares was imported as 64, a buy of 263 as 189. No warning. And no Investimental trade ever
brought its commission.

## Root Cause

The Investimental export is an **order-update log**, not a list of executions. Each row is a state of the order
(`New`, `Chg`, `Fil`, the closing `Inactive`) and its `Volume`, `Value` and `Fee` describe what is **still open**,
not what was executed. The 1.x plugin grouped rows by `Order ID` and read the final row as if it were the trade. On an
order filled at once the two coincide, so the sample's single-fill orders looked right and hid the defect. The same
misreading lost the fee: on the row that closes an order the export writes `Fee` 0, and after an expiry the last row
holds the commission of the part **not** executed.

## Solution

**INV-1, plugin 1.2.0** (`c9abcb119`, 24/11/2026): the trade is the **sum of the fills**. Rows in time order, without
deleted or rejected requests; for each executed row (`Fil`, or `Last Trade ID` ≠ 0), against the row before:

- executed quantity = open `Volume` before − open `Volume` after (on the closing row, its own `Volume`);
- executed amount = `Value` before − `Value` after;
- one transaction per order, dated on the last fill; a fill that does not lower the open volume does not count.

Warnings, never silent corrections: quantity × price that does not give the amount («check this trade»), fills on
different days (named). **An order whose `New` row is not in the file** (the export starts with the order under way)
is **skipped** with the warning `investimental_order_start_missing`, giving what the file shows (date, side, symbol,
price, visible quantity and amount) and its rows, so the user enters it by hand.

Why skip rather than import the visible part: the lane first tried importing it with a blocking todo on the quantity,
live in the wizard. The Corrections step can fix a quantity but **not an amount**, and after «Apply» the row reached
the review as 263 shares for the amount of 199, with no trace left. The consultant chose to skip: a missing order is
noticed, a wrong amount on a row that looks right is not.

**INV-2, plugin 1.3.0** (`89641e047`, 24/11/2026): `Fee` is the commission still due on the open part, so a fill's
commission is the `Fee` of the row before minus its own (even when the row before is a `Chg`). The order's commission
is the sum over the fills that count for the quantity, and becomes **one FEE linked to the trade**. An expiry row's
`Fee` is not read. A sum of 0 (bonds, sales: the file writes 0) gives no FEE. A fill on which `Fee` rises breaks the
rule: that order gets no FEE and a warning. One warning per file, `investimental_fee_from_order_log`, lists the fees
read, because the order log's figure may differ slightly from the statement.

## Prevention

- Read what a column **means** before reading its value: «remaining» columns need differences, not the last row.
- A sample with only single-fill orders cannot prove an aggregation; the tests now build orders by hand in `tmp_path`
  (expiry after a partial fill, rejected request between two fills, fills on two days, a rising fee).
- Prefer leaving a row out with a precise warning over importing a part that looks complete
  ([[concepts/brim-unknown-rows-listed-not-guessed]]).

## Impact

- Wrong positions for any user with partially filled orders. The CHANGELOG (🐛 Fixed) asks to delete such a trade
  once and import again: the corrected trade has a different quantity and amount, so it is not a duplicate.
- Orders imported before keep their trade; importing again brings their fees as free rows, linked by hand from the
  selection.
- INV-2 reads the fee from the order log with one partially filled buy as evidence in the sample; the plugin stays
  🧪 Beta (synthetic sample, no user) and still in `ROW_SKIPS_PENDING`.

## Source files

| Role | Path |
|------|------|
| Plugin | `backend/app/services/brim_providers/broker_investimental/plugin.py` |
| Tests | `backend/test_scripts/test_external/test_brim_investimental.py` |
| Notice texts (four languages) | `frontend/src/lib/features/transactions/import/i18n/en.json` |
| Journal (not checked) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/66_feeLinking/lotti-testlist-20261123-FEE.md` («INV-1», «INV-2») |
