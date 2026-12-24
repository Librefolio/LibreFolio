---
title: "Domain: BROKERS"
category: domain
features: [F-009, F-010, F-011, F-012, F-013, F-014, F-103]
status: stable
mkdocs: "developer/backend/brim/architecture/index.md"
---

# Domain: BROKERS

> The data-entry gateway — how users represent their brokerage accounts and get historical trading data into LibreFolio.

## What it does

A broker in LibreFolio is not just a label; it is the top-level container for everything transactional. Users create brokers to represent their real accounts (e.g. "IBKR Main", "Degiro Personal"), optionally upload a custom icon, and then populate those brokers with transaction history — either by manually entering transactions (future Phase 7 UI) or by importing broker export files through the BRIM pipeline.

Access to a broker can be shared with other users in three tiers: Owner (full control, can delete), Editor (can add transactions and upload files), and Viewer (read-only). This model supports household portfolios and advisory relationships: a financial advisor can have Editor access to a client's broker, a spouse can have Viewer access. The sharing model is managed entirely within this domain; the AUTH domain only provides the user identities.

File management is the bridge between the broker and the BRIM import pipeline. Users upload CSV or XLSX reports exported from their broker platforms. The system stores these files associated with the broker, allows preview and deletion, and feeds them into the BRIM parser. The BRIM framework auto-detects which of 11 broker-specific plugins should handle each file, parses the transactions and extracted asset hints, and presents them in a staging area where users review and confirm before committing to the database.

> 2026-11-07 lint: manual entry is no longer «future» — the transaction modals ([[F-048]]) shipped. The plugin count
> has grown: `backend/app/services/brim_providers/` holds 33 `broker_*` folders today (generic CSV and the Scalable
> deposit variant included), so «11» here and below is the count of 2026-05.

**UI v2 redesign (Phase 9 Milestone 3, 2026-07)**: the global Broker list and per-broker detail page (3 tabs
— Panoramica/Posizioni/Transazioni) were redesigned to reuse the Dashboard's unified `/portfolio/report`
widgets (see [[concepts/portfolio-report-unified]]) instead of the pre-Portfolio-Engine designs. This closed
two visibility gaps — broker discovery for non-owned brokers, and read-only sharing visibility for
EDITOR/VIEWER/non-members (see [[decisions/broker-list-visibility-non-members]]) — and added per-card
quota%/NAV/Gain/multi-currency-cash without N+1 calls (see
[[decisions/broker-card-aggregation-no-n-plus-one]]). The Posizioni tab also gained an inline multi-broker
FIFO lots panel (bubble timeline of open/closed lots, see [[concepts/fifo-lot-tracking]]) — a UI/display
layer over the existing FIFO engine, no engine changes.

> 2026-11-07 lint: since 2026-11-03 the broker page mounts the Dashboard's `PortfolioView` for one broker, fed by one
> shared data controller, and `GET /brokers/{id}/summary` is gone: [[decisions/broker-page-is-a-portfolio-view]],
> [[decisions/api-routes-removed-without-deprecation]].

## Feature cluster

| Code | Feature | Layer | Role in domain | Status |
|------|---------|-------|----------------|--------|
| [[F-009]] | Broker CRUD | fullstack | core — create/list/edit/delete broker accounts | documented |
| [[F-010]] | Broker Sharing (Owner/Editor/Viewer roles) | fullstack | core — multi-user access control per broker | documented |
| [[F-011]] | File Management (upload/list/delete broker reports) | fullstack | core — file store for import reports | documented |
| [[F-012]] | BRIM Framework (broker report import pipeline) | fullstack | core — abstract pipeline: detect→parse→stage→commit | implemented |
| [[F-013]] | BRIM Plugins (11 broker parsers) | backend | core — concrete parsers for each broker format | documented |
| [[F-014]] | Image Upload & Crop (broker icon) | fullstack | support — custom icon per broker | documented |
| [[F-103]] | BRIM Report Sets | fullstack | core — one import from several exports of the same broker | documented |

## Architecture at a glance

```mermaid
graph TD
    User -->|POST /brokers| BrokerDB[(Broker + BrokerUserAccess)]
    User -->|POST /brokers/import/upload| FileStore[(UploadedFile)]
    FileStore -->|POST /brokers/import/files/:id/parse| BRIMFw[BRIM Framework<br/>brim_provider.py]
    BRIMFw -->|auto-detect| PluginRegistry[BRIMProviderRegistry<br/>11 plugins]
    PluginRegistry --> IBKR[broker_ibkr/plugin.py]
    PluginRegistry --> Degiro[broker_degiro/plugin.py]
    PluginRegistry --> Other[9 other parsers]
    IBKR -->|parse_file| ParseResult[transactions + warnings<br/>+ extracted_assets]
    Degiro --> ParseResult
    Other --> ParseResult
    ParseResult -->|fake asset IDs| StagingUI[F-049 BRIM Import UI<br/>asset matching wizard]
    StagingUI -->|POST /transactions/validate + /commit| TxDB[(Transaction DB<br/>F-046)]
```

## Key decisions that shaped this domain

