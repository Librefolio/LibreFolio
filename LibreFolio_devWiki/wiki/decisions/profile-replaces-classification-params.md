---
title: "Description, countries and sectors move into the asset profile; classification_params goes"
category: decision
status: resolved
date: 2026-11-19
tags: [assets, profile, enrichers, migration, api, breaking-change, providers, release-1.4]
related:
  - entities/asset-profile-enrichers
  - decisions/profile-row-rules-one-datum-per-day
  - decisions/auto-populate-removal
  - decisions/provider-registry-decision
  - problems/asset-classification-wiped-by-partial-save
  - features/F-029
  - sources/projects-68-82-87-62-65-asset-profile-2026-12
---

# Decision: the profile owns description, countries and sectors

## Summary

Up to 1.3 an asset's description, its country split and its sector split lived in one JSON column,
`assets.classification_params`, with no history and no source. Project 68 (release 1.4) moved them into the asset
profile as three voices, `description`, `geography` and `sector`, and removed the column, its API fields and the
price providers' code that filled it. Since 19/11/2026:

- `POST`/`PATCH /api/v1/assets` refuse `classification_params` with 422 and take `profile`
  (`{"description": …, "geography": {…}, "sector": {…}}`); `GET /assets` no longer returns it, and
  `GET /assets/query` no longer returns `has_metadata`. Readers use `POST /api/v1/assets/profile/query`.
- «Ask Provider» (`fetch_asset_metadata`) gives the type, currency, name and identifiers only. The description and the
  splits come from the **enrichers**, the profile's own plugin family.
- The upgrade copies the old values into the profile, then drops the column.

## Context

- The developer wanted the profile to be the one place for descriptive data, each value with its source and its
  history (plan 68, §1). Keeping the old column beside the profile would have meant two writers for the same fact.
- The portfolio engine, the risk scope, the PAC and AI Export read countries and sectors **by date** from the profile
  (`read_steps`, with `carry_back`). A copy without dates would make the allocation history of the past wrong.

## Options considered

1. **Keep `classification_params` and add the profile beside it.** Rejected: two sources of truth, and the import
   wizard and «Ask Provider» kept writing the old one.
2. **One shared module per site, used by the price plugin and the enricher.** Rejected by the developer (round 29,
   12/11/2026): plugins never depend on each other; the shared part of a source is its library (a sub-repository,
   for example `esma-registers`). The plugin layout gate enforces it for every family (rule (d) of
   `test_plugin_layout_gate.py`).
3. **Move the three fields and let the price providers stop giving them** (chosen). A few helpers lived twice
   between lots C and D6 (Yahoo's sector table, Borsa Italiana's country and sector rules, justETF's country helper).
   D6 deleted the copies in the price plugins: each has one owner again.

## Decision

- **The split.** A price provider prices an asset and names it (type, currency, name, identifiers). An enricher reads
  its profile. The docstring of `fetch_asset_metadata` in `backend/app/services/assets/base.py` says it: «Never the
  description, the countries or the sectors». Yahoo Finance no longer reads `funds_data`, four calls fewer per fund
  (D6, `79b8c128b`, `cbc18c1ee`, `36e10de19`, `fa239c286`).
- **The upgrade copy** (step `asset_profile_legacy_copy` of `006_release_1_4_0_schema.py`, `c48bda389`):
  - `short_description`, `geographic_area` and `sector_area` become rows with `source = "legacy"` and no author.
  - `read_on` is the asset's **first day**: the earliest of the day of `created_at`, its first price and its first
    transaction (A4b, 17/11/2026, `5ce7b6153`). 1.3 held these values as true on every day; dating them on the day of
    the upgrade would empty every export or allocation window that ends before it. Imported prices and back-dated
    transactions often go back years before `created_at`.
  - A value 1.3 could not read (not JSON, not an object, a weight not a number, weights that do not sum to 1 within
    0.01) makes no row. Each skip is a warning of logger `alembic.runtime.migration`, and it is lost with the column.
    No clean-up of the user's data was attempted (the rule of user data errors).
- **The drop** (step `drop_classification_params`, D7b, `3089cb669`): a plain `ALTER TABLE assets DROP COLUMN`,
  after the copy. The downgrade adds the column back, last, and rebuilds it from the last row of each voice.
- **No enricher is configured by the upgrade** (rounds 17 and 21). The first read happens when the user opens
  «Asset enrichers» and recognition proposes sources ([[decisions/enricher-recognition-seeded-by-price-source]]).
- **«System» in the UI.** A `legacy` row shows as «System» in «Latest changes».

## Consequences

- The import wizard no longer writes names found in a file into a new asset's description; they stay among the
  generic identifiers.
- The «Provider Data Comparison» lost its classification section: it compares identifiers and details only.
- AI Export: `asset.identity` v2 no longer carries the classification; `asset.profile` carries it with dates (the
  breaking line of the CHANGELOG; see the AI Export pages).
- The Borsa Italiana bond maturity bug of the library (lane 62, a wrong year after 2068 and on English pages) had no
  data fix: the maturity lived only inside the description text, and the next enricher read rewrites it.
- **Trap met in D7b.** A SQLModel table model accepts an unknown keyword in silence: `Asset(classification_params=…)`
  builds an asset without the field and raises nothing (checked on today's code). Tests that built assets that way
  would have passed empty after the drop; they were found with `grep`, not by a red run.

## Source files

| Role | Path |
|------|------|
| The copy and the drop | `backend/alembic/versions/006_release_1_4_0_schema.py` |
| The voices `description`, `geography`, `sector` | `backend/app/services/assets/profile/catalogue.py` |
| The store, `LEGACY_SOURCE` | `backend/app/services/assets/profile/store.py` |
| The price provider contract (identity only) | `backend/app/services/assets/base.py` |
| The asset schemas (`profile`, 422 on the old field) | `backend/app/schemas/assets/assets.py` |
| Plugins never import each other | `backend/test_scripts/test_utilities/test_plugin_layout_gate.py` |
| The plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/68_assetProfile/plan-phase02AssetProfile.prompt.md` |
