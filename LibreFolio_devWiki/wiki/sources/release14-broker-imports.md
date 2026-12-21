---
title: "Release 1.4 — broker imports (BRIM plugins): Trade Republic, XTB, Revolut X, Deblock, Investimental, Directa, labels"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/73_tradeRepublic/
tags: [brim, import, trade-republic, xtb, revolut, deblock, investimental, directa, danske-bank, scalable, intesa, labels, release-1.4]
related:
  - decisions/brim-tax-refund-is-interest
  - decisions/brim-file-time-zone-unknown
  - decisions/brim-maturity-labels-by-data-origin
  - decisions/broker-new-export-same-plugin
  - concepts/brim-unknown-rows-listed-not-guessed
  - problems/investimental-only-last-fill-imported
  - problems/directa-withholding-read-as-dividend
  - decisions/linked-charges-child-to-parent
  - concepts/brim-texts-translated-by-code
  - features/F-013
---

# Source: the broker imports of release 1.4

## Summary

The broker-import work of release 1.4 is spread over several journal folders of `Release_2/Phase_1.4/`: lane 73
(`73_tradeRepublic/`, 11/11/2026: the new Trade Republic export and the «tax refund is interest» rule, applied to
Scalable too), lane 83 (`83_xtbExcel/analisi-XTB.md`, 24/11/2026: the XTB workbook, the CSV dropped, lot 83-B on
signs), lane 82 (Revolut X and Deblock for issue #90, the label review `82_enricherAttach/etichette-brim-20261201.md`,
01/12/2026), and project 66's import fixes (Directa «Rit.…», Investimental INV-1/INV-2, Danske Bank's commission
split, IMP-AMT). The lanes' checkpoint notes (`83-*`, `83B-*`, `82-RX`, `82-DB`, `82-LABELS`, `66-INV1`, `66-INV2`,
`66-P3`, `66-IMPAMT`) were read where the plans were short; `58_backendFixes/` and `81_testlistUx/` hold nothing on
imports, and the `88c-NOHIST`, `88d-DANSKE` and `88d-CA` notes are user-guide rewrites (present-tense wording, page
splits) with no change to the importers.

## Key Takeaways

- **A tax given back is INTEREST «Tax refund»**, never a DEPOSIT: money returned from the gain counts in the returns
  (developer, 11/11/2026; Trade Republic, Scalable, XTB) — [[decisions/brim-tax-refund-is-interest]].
- **Unknown rows are listed with the issue link, never guessed**: no «deposit or withdrawal by the sign», signs read
  and never flipped (XTB 83-B), a first version without a real file (Deblock) imports two types and lists the rest —
  [[concepts/brim-unknown-rows-listed-not-guessed]].
- **The day the broker writes is the day recorded; an unnamed time zone is never guessed** — Revolut X lists rows
  within two hours of midnight, Deblock applies its `Timezone` column, Trade Republic uses `date` over the UTC
  `datetime` — [[decisions/brim-file-time-zone-unknown]].
- **A new export goes into the same plugin**; the old one stays only while the broker still produces it: Trade
  Republic keeps the Dutch (pytr) parser, XTB 2.0.0 reads only the workbook (⚠️ breaking) —
  [[decisions/broker-new-export-same-plugin]].
- **Labels say where the data came from**: 🧪 no user, 🔬 one cooperating user, none = real exports; leaving the beta
  means adopting `RowSkips` — [[decisions/brim-maturity-labels-by-data-origin]].
- **Investimental** read an order-update log as if its last row were the trade —
  [[problems/investimental-only-last-fill-imported]].
- **Directa** «Rit.provento etf» matched «provento» before «rit.» in a substring map —
  [[problems/directa-withholding-read-as-dividend]].
- **Revolut X** (plugin 1.5.0, `ff8736a82`) is read by the Revolut importer's crypto branch: same columns, day-first
  24-hour dates (also the British «Sept»), «Staking reward» as a REWARD with no cash whose value is asked (the
  `reward_value` todo; «Fill from price history» proposes the day's close), Stake/Unstake left out with an info note
  (the coins stay the user's). The sample is synthetic, built on the structure the user posted in #90.
- **Danske Bank** gives only the sum paid; since 1.2.0 (`795df45cc`, project 66 P2c) the plugin splits the commission
  when quantity × price explains it (difference ≥ 0 and at most max(15 €, 1 % of the gross)), and otherwise asks in
  Corrections without proposing an amount. Its two notes are in four languages since `c96c354ad`. The linking side of
  this (and of Trade Republic, Scalable, Deblock, Directa fees) belongs to [[decisions/linked-charges-child-to-parent]].
- **Figures inside import notices are written by the wizard, not by the plugin** (project 66 IMP-AMT, 10/12/2026,
  `3286b9fe6`, `02871ab39`): a plugin sends plain numbers in the notice `context`; `resolveBrimNotice.ts` names which
  params are money, price or quantity (`BRIM_FIGURES`) and `utils/currency/messageFigures.ts` writes them as the rest of
  the app (currency symbol, flag and code, the user's separators, quantities without trailing zeros), masked under
  «Hide amounts». The lane counted 25 of 35 BRIM notice codes without an i18n key: those keep the plugin's text.

## Wiki Pages Updated

- [[decisions/brim-tax-refund-is-interest]] — new.
- [[concepts/brim-unknown-rows-listed-not-guessed]] — new.
- [[decisions/brim-file-time-zone-unknown]] — new.
- [[decisions/brim-maturity-labels-by-data-origin]] — new.
- [[decisions/broker-new-export-same-plugin]] — new.
- [[problems/investimental-only-last-fill-imported]] — new.
- [[problems/directa-withholding-read-as-dividend]] — new.

## Source files

| Role | Path |
|------|------|
| Trade Republic plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/73_tradeRepublic/plan-phase02TradeRepublic.prompt.md` |
| Trade Republic analysis | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/73_tradeRepublic/analisi-TR.md` |
| XTB analysis and execution | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/83_xtbExcel/analisi-XTB.md` |
| Label review | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/82_enricherAttach/etichette-brim-20261201.md` |
| Revolut X and Deblock request | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PENDING-JOBS-20261126.md` |
| Label answers | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/RECAP-autonomo-20261201.md` |
| Plugins | `backend/app/services/brim_providers/broker_traderepublic/_transactions_export.py`, `backend/app/services/brim_providers/broker_xtb/plugin.py`, `backend/app/services/brim_providers/broker_revolut/plugin.py`, `backend/app/services/brim_providers/broker_deblock/plugin.py`, `backend/app/services/brim_providers/broker_investimental/plugin.py`, `backend/app/services/brim_providers/broker_directa/plugin.py`, `backend/app/services/brim_providers/broker_danske_bank/plugin.py`, `backend/app/services/brim_providers/_scalable.py` |
| Notice figures | `frontend/src/lib/features/transactions/resolveBrimNotice.ts`, `frontend/src/lib/utils/currency/messageFigures.ts` |
| Plugin rules | `.claude/skills/brim-plugin/SKILL.md` |