- [[decisions/brim-fake-asset-id]] — BRIM plugins emit **positive high fake asset IDs** (from `FAKE_ASSET_ID_BASE`, counting down) during parsing; the frontend maps these to real assets via the matching wizard before committing. This two-phase approach decouples parsing from the asset catalog, allowing import of transactions for assets that haven't been created yet.
- [[decisions/brim-broker-scoped]] — BRIM file uploads were moved to broker scope (from a global uploads endpoint) to enforce access control correctly: only users with at least Editor role on a broker can upload files for it.
- [[decisions/broker-list-visibility-non-members]] — opt-in broker discovery (`include_inaccessible`) + read-only sharing visibility for EDITOR/VIEWER/non-members, without a request-access flow.
- [[decisions/broker-card-aggregation-no-n-plus-one]] — per-card quota%/NAV/Gain/cash-multivaluta on the broker list sourced from `GET /brokers` + one breakdown-enabled `/portfolio/report` call, never per-broker `/summary` calls.
- [[decisions/brim-tax-refund-is-interest]], [[decisions/brim-file-time-zone-unknown]], [[decisions/brim-maturity-labels-by-data-origin]], [[decisions/broker-new-export-same-plugin]] and [[concepts/brim-unknown-rows-listed-not-guessed]] — the import rules release 1.4 settled (tax refunds, dates, labels, new formats, unknown rows).

**Release 1.5, in preparation**

- [[decisions/import-computed-opening-balance]] — a report set ([[F-103]]) may compute its opening balance from the account
  rows, and says so; [[decisions/split-ratio-suggested-as-the-file-implies]].
- [[decisions/download-my-data-reimportable-files]] — the user's own export ([[F-117]]) is written in the columns of the Generic CSV.
- [[decisions/icons-served-by-the-instance]] — broker icons come from the instance, at a signed address.

## Known problems / limitations

No open problems in the implemented features. Resolved in 1.5: [[problems/broker-number-with-two-separators-misread]] (one number
reader for every importer) and [[problems/import-undo-restored-row-of-previous-merge]].

Pending gaps (Phase 7, see [[connections/transactions-connections]]):
- F-013: plugins lack `plugin_version` tracking for cache invalidation — if a plugin is updated, previously parsed files are not automatically re-parsed.
  *2026-11-07 lint: resolved — `plugin_version` is a property of the base (`backend/app/services/brim/brim_provider.py`), compared with `BRIMFileInfo.parsed_plugin_version` to offer a re-parse (`d205f241e`, 2026-04-20).*
- F-049 BRIM Import UI: asset matching wizard is in-progress; the metadata preview columns are not yet dynamically driven by plugin metadata.
  *2026-11-07 lint: the wizard has shipped — [[F-049]] is `documented`; see [[entities/import-wizard-modal]].*
- F-050 File Preview System: planned — inline preview of uploaded files (image, CSV, text) before parsing. *Delivered on 2026-06-04 ([[F-050]]; lint 2026-10-12).*

## What comes next

- [[F-048]] Staging Modal — manual `create-many`/`edit-many` modes done (Phase 7 Part 4); BRIM `create-brim` mode arriving in Part 5.
  *Delivered: the import wizard hands its rows to the bulk workspace, in 1.0.0 (C-64, 2026-10-12).*
- [[F-049]] BRIM Import UI — the asset matching wizard (in-progress in Phase 7). *2026-11-07 lint: delivered — `documented`.*
- [[F-050]] File Preview System — inline preview panel for uploaded broker report files. *Delivered on 2026-06-04 (lint 2026-10-12).*
- [[F-083]] Multi-File Multi-Broker Import — batch-import multiple files from multiple brokers in one workflow. *2026-11-07 lint: delivered — `documented`.*

Broker List/Detail UI v2 (Phase 9 Milestone 3) is done — see
[[sources/phase09-m3-broker-redesign-2026-07]] for the full redesign summary.

## Where this comes from

- The parser-only rule: [[sources/phase07-part2-brim-revision]]; the import wizard: [[sources/phase07-part5-import-wizard-v5]].
- Release 1.5: [[sources/release15-imports-and-transactions]], [[sources/release-1-5-privacy]] (the user's own export).

## Source files

| Role | Path |
|------|------|
| Primary mkdocs | `mkdocs_src/docs/developer/backend/brim/architecture/index.md` |
| BRIM plugin guide | `mkdocs_src/docs/developer/architecture/patterns/brim_plugin_guide/index.md` |
| User brokers docs | `mkdocs_src/docs/user/brokers/index.en.md` |
| Broker sharing docs | `mkdocs_src/docs/user/brokers/sharing.en.md` |
| Files docs | `mkdocs_src/docs/user/files/index.en.md` |
| Broker API | `backend/app/api/v1/brokers/` |
| Broker service | `backend/app/services/brokers/broker_service.py` |
| BRIM abstract base | `backend/app/services/brim/brim_provider.py` |
| BRIM plugins | `backend/app/services/brim_providers/` |
| File upload API | `backend/app/api/v1/uploads.py` |
| DB models (Broker, BrokerUserAccess) | `backend/app/db/models/` |
| Broker sharing/discovery UI (v2) | `frontend/src/lib/features/brokers/BrokerSharingModal.svelte`, `BrokerSharingPanel.svelte`, `BrokerDiscoveryCard.svelte` |
| Broker page = Dashboard view for one broker | `frontend/src/lib/features/portfolio-view/PortfolioView.svelte`, `frontend/src/lib/features/portfolio-view/portfolioData.ts` |
| Broker v2 redesign plans (archived) | `LibreFolio_developer_journal/librefolio/RoadmapV4_UI/phases/phase-09-subplan/Milestone_3/` |
