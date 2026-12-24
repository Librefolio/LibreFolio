---
title: "Broker operating profile: one JSON column behind one strict Pydantic class — order unit and step, fees per currency, conversion mode, tax regime; the planner copies it and «Save to the broker» merges back"
category: decision
status: resolved
date: 2026-11-14
tags: [backend, frontend, brokers, db, pac-allocator, rebalancer, planner, fees, fx, tax, api, release-1.4, project-67]
related:
  - features/F-107
  - features/F-108
  - decisions/pac-draft-copies-from-owned-data
  - decisions/pac-fx-one-rate-map-direct-conversions
  - decisions/pac-on-the-common-planner-engine
  - sources/project67-rebalancer-ingest-2026-12
---

# Decision: the broker's operating profile

## Context

Until 1.3 a user re-entered a Broker's order mode, fees and conversion mode at every PAC plan, in the planner's «Broker»
step. The Rebalancer needs the same facts plus the sale side and the tax regime. Project 67's block P (P1–P3, 13–14/11/2026)
made them **data of the account**.

## Options Considered

- **Storage**: new columns per field, or one JSON document. The developer, 10/11: «una nuova colonna json associata a una
  classe pydantic per evitare che nel tempo le colonne aumentano indefinitamente». The column is a nullable `TEXT`
  (D1 (a)), the precedent being `user_settings.ui_preferences`.
- **Shapes of modes and fees**: import the planner request's classes (D2 (a): they would enter the brokers' OpenAPI,
  where the client generator cannot read their bare-`const` discriminators), or write the **same JSON form** as classes of
  the profile module (D2 (c), chosen) with a test holding the two forms equal both ways.
- **Saving back from a plan**: rewrite the whole profile with the scenario's currencies (loses the others), or re-read and
  merge (D18, chosen).

## Decision

**The document** (`schemas/broker_profile.py`, `695d2f53a`; column in the single 1.4 migration, `863f7d4d2`):

- `BrokerOperatingProfile`, version 1, refuses undeclared keys at every level. A new optional field keeps version 1; a
  change of shape or meaning is a new version that the reader converts (D15). A test pins the schema's fingerprint.
- **One row per currency** (M21): the order mode — whole quantities with a step, or an amount with a step — and at most
  one fee per side, each with a fixed part, a rate, a minimum and a cap. Every amount of a row is in its currency.
- **Per Broker**: `conversion_mode` — `automatic`, «The Broker converts when you buy», the default since TL-6 (the
  developer, 23/11: «per tutti, prima di essere specificato»; it was `manual`, «You convert before buying»); and
  `tax_regime`, `administered` or `declarative`. An absent regime reads `declarative` in one place only,
  `effective_tax_regime` (M6, M18): there is no «not said».
- **Read tolerantly, written canonically**: `stored_operating_profile` never raises (an unreadable text is «no profile»,
  and stays in the database untouched); `operating_profile_text` writes the canonical text, every key included, under a
  16 KiB cap (D6). No transfer cost field: transfers between Brokers are free and instant (N3).

**The API** (`e6e1e095f`): `GET /brokers` and `GET /brokers/{id}` carry `operating_profile` (anyone with access to the
account reads it, VIEWER included: it holds no personal data); `PATCH` replaces it whole, `null` clears it, an absent key
keeps it (D5); writing needs EDITOR or OWNER.

**Into the plan** (`74a583489`, planner source `1.1.0`): each owned Broker carries `operating_profile_status` and the
profile; the planner draft **copies** its modes, editable in the scenario. The engine never reads the profile: the plan's
request carries everything ([[decisions/pac-draft-copies-from-owned-data]]). One panel, `BrokerOperatingProfileBox`,
serves «Edit Broker» and the planner's Broker editor (M10).

**«Save to the broker»** (renamed from «Save to the broker profile» on 16/11, `planner/brokerProfileSave.ts`): re-reads the
Broker, merges **only the scenario's currencies and the conversion mode**, lists what changes currency by currency, and
writes `operating_profile` alone after the user confirms the list (N4). The other currencies and the tax regime stay.
The planner shows the purchase side only: a stored sale fee «same as the purchase» follows the new purchase fee, any
other stored sale fee is kept, a new currency starts with «same as the purchase» — «nothing hidden changes»
(`decisioni-REB.md` §13). When sales arrive (F3b) the window will show both sides and save exactly what it shows.

**A conversion the Broker makes at each purchase** (`automatic`) has no step number: it happens when a purchase spends
that currency on that Broker (`plan_sequence.py`). The engine counts it **once per Broker and currency pair** — two buy
routes on the same pair share one FX decision (`reachability.fx_decision_specs`) — while the Broker may round each order
separately. The result says so (`AutomaticConversionNote`, `9c5476ca9`): a few cents per order may differ.

## Consequences

- Fees and modes are entered once per Broker; a plan can still differ from the account without changing it.
- Changing the default of `conversion_mode` needed no new version only because every saved text writes the key: a
  profile never saved reads the new default.
- Sale fees and the tax regime are stored and shown in «Edit Broker». In 1.4 they entered no plan; since 1.5 the
  Rebalancer's «Invest and sell» uses both ([[decisions/rebalancer-invest-and-sell-taxes-in-the-plan]]).
- No profile at Broker creation (D7); no clean-up of stored profiles.

## Source files

| Role | Path |
|------|------|
| Document, tolerant read, canonical write | `backend/app/schemas/broker_profile.py` |
| Column | `backend/app/db/models/`, `backend/alembic/versions/006_release_1_4_0_schema.py` |
| Broker API fields | `backend/app/schemas/brokers.py`, `backend/app/services/brokers/broker_service.py` |
| Planner source copy | `backend/app/schemas/portfolio/planner_source.py`, `backend/app/services/pac_allocator/source/entities.py` |
| Shared panel | `frontend/src/lib/features/brokers/profile/BrokerOperatingProfileBox.svelte`, `frontend/src/lib/features/brokers/profile/brokerOperatingProfile.ts` |
| «Save to the broker» | `frontend/src/lib/features/tools/pac-allocator/planner/brokerProfileSave.ts`, `frontend/src/lib/features/tools/pac-allocator/planner/shared/ProfileSaveConfirm.svelte` |
| One FX decision per pair; step order | `backend/app/services/pac_allocator/evaluation/reachability.py`, `backend/app/services/pac_allocator/plan_sequence.py` |
| Per-purchase conversion note | `frontend/src/lib/features/tools/pac-allocator/planner/result/AutomaticConversionNote.svelte` |
| Block plan P1–P3 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step4BrokerProfile.prompt.md` |
