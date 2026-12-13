---
title: "Release 1.4 — Risk (project 70) and Allocation (80, 86) completed, the mechanical lanes of waves A/B (57–64, 72), and the backup changes of lane 58"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/
tags: [risk, allocation, dashboard, fx, db, backup, refactor, i18n, e2e, release-1.4, project-70, project-80, project-86]
related:
  - decisions/risk-free-rate-one-per-reader
  - decisions/dashboard-risk-follows-applied-broker-filter
  - decisions/asset-list-risk-columns-one-request-per-asset
  - decisions/rates-scenario-from-profile-duration
  - decisions/utc-datetime-column-refuses-naive
  - decisions/fx-gap-exclude-and-warn-fx-issues
  - decisions/code-reorder-1-4-pure-moves
  - decisions/allocation-tab-layout-and-pointing
  - problems/store-getter-writes-state-in-derived
  - problems/secret-file-checked-then-reopened
  - problems/sticky-column-painted-over-by-positioned-cells
  - features/F-111
  - features/F-112
  - features/F-113
---

# Source: Risk and Allocation completed, and the mechanical lanes of 1.4

## Summary

Release 1.4 (`dev_release2`, CHANGELOG `[Unreleased]`) finished the Risk work of project 70 (RN-01…RN-25, approved
16/11/2026, closed 19/11) and the Allocation tab of projects 80 and 86, and ran the mechanical lanes of wave A (57 UX
fixes, 58 backend fixes, 59 E2E hygiene, 61 i18n audit) and wave B (63 backend reorder, 64 frontend reorder, 72 list
cross-compare): most of them on 10–12/11/2026, the i18n audit at the end of the release (09/12). Earlier filings already hold the risk thesis, F-111/F-113 history up to RN-20, the
two-cut histogram and the Allocation tab's design (see `log.md`, 16–24/11); this ingest adds the choices filed below and
the backup changes of lane 58 that are on `dev_release2` today. Lane 90 (backup) is still in progress and is not
documented here.

## Key Takeaways

- **One risk-free rate per reader**, in the browser, sent with each request as both the Sharpe rate and the threshold of
  Sortino, Omega and the semi-deviation; three rolling signals bound to it by `x-control` —
  [[decisions/risk-free-rate-one-per-reader]]. The first store wrote `$state` in a getter —
  [[problems/store-getter-writes-state-in-derived]].
- **The Dashboard's Risk follows the broker filter** at the owner's share, over the brokers of the report on screen
  (reverses R2/N of 07/10) — [[decisions/dashboard-risk-follows-applied-broker-filter]].
- **Risk columns in the asset list**: one `asset` request per row, because `asset_set` ties rows to a shared calendar —
  [[decisions/asset-list-risk-columns-one-request-per-asset]].
- **Rates up or down** on one bond from the profile's modified duration, `−D_mod × Δy` in
  `financial_math/bond_duration.py` — [[decisions/rates-scenario-from-profile-duration]].
- **Simulation** (already in [[features/F-111]], RN-16/16b/16c): estimated on all the holdings' common history, the
  path count falling to the largest power of two that fits (at least 1 024) instead of refusing. New since: «Days drawn
  from» (RSK-SIM1, 23/11, `0107410d6`, `47c8a7ab1`) — `SimulationParams.history_start`/`history_end`, `None` = all the
  common history; a start before the common history moves to its first day with the warning
  `simulation_history_start_moved`, not a 422 (the user cannot know the common start before running); the period
  chooses which days are drawn, never who takes part.
- **New measures (RN-14)** in `risk/metrics.py`: best day, best 30 days, largest rally, positive-day share, Omega (with
  the Sortino's «undefined» rule), semi-deviation (extracted from the Sortino, which stays identical), average depth
  below the peak (oracle riskfolio `ADD_Rel`, the compounded curve of the max drawdown — not `ADD_Abs`, a plan error),
  extreme days, mean up and down day, longest positive run. The four new warning codes do not degrade a result; the green
  tail's threshold is only in `historical_var` ([[decisions/histogram-grid-pinned-to-var-cut]]).
- **D-UTC**: timestamp columns read back aware UTC and refuse a naive datetime, with the same text on disk —
  [[decisions/utc-datetime-column-refuses-naive]].
- **CP-11**: a missing FX rate excludes and warns, never forward-fills; an old rate warns everywhere; missing rates
  leave `errors` as structured `fx_issues` (breaking) — [[decisions/fx-gap-exclude-and-warn-fx-issues]].
- **The reorder** (63, 64): pure moves proved by an OpenAPI dump, no re-exports, patches on the using module; X-R23 b/c
  stopped at reactive state — [[decisions/code-reorder-1-4-pure-moves]].
- **Allocation after the testlist** (86, ALLOC): two-level filters, Now/History side by side from a measured 672 px
  column, a double press finds the row, a solid sticky class column —
  [[decisions/allocation-tab-layout-and-pointing]], [[problems/sticky-column-painted-over-by-positioned-cells]].
- **Same-day income before purchases** (lane 80B, STK1-1, `f122de87d`): inside a day the engine now applies cash income
  (`income.CASH_INCOME_TYPES`) before purchases and other rows, so a dividend spent the same day counts as reinvested
  returns, as it did when the income came the day before; NAV, P&L and income do not change —
  [[problems/same-day-income-counted-as-new-capital]], [[concepts/3-pool-cash-model]].
- **Backup, lane 58**: the backup CLI reads `--password-file` and `--instance-key-file` on one open —
  [[problems/secret-file-checked-then-reopened]]; on a blocked instance the administrator can list the kept backups
  (FB-24: `list_instance_backups` joins `ALLOWED_WHEN_BLOCKED` and the admin-only set, `ed658bf9c`; the storage figures
  stay 423, a statistic is no way out for the data; the block page shows `BackupList` with `allowRestore={false}`).
- **Smaller lane-58 lots**: an uploaded `.json` lost its data to its own metadata sidecar written on the same path — the
  data file is now `{id}.json.dat`, one leaf decides the suffix (`utils/runtime/upload_names.py::stored_suffix`,
  `8e3c5f627`); three functions that merged day spans became one, `merged_spans(…, skip_reversed=)` (cut in `series_steps`, today in
  the leaf `utils/day_spans.py`), proved against an oracle on 400 random inputs (`50b9be4fa`, `99109c746`); lot 8 (populate once for all `front-utility`
  invocations) was **withdrawn**: shared state left by earlier invocations broke five specs, so the 14 minutes saved were
  not worth it.
- **Lane 59 (E2E hygiene)**: specs moved to throw-away accounts and their own brokers (`e2e/fixtures/onboarding-accounts.ts`),
  no pick by position; test runs get a per-lane `TMPDIR` outside the RAM-backed `/tmp` (WT-T1).
- **Lane 72**: list cards in Rolling Return compare across types (an asset card charts FX pairs, an FX card charts assets),
  one request per round for all cards; the FX list draws every saved asset, as the pair's detail page does (developer,
  12/11).
