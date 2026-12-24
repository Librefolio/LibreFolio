---
title: "BRIM: a tax given back is INTEREST «Tax refund», never a DEPOSIT"
category: decision
status: resolved
date: 2026-11-11
tags: [backend, brim, import, tax, interest, scalable, trade-republic, xtb, release-1.4, lane-73, lane-83]
related:
  - concepts/brim-unknown-rows-listed-not-guessed
  - decisions/scalable-two-accounts-two-plugins
  - decisions/broker-new-export-same-plugin
  - decisions/linked-charges-child-to-parent
  - features/F-013
  - sources/release14-broker-imports
---

# Decision: a tax refund is interest

## Context

A TAX row must take cash out (rule 6 of the `brim-plugin` skill: FEE and TAX have cash < 0). Brokers also give tax
back: Trade Republic writes a **positive** `tax` on a trade or a `TAX_OPTIMIZATION` row, Scalable a negative tax on
a sale or a positive *Taxes* row, XTB a positive *Withholding tax*. Before 1.4 Scalable booked such a row as a
DEPOSIT «Tax refund», and XTB forced every TAX negative with `abs()`, so a refund became a tax paid.

The question came up on 11/11/2026 with the new Trade Republic export (lane 73, decision D2). The lane proposed a
DEPOSIT, following Scalable.

## Options Considered

1. **DEPOSIT «Tax refund»** (the Scalable precedent). The cash is right, but a deposit is **new capital**: it raises
   the money put in, so the returns read lower than they are.
2. **A positive TAX.** Breaks the sign rule of the type; every consumer of TAX assumes cash < 0.
3. **INTEREST «Tax refund»** — income, counted in the P&L.

## Decision

Option 3, as a **global BRIM rule** (the developer, 11/11/2026): the money comes back from the investment's gain, so
it belongs to the returns, not to the capital.

- The row becomes an INTEREST with quantity 0 and the amount as read, described `Tax refund: …`.
- When it gives back a **trade's** tax, it goes on the trade's asset; a refund of a cash *Taxes* row has no asset.
- The rows are listed in **one `info` notice per file** (a known choice, not an error, so no «open an issue» link),
  worded in the four languages: `traderepublic_tax_refund`, `scalable_tax_refund`, `xtb_tax_refund`, the same
  sentence in each plugin.
- **Only for what is imported from now on.** Rows already saved as DEPOSIT keep their type: no migration, no repair
  (the CHANGELOG says so for Scalable).

*2026-12-24, since 1.5:* a **fee** given back follows the same reasoning, but only when the file itself declares it. Avanza
writes a row «Återbetalning … avgift» with money coming in: it becomes an INTEREST `Fee refund: …`, with the info note
`fee_refunds_as_interest`. A positive fee with no such words is still an unknown row, as below.

Any other sign that does not fit its type is **not** turned into something else: a negative dividend, a positive fee,
a negative interest are unknown rows ([[concepts/brim-unknown-rows-listed-not-guessed]]). Only the tax refund has a
known meaning.

## Consequences

- Rule 6 of `.claude/skills/brim-plugin/SKILL.md` and the developer guide's section «A tax refund is interest»
  (`#tax-refund-interest`) state it for every future plugin.
- Trade Republic 1.2.0 (`27c456290`), Scalable and Scalable overnight 1.2.0 (`1f5214422`), XTB 2.1.0 (`472ce5b8e`,
  lot 83-B, 24/11/2026) apply it. Skill commit: `53ab6b90a`; the four-language rule for info notes: `33fe84540`.
- A user who imported Scalable refunds before 1.4 sees them as deposits; importing again does not change them.

## Source files

| Role | Path |
|------|------|
| Rule 6 (plugin authors) | `.claude/skills/brim-plugin/SKILL.md` |
| Developer guide section | `mkdocs_src/docs/developer/architecture/patterns/brim_plugin_guide/signs_and_pairs.md` |
| Trade Republic Transaction export | `backend/app/services/brim_providers/broker_traderepublic/_transactions_export.py` |
| Scalable shared module | `backend/app/services/brim_providers/_scalable.py` |
| XTB (`CASH_SIGN`, refund branch) | `backend/app/services/brim_providers/broker_xtb/plugin.py` |
| Avanza (`_is_fee_refund`) | `backend/app/services/brim_providers/broker_avanza/plugin.py` |
| Tests | `backend/test_scripts/test_external/test_brim_traderepublic.py`, `backend/test_scripts/test_external/test_brim_scalable.py`, `backend/test_scripts/test_external/test_brim_xtb.py` |
| Journal (not checked) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/73_tradeRepublic/plan-phase02TradeRepublic.prompt.md` (lot 4) |
