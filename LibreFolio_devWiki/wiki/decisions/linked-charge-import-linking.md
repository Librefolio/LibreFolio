---
title: "Imports link a charge only to one certain parent, and never touch saved rows"
category: decision
status: resolved
date: 2026-11-21
tags: [brim, import, fee, tax, linked-charges, reimport, duplicates, issue-25, issue-26]
related: [decisions/linked-charges-child-to-parent, decisions/import-row-split-legs-sum-to-the-row, decisions/brim-fake-asset-id, entities/import-wizard-modal, sources/project66-linked-charges-2026-11, sources/release15-imports-and-transactions]
---

# Decision: an importer links a charge to one certain parent; reimport never links

## Context

Once a FEE or TAX can point at its parent ([[decisions/linked-charges-child-to-parent]]), the broker importers
(BRIM plugins) can fill the link. A census of all plugins on 16/11/2026 found three shapes: the charge on the **same
row** as its operation (a commission column), the charge on **its own row** with a key that names the operation (an
order id, a date and ISIN), and own rows with no key at all. It also found plugins that broke «every row is only
itself»: an operation amount that already includes the fee, or a fee never emitted.

## Options considered

**Where to link** (developer, 16/11, wider than the consultant's proposal):

- stable plugins: wherever the file makes it derivable, from the same row **or** by matching two rows;
- beta and alpha plugins: only where the link is clear, columns of the same export;
- no half measures in the project; the rules go into the `brim-plugin` skill and the plugin author's guide.

**Plugins whose amount changes once each row is only itself** (D10b):

1. **A (chosen for beta plugins, developer 16/11):** correct the amount, and tell users in the CHANGELOG to delete
   those transactions once and import the file again.
2. B: A plus a duplicate rule «parent + linked charges sum to a saved row» — rejected: costly, and it would not cover
   a type change.
3. C: link only, keep wrong amounts — rejected: a double count stays double even when linked.

For Danske Bank (stable since 16/11) the developer chose the automatic split over the optional one: the commission is
split out of a trade when quantity × price explains the sum. The cost of P4b (eToro), P5 (the seven beta plugins
whose amount changes) and P6 (generic CSV) was deferred to 1.5 by the developer on 02/12.

## Decision

**One certain parent or none.** A plugin links only when the parent is unique:

- same row: the operation the plugin just created (`_create_charge_of`, which falls back to a free charge when the
  parent was refused);
- own rows: after the whole file is read, exactly one candidate (`_link_existing_charge`). Degiro: the one BUY/SELL of
  the `Order Id`, never the order's FX leg; a dividend tax → the one DIVIDEND of its day and ISIN, the time used only
  to choose among several. Directa: the one trade of the `Riferimento ordine`; a withholding without reference → the
  one DIVIDEND or INTEREST of its day and ISIN. Zero or several candidates → the charge stays free: **never an error,
  never a notice**.

**The service's rules, not a copy.** `_charge_link_check` calls `charge_link_issue` of `services/transactions/charges.py`
on the incoming rows. A refused link (an ADJUSTMENT parent, a TAX on a FEE, a leg of a pair, another asset) gives a
free charge with the plugin's own values (D10: the parent's type comes from the file, so it is never the user's
error).