- **Lane 61 (i18n)**: no new glossary was approved in 1.4 (the term glossary of the translation pipeline dates from
  10/2026). The end-of-release audit F-1 (09/12) found every key present in the four languages; it removed the dead
  keys, fixed the four keys the code read but the catalogue lacked, and found about 80 hard-coded English texts, fixed
  across lots, about half with existing keys. It took two lexicon decisions: Italian `brokers.gainLoss`
  «Utile/Perdita», and `transactions.bulk.context.status` «Sola lettura» (FR «Lecture seule», ES «Solo lectura»). An
  audit false positive (a key built by a ternary between two constants) was fixed by writing both literal keys, not by
  an audit exception. The AI Export prompt templates are text for the model, not UI, and stay out of the audit.

## Wiki Pages Updated
- [[decisions/risk-free-rate-one-per-reader]] — new.
- [[decisions/dashboard-risk-follows-applied-broker-filter]] — new.
- [[decisions/asset-list-risk-columns-one-request-per-asset]] — new.
- [[decisions/rates-scenario-from-profile-duration]] — new.
- [[decisions/utc-datetime-column-refuses-naive]] — new.
- [[decisions/fx-gap-exclude-and-warn-fx-issues]] — new.
- [[decisions/code-reorder-1-4-pure-moves]] — new.
- [[decisions/allocation-tab-layout-and-pointing]] — new.
- [[problems/store-getter-writes-state-in-derived]] — new.
- [[problems/secret-file-checked-then-reopened]] — new.
- [[problems/sticky-column-painted-over-by-positioned-cells]] — new.

## Source files

| Role | Path |
|------|------|
| Risk plan (RN-01…RN-25, progress) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/70_riskNext/plan-phase02RiskNext.prompt.md` |
| The developer's answers (Q9, Q9 bis, Q19) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/70_riskNext/domande-RISK.md` |
| Consultant's pending fixes | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/70_riskNext/notes/70-consultant-pending-fixes.md` |
| Allocation UX plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/86_allocationUx/plan-phase02AllocationUx.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/86_allocationUx/analisi-filtro-per-tipo.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/86_allocationUx/notes/analisi-split-icone.md` |
| Allocation frontend state (ALF backlog) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/80_allocationFilters/stato-80F.md` |
| Backend fixes (D-UTC, FB-24, H-47) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/58_backendFixes/plan-phase02BackendFixes.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/58_backendFixes/notes/ANALISI-D-UTC-FB-24.md` |
| Backend reorder and CP-11 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/63_backendReorder/plan-phase02BackendReorder.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/63_backendReorder/analisi-CP11-buchi-di-cambio-20261111.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/63_backendReorder/analisi-utils-20261111.md` |
| Frontend reorder | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/64_frontendReorder/plan-phase02FrontendReorder.prompt.md` |
| E2E hygiene, UX fixes, list cross-compare | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/59_e2eHygiene/plan-phase02E2eHygiene.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/57_uxFixes/plan-phase02UxFixes.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/72_listCrossCompare/plan-phase02ListCrossCompare.prompt.md` |
| i18n audit | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/61_i18nAudit/F1-audit-20261209.md` |
| Simulation period | `backend/app/services/risk/simulation_window.py` |
| New measures | `backend/app/services/risk/metrics.py` |
| Same-day income order | `backend/app/services/financial_math/portfolio/daily_state.py` |
| Routes allowed on a blocked instance | `backend/app/api/v1/instance_block.py` |
| Kept backups on the block page | `frontend/src/lib/features/instance/components/InstanceBlockedPage.svelte` |
| Upload suffix | `backend/app/utils/runtime/upload_names.py` |
| Merged day spans | `backend/app/utils/day_spans.py` |
| List cross-type comparisons | `frontend/src/lib/features/signals/crossTypeCalendar.ts` |
