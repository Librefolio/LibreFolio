---
title: "An asset finds its enrichers by itself: recognition from known identifiers, seeded by the price source, then «Search online»"
category: decision
status: resolved
date: 2026-11-24
tags: [assets, enrichers, recognition, search, identifiers, ux, release-1.4]
related:
  - entities/asset-profile-enrichers
  - decisions/profile-replaces-classification-params
  - decisions/enricher-reads-realign-sync-and-join
  - problems/layout-read-before-a-late-list
  - sources/projects-68-82-87-62-65-asset-profile-2026-12
---

# Decision: use the data you have, search when it is missing, let the user edit

## Summary

The developer, after trying ESMA in the «Asset enrichers» window (23/11/2026): they had to type the identifier and pick
its type by hand, although the asset already had them. Project 82 turned those words into three rules, in this order:
**use the data you have → search when it is missing → let the user edit**. Since 24/11/2026:

- **Recognition** («Riconosci», `POST /api/v1/assets/enrichers/recognize`, a stream) runs when the enrichers window
  opens, also for an asset that already exists, with every known identifier and the asset's **price assignment** as a
  seed.
- **The proposal** enters the window's draft only while the user has not touched the list, and reaches the asset only
  with «Use these enrichers» and the asset's save.
- **«Search online»** sits at the top of the window: a name, an ISIN or a ticker asked of every enricher that covers
  the asset type and is not chosen yet (`GET /api/v1/assets/enrichers/search`, Server-Sent Events). Each result is a
  ready binding with a «+».

## Context

- The upgrade to 1.4 configures no enricher on any asset ([[decisions/profile-replaces-classification-params]]), so
  every migrated asset starts empty. Recognition ran only at creation and only with a whole ISIN.
- A Borsa Italiana fund is read by an internal fund code that only the price assignment holds (`codice_fondo`); a
  Yahoo quote needs the exchange suffix (`SWDA.MI`, not `SWDA`). Neither was in the asset's identifier columns.
- Migrated assets: one at a time from their window, no bulk action (developer, 24/11, «option A»). From 1.4 a new
  asset gets its enrichers at creation, in the asset window (which the import wizard opens too).

## Decision

### The cascade (`services/enrichers/recognize.py`, 68 B4)

- Every enricher covering the asset type is asked at once, in worker threads. Each one is asked with one accepted
  identifier at a time, the strongest first (ISIN and LEI before a ticker); after a clean «not found» with the next.
  An error stops that enricher: a site that refuses must not get one call per identifier.
- A «found» may name other identifiers. A **strong** one (ISIN, LEI) not known yet starts a new round on the enrichers
  not found yet. ESMA's issuer LEI is handed on this way. One already searched never starts anything again: that list
  is what stops the cascade, with no cap. A strong one that **differs** from the known one is a `conflict`: it is
  shown, adds nothing and starts nothing. A weak one (a ticker) is only reported.

### Seeds from the price assignment (82 ENR-2, `e6fd45347`)

- A source's price provider and its enricher share their code. A seed of that code is the enricher's first binding,
  with the parameters its `params_schema` declares (Borsa Italiana: `mic`, `platform`, `codice_fondo`).
- A seed's ticker goes **before** the asset's own (`SWDA.MI` before `SWDA`). A seed's ISIN that differs from the
  asset's is a `conflict`; an asset without an ISIN takes the seed's.

### What enters the proposal alone

- A found enricher enters by itself, in `default_order`, only while the user has not touched the list
  (`adoptProposal`, `entersAlone`). After a reorder, a 🗑 or a «+», new finds wait in «Not in the list» with the name
  the source uses. A code the user removed never comes back by itself.
- **A ticker-only find never enters alone**, unless the ticker is the seed's, the symbol the asset is priced by
  (`trustedTickers`). A ticker names different instruments on different exchanges, and Yahoo never returns an ISIN, so
  the conflict rule cannot catch a wrong quote. The row shows the name Yahoo found.
- **Default order** (`bindings.default_order`): the degree each plugin declares for the asset type, then the enricher
  of the price provider's code, then the order answers arrived, then the code alphabetically.

### Search online (82 ENR-3, ENR-3b)

- One pill per enricher that covers the type and is not chosen. A result's «+» puts its binding at the end of the
  chosen list. A result whose ISIN differs from one already chosen asks for confirmation.
- ESMA has no search: it answers only an ISIN, which the «Suggestions» offer from the asset with one touch
  (P-34, developer, 24/11). A FIRDS search by name was studied and left for later (ENR-3c, ENR-3d).
- Yahoo gained a search (equities, ETFs, mutual funds; a TICKER binding with the exchange suffix). A source that refuses
  for too many requests answers 429 `RATE_LIMITED` with `Retry-After` (60 s when it names none).
- Identifiers found by a search are proposed for the asset's **empty** columns only, never over a different value.
- Recognition, search and test of an enricher that shares its account's credits with its price provider (CoinGecko)
  count on that shared account (`admission.py`, 82 CG-C).

## Consequences

- The window has a status line for recognition (`recognitionLine`: running, found, none, refused, error,
  no identifiers) and shows the asset's price source as a chip.
- An enricher that accepts one identifier type shows it as a fixed badge, not a drop-down (ESMA: ISIN).
- Recognition costs one probe on the per-user probe limit per opening; closing and reopening with the same data does
  not ask again.

## Source files

| Role | Path |
|------|------|
| The cascade and the seeds | `backend/app/services/enrichers/recognize.py` |
| The search over the enrichers | `backend/app/services/enrichers/search.py` |
| Default order | `backend/app/services/enrichers/bindings.py` |
| Calls on a shared account | `backend/app/services/enrichers/admission.py` |
| ISIN and LEI shape checks | `backend/app/utils/asset/identifier_shape.py` |
| Routes (recognize, search, test) | `backend/app/api/v1/assets/enrichers.py` |
| Recognition in the page (`trustedTickers`, `proposal`) | `frontend/src/lib/features/assets/enrichers/enricherRecognition.svelte.ts` |
| The draft rules (`adoptProposal`, `recognitionLine`) | `frontend/src/lib/features/assets/enrichers/enrichersEditState.ts` |
| «Search online» | `frontend/src/lib/features/assets/enrichers/EnricherOnlineSearch.svelte` |
| The window | `frontend/src/lib/features/assets/enrichers/AssetEnrichersModal.svelte` |
| Analysis | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/82_enricherAttach/analisi-ENR.md` |
| Plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/82_enricherAttach/plan-phase02EnricherAttach.prompt.md` |
