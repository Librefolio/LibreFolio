---
title: "Projects 68, 82, 87, 62 and 65 — the asset profile, its enrichers, and editing several assets at once (release 1.4)"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/68_assetProfile/
tags: [assets, profile, enrichers, bulk-edit, esma, borsa-italiana, coingecko, release-1.4, project-68, project-82, project-87, project-65]
related:
  - entities/asset-profile-enrichers
  - decisions/profile-replaces-classification-params
  - decisions/profile-row-rules-one-datum-per-day
  - decisions/enricher-reads-realign-sync-and-join
  - decisions/enricher-recognition-seeded-by-price-source
  - decisions/asset-patch-all-or-nothing-with-validate
  - problems/read-join-green-by-chance-across-workers
  - problems/layout-read-before-a-late-list
  - domains/assets
---

# Source: the asset profile and bulk asset edit, projects 68, 82, 87, 62, 65

## Summary

Five folders of `Release_2/Phase_1.4/` in the developer journal, one subject: what an asset **is**, beside what it is
worth.

- **68 `68_assetProfile/`** (issues #50, #51, #52) designed the profile in 41 rounds with the developer, approved
  16/11/2026, and built it in six waves: A store and catalogue, B the enricher family, C four enrichers (justETF, Borsa
  Italiana, Yahoo Finance, ESMA), D the readers by date range and the removal of `classification_params`, E the
  interface, F docs. The portfolio's average TER (#51) was **discarded**, not postponed («what matters is the last
  TER»); each ETF's TER is in, with its history.
- **82 `82_enricherAttach/`** (24/11–04/12) made an asset find its enrichers by itself, added «Search online», CoinGecko
  as an enricher, and a few lots outside the plan (Borsa Italiana market cap, EuroTLX bonds, the enricher list with
  links on the Profile tab).
- **87 `87_assetProfileUx/`** (25/11–04/12) polished the Profile tab after the developer's tests: «Before»/«After» in the
  history, map charts of countries and sectors, «Realign», the read join, one datum per day.
- **62 `62_borsaItaliana/`** (10/11) moved to `borsaItaliana-scraping` 0.3.5, which fixed bond maturities after 2068 and
  on English pages, and listed the library's new fields for 68.
- **65 `65_assetBulkEdit/`** (12–16/11) added «Edit selected» and turned `PATCH /assets` all or nothing.

## Key Takeaways

- The profile owns description, countries and sectors; price providers name an asset, enrichers describe it; the 1.4
  upgrade carries the old values with their «since» on the asset's first day —
  [[decisions/profile-replaces-classification-params]].
- A row is written only for a change, once per day per source; freshness of volatile figures comes from the last
  confirmation in the enrichers' `state`, 30 days — [[decisions/profile-row-rules-one-datum-per-day]].
- Realign, the Assets page Sync, the weekly job and the read after a save share a one-hour cache and join reads in
  flight, per process — [[decisions/enricher-reads-realign-sync-and-join]],
  [[problems/read-join-green-by-chance-across-workers]].
- Recognition uses the identifiers the asset has and its price assignment as a seed; a ticker alone never enters by
  itself — [[decisions/enricher-recognition-seeded-by-price-source]].
- `PATCH /assets` is all or nothing with `POST /assets/validate`; INDEX with transactions is refused on every path; a
  family change warns — [[decisions/asset-patch-all-or-nothing-with-validate]].
- **Identity voices are neutral to any country's tax rules** (68 ↔ project 67, 10/11): `legal_form` (share, bond,
  UCITS fund, non-UCITS fund, ETC/ETN, certificate, derivative, crypto, other), `issuer_type` (sovereign,
  supranational, corporate, vehicle) and `issuer_country`. No national tax class is stored on an asset
  (`tax_class_it` was dropped); a country's rules derive the class from these facts elsewhere.
- **The enrichers delivered** (code, 10/12/2026): `justetf`, `borsa_italiana`, `yahoo_finance`, `esma`, `coingecko`,
  and `mockenrich` for tests.
  - **ESMA** reads FIRDS by ISIN through the new LGPL library `esma-registers`: the issuer's LEI, the legal form and,
    from the CFI code, a bond's interest type and guarantee or a fund's distribution policy; a bond's maturity, and
    its coupon **only for a fixed rate** (for BTP Italia and BTP Valore the register's «fixed rate» is one period's
    coupon). Degree 30: it fills what the other sources leave empty. No page per instrument.
  - **Borsa Italiana** (lane 83 BI-PROF, 24/11) reads a share's «Profilo Società» page: description, country, website,
    revenue and net income of the last fiscal year, each figure dated by the fiscal year's end (`period:
    fiscal_year`, shown as «(fiscal year 2025)»). An unknown unit writes no figure. The market cap comes from the
    «dati completi» page (82 BI-LIB, `38fe049b2`).
  - **CoinGecko** is also an enricher, crypto only (82 CG, 25/11): description, website, launch day, market cap in a
    chosen currency, and its categories as one text voice `crypto_categories` in a «The coin» group. It shares the
    price provider's API key and call account (`services/coingecko/`, a core package because a plugin settings group
    importing the SDK made an import cycle). Its price side belongs to the FX and price sources group of this ingest.

## What stayed open (from the closings of 82 and 87, 04/12/2026)

- ENR-3d: searching FIRDS by name, studied in ENR-3c, «not now» (P-34).
- Historical currencies such as BGN cannot be entered (pycountry dropped them); paused by the coordinator.
- A Gantt of the profile's versions replacing the «data as of» chooser, in `TODO_FUTURI.md` for 1.5.
- «Correct a historical datum» of the profile, and the PAC's country colours, in `ATTIVITA_INIZIO_1.5.md`.
- No gate checks that nothing grows above a window after `data-busy=false` (the pattern of 87's train-15 triage).

## Wiki Pages Updated

- [[decisions/profile-replaces-classification-params]] — new.
- [[decisions/profile-row-rules-one-datum-per-day]] — new.
- [[decisions/enricher-reads-realign-sync-and-join]] — new.
- [[decisions/enricher-recognition-seeded-by-price-source]] — new.
- [[decisions/asset-patch-all-or-nothing-with-validate]] — new.
- [[problems/read-join-green-by-chance-across-workers]] — new.
- [[entities/asset-profile-enrichers]] and [[domains/assets]] — edits proposed to the historian.

## Source files

| Role | Path |
|------|------|
| 68 plan, with «Avanzamento» | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/68_assetProfile/plan-phase02AssetProfile.prompt.md` |
| 68 checkpoint of the approved plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/68_assetProfile/PROF-CHECKPOINT-READY.md` |
| 68 summary for the developer | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/68_assetProfile/riepilogo-PROF.md` |
| 82 analysis and plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/82_enricherAttach/plan-phase02EnricherAttach.prompt.md` |
| 87 plan and closing | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/87_assetProfileUx/plan-phase02AssetProfileUx.prompt.md` |
| 62 plan and note for 68 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/62_borsaItaliana/plan-phase02BorsaItaliana.prompt.md` |
| 65 plan, questions, UX plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/65_assetBulkEdit/plan-phase02AssetBulkEdit.prompt.md` |
| Enricher plugins | `backend/app/services/enricher_providers/` |
| Enricher core | `backend/app/services/enrichers/` |
| Profile catalogue, store, freshness | `backend/app/services/assets/profile/` |
| Shared CoinGecko client | `backend/app/services/coingecko/` |
| Developer guide of an enricher | `mkdocs_src/docs/developer/architecture/patterns/enricher_plugin_guide/index.md` |