**The asset is filled only when missing** (consultant, 20/11, reversing the first text of P1a, where a linked charge took
the parent's broker and asset). An asset the plugin passed is never changed, so a charge on another asset is not linked.
Reason: overwriting it would change rows that earlier versions saved, and the reimport would stop recognising them.

**Names, not ids.** The plugin names the parent `ref` (`_ensure_ref`: `r<n>`, unique in one output) and the charge
`parent_ref`; the backend resolves them after inserting, as it does for `link_uuid`. The ids cannot be pre-resolved
like fake asset ids ([[decisions/brim-fake-asset-id]]): a transaction id is born inside the commit.

**The wizard renews the names at every hand-over** (`importChargeNames.ts`), keyed by file + name like pairs. A name
whose other end is not handed over is dropped, so a charge whose parent is unticked or skipped as a duplicate arrives
as a row of its own. The legs of the wizard's own split are born linked to the trade (`splitLegRows`). In the bulk
editor `linkImportedCharges` turns names into links **charge by charge**, with the same rule as «Link»
(`bulkLinkSelection`): one charge on another asset stays free without taking the link from its siblings. Imported
groups start closed; an imported charge does not follow its parent (no `followsParent`).

**Reimport.** The duplicate check compares broker, type, date, quantity, amount (within a tolerance) and currency,
and the asset only when resolved (`services/brim/duplicates.py`). The link is not in the key, so a plugin that only
adds links still recognises every old row — and **never links rows already saved**. Where the amount changes (Danske
Bank trades, the beta corrections) the old rows are not recognised: a ⚠️ Breaking changes line tells the user to delete
them once and import again, and the plugin version goes up.

## Consequences

- The plugins named in the CHANGELOG line «From the broker imports» link today; account fees, tax refunds (recorded
  as INTEREST, not a charge) and Trade Republic's tax optimisation stay free by design.
- Test helpers in `backend/test_scripts/brim_charge_links.py`: the structural check on every plugin,
  `assert_expected_charge_links` (each plugin test declares the expected links), `assert_reimport_adds_nothing` over
  the rows of the previous plugin version (snapshots taken before the code), and `reimport_report` for the plugins
  whose amounts change.
- Danske Bank: the split bound is `max(15 €, 1 % of the gross)`; outside it the warning stays, with no proposed
  amount (at price 0 it used to propose the whole sum as commission). A foreign price close to parity can be split by
  mistake: an info notice lists the split trades. A withdrawal with a linked tax cannot be merged into a cash transfer
  (rule 6); the user guide's Danske limits say so (D1c, `d657ec2f5`).
- Directa: the type map tried «provento» before «rit.», so «Rit.provento etf» (the withholding on an income) was
  imported as a positive DIVIDEND; the map now tries «rit.» first and the row is a TAX. A comment claimed the right
  order while the code had the wrong one. Old rows: CHANGELOG line only, by the developer's choice.
- Known limit written in the user guides (D1c): bitvavo, coinbase and schwab still count a fee twice until P5.
  *2026-12-24: no longer, see below.*

## Since 1.5: the deferred plugins

The three pieces put off on 02/12 are built, with the rules above unchanged.

- **The seven beta importers whose amount was wrong.** Bitvavo, Coinbase and Schwab had the fee in the operation *and*
  in a row of its own, so it was counted twice. Avanza, Swissquote, BUX and Freetrade had it only inside the amount: the
  cash was right, the fee invisible. Now each is a row of its own, linked. The split is accepted only when the file
  proves it (`charge_adds_up`, `cash_without_charge`): the two rows must sum to the figure the file prints.
- **eToro.** Charges and operation share the `Position ID`, so an overnight fee and the stamp duty go to the buy of
  their position, and a withdrawal fee to its withdrawal. Amounts did not change.
- **Generic CSV.** The user can say it: `fee` and `tax` columns on the operation's row, or a row of its own with
  `parent_ref` pointing at another row's `ref`. A file that already had a `fee` column is now read, hence a line under
  Breaking changes.
- **Rewards.** A reward can be a parent since 1.5 ([[decisions/linked-charges-child-to-parent]]): Coinbase links the fee
  of the reward's row, Trade Republic the tax «Staking Reward for…» to the reward of that day.

As before, rows already saved are not touched: the CHANGELOG says for which brokers to delete and import again.

## Links

- [[decisions/linked-charges-child-to-parent]] (§6, «reimport never links saved rows»)
- [[decisions/import-row-split-legs-sum-to-the-row]] — the wizard's split, whose legs are now born linked
- [[entities/import-wizard-modal]]
- [[sources/project66-linked-charges-2026-11]]
- Commits: `414cd1a3d` (P1a helper), `95de190e5` + `d41acf091` (P1b names and bulk links)

## Source files

| Role | Path |
|------|------|
| Plugin helpers | `backend/app/services/brim/brim_provider.py` |
| Duplicate key | `backend/app/services/brim/duplicates.py` |
| Degiro matcher | `backend/app/services/brim_providers/broker_degiro/plugin.py` |
| Directa matcher | `backend/app/services/brim_providers/broker_directa/plugin.py` |
| Danske Bank split | `backend/app/services/brim_providers/broker_danske_bank/_parse.py` |
| Wizard names and split legs | `frontend/src/lib/features/transactions/import/importChargeNames.ts` |
| Bulk links (`linkImportedCharges`) | `frontend/src/lib/features/transactions/bulk/TransactionBulkModal.svelte` |
| Test helpers | `backend/test_scripts/brim_charge_links.py` |
| Plugin author rules | `.claude/skills/brim-plugin/SKILL.md` |
| Developer manual | `mkdocs_src/docs/developer/backend/brim/architecture/parse_contract.md` |
