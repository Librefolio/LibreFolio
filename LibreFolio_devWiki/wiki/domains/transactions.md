---
title: "Domain: TRANSACTIONS"
category: domain
features: [F-046, F-047, F-048, F-049, F-050, F-051]
status: implemented
mkdocs: "developer/architecture/database/brokers_transactions.md"
---

# Domain: TRANSACTIONS

> The ledger layer — every financial event (purchase, sale, dividend, fee) recorded as an immutable transaction, enabling FIFO cost-basis and portfolio-level analytics.

## What it does

Transactions are the financial heart of LibreFolio. A transaction records a financial event: a BUY (quantity purchased, price paid, fees), a SELL (quantity sold, proceeds), a DIVIDEND (cash received), an INTEREST payment, a FEE, a TAX, a TRANSFER (in or out), a SPLIT (quantity adjustment), or OTHER. Each transaction belongs to a broker and references an asset. The combination of transaction history, price history, and FX rates is what makes portfolio analytics (cost basis, realized gain, unrealized gain, ROI) possible.

> 2026-11-07 lint: the real `TransactionType` (`backend/app/db/models/`) has twelve values — BUY, SELL, DIVIDEND,
> INTEREST, DEPOSIT, WITHDRAWAL, FEE, TAX, ADJUSTMENT, TRANSFER, FX_CONVERSION, CASH_TRANSFER; there is no SPLIT or
> OTHER type. The bulk API below is now `POST /transactions/validate` + `POST /transactions/commit`
> ([[decisions/unified-batch-pipeline]]), and the staging, matching wizard and modals have shipped ([[F-048]], [[F-049]]
> `documented`).

> 2026-12-10 ingest: since 1.4 there are thirteen types. **REWARD** (issue #90) records units received as income in
> kind, at their value on receipt, with no cash: [[decisions/reward-income-in-kind]]. The lists show Deposit and
> Withdrawal first, then Buy, Sell, Dividend, Interest, Reward, Fee, Tax and the others.

The backend model and bulk API ([[F-046]]) were implemented in Phase 7. The bulk API (`POST /transactions/bulk`) is **multi-broker atomic**: all transactions across any number of brokers in a single call succeed or fail together, with a `validate=true` dry-run mode for previewing without committing. This cross-broker atomicity was required by the DEFERRABLE FK constraint on `link_uuid → related_transaction_id` (TRANSFER pairs can span brokers). Access control is enforced at the API level: GET/PATCH/DELETE are filtered to transactions belonging to brokers the user has access to; creating transactions requires EDITOR role.

The primary user-facing flow for entering transactions is through the BRIM pipeline: upload a broker export file, the system parses it with the appropriate plugin, the user reviews the extracted transactions in a staging area (F-049, in-progress), resolves any unknown assets via the matching wizard, and commits. The staging modal (F-048, in-progress) now supports manual transaction entry (`create-many`/`edit-many`); BRIM mode (`create-brim`) arrives in Part 5. The transaction list page (F-047, implemented in Phase 7 Part 4) provides a DataTable view with client-side filters (multi-enum, currency-stack sliders, date pickers) and always-pair-adjacent rendering for TRANSFER/FX_CONVERSION pairs.

## Feature cluster

| Code | Feature | Layer | Role in domain | Status |
|------|---------|-------|----------------|--------|
| [[F-046]] | Transaction Model & Bulk API | backend | core — data model + multi-broker atomic bulk create with dry-run | implemented |
| [[F-047]] | Transaction List Page (DataTable + filters) | frontend | display — client-side filtered DataTable, always-pair-adjacent rendering | documented |
| [[F-048]] | Transaction Modals (Form / Bulk / Delete / Promote Wizard) | frontend | core — FormModal (single + dual-form), BulkModal (mode-less, DataTable-based), DeleteModal (3 layouts), PickerModal, TagInput; CASH_TRANSFER, broker access gating, context menu, 48+ E2E tests | documented |
| [[F-049]] | BRIM Import UI (asset matching wizard, bulk commit) | frontend | core — wizard to match extracted assets + commit | documented |
| [[F-050]] | File Preview System (image/text/table/md/code) | fullstack | support — inline preview of uploaded broker report files | documented |
| [[F-051]] | Transaction ↔ AssetEvent Link | backend | support — FK between transactions and asset events + suggest endpoint *(2026-11-07 lint: suggest removed in `d5e467847`; successor `GET /transactions/event-reconciliation`)* | implemented |

## Architecture at a glance

```mermaid
graph TD
    BRIM[F-012 BRIM Framework<br/>parse broker file] -->|fake asset IDs| StagingData[Parsed Tx + extracted assets]
    StagingData --> ImportUI[F-049 BRIM Import UI<br/>asset matching wizard]
    ManualEntry[Manual entry form] --> StagingModal[F-048 Staging Modal<br/>review + edit]
    ImportUI --> StagingModal
    StagingModal -->|POST /transactions/validate dry-run| BulkAPI[F-046 POST /transactions/commit<br/>multi-broker atomic]
    StagingModal -->|confirm commit| BulkAPI
    BulkAPI -->|EDITOR role check| TxDB[(Transaction table)]
    TxDB --> TxList[F-047 Transaction List Page<br/>filters: broker, asset, type]
    TxDB --> FIFO[F-056 FIFO at Runtime]
    TxDB --> EventLink[F-051 TX ↔ AssetEvent FK]
    EventLink --> AssetEvents[(AssetEvent table)]
    EventLink --> DASH[F-054 Dashboard<br/>income tracking]
    FileStore[(UploadedFile)] --> Preview[F-050 File Preview]
    Preview --> ImportUI
```

## Key decisions that shaped this domain

- **FIFO at runtime** (see [[decisions/fifo-runtime-decision]] and [[features/F-056]]) — cost basis is computed on demand, never stored. This decision was made to support retroactive edits: correcting a BRIM import error (wrong price, wrong quantity) immediately corrects all downstream P&L without cache invalidation.
- **Multi-broker atomic bulk API** — all transactions across brokers in a bulk call are committed or rolled back together in a single DB session (see [[decisions/multi-broker-atomic-tx]]). A `validate=true` dry-run allows preview without committing. A single DEFERRABLE FK constraint (`link_uuid → related_transaction_id`) enables TRANSFER pairs that span different brokers to be inserted atomically.
- **Fake asset ID flow** (see [[decisions/brim-fake-asset-id]]) — BRIM parsers emit reserved positive-high placeholder asset IDs, decoupling parse from the asset catalog. The import wizard remaps them across files and resolves them to real asset IDs before bulk handoff.
- **Linked charges (1.4, issue #25)** — a FEE/TAX points at its parent (`parent_transaction_id`); every row is only
  itself; the service is the guard; saved rows never break a link, new rows ask at once; imports link only one certain
  parent — [[decisions/linked-charges-child-to-parent]], [[decisions/linked-row-change-asks-in-one-window]],
  [[decisions/linked-charge-import-linking]], [[decisions/linked-charge-lots-step-zero]].

## Known problems / limitations

Phase 7 Parts 1+2+3 closed (2026-04-25). Phase 7 Part 4 Rounds 1–6 closed (2026-05-07). Remaining items:

- **F-048** BRIM mode (`create-brim`) for modals not yet built — Part 5 work. *Delivered: the import wizard hands its
  rows to the bulk workspace (`onImportBatch`, 2026-06-09), in 1.0.0 ([[F-048]]; C-64, 2026-10-12).*
- **F-048** R6 Plan D: Split/promote integrated into batch pipeline ✅ (D1 backend + D2 frontend + bugfix1-4 done); standalone `/split`+`/promote` endpoints eliminated; `POST /transactions/promote-suggest` added; PromoteMergeModal for divergent field resolution; PMC auto-calc on TRANSFER receiver. D2-round2 ⏳ planning.
- **F-048** `BulkDeleteLinkedPairModal` eliminated in Round 6; bulk delete now via BulkModal with `initialStatus: 'delete'`
- **F-048** BulkModal is now **mode-less**: `mode` prop removed, each row infers create/edit from `tx.id > 0` ([[decisions/bulkmodal-mode-removal]])
- **F-050** File Preview System still planned (Part 5+). *Delivered on 2026-06-04 ([[F-050]]; lint 2026-10-12).*
- **F-049** asset matching wizard live but UX polish ongoing.
- **F-047** E2E test specs deferred to Phase 7 final. *2026-11-07 lint: written — `frontend/e2e/transactions/`
  (`transactions-table.spec.ts` and siblings).*
- **Unified batch pipeline**: `POST /validate` + `/commit` replace 4 old endpoints ([[decisions/unified-batch-pipeline]])
- **Server-driven type rules**: frontend auto-adapts to backend metadata ([[decisions/server-driven-type-rules]])
- **Currency consistency**: enforced through [[decisions/price-currency-hard-reject]] and [[decisions/policy-d-currency-wipe]].

Two production bugs were surfaced by the Phase 7 Part 3 BlockG coverage push and
have been filed:

- [[problems/assets-wipe-error-attr-mismatch]] — `e.code` → `e.error_code`
- [[problems/babel-currency-symbol-echo]] — `normalize_currency` strict pycountry lookup
- 1.4 fixes found by project 66 in the bulk editor and the list: [[problems/bulk-reset-left-queued-pair-operations]],
  [[problems/bulk-split-half-type-lost]], [[problems/grouped-list-selection-took-only-the-page]]; the invariant behind
  them: [[concepts/bulk-queue-matches-the-grid]].
- 1.5 fixes: [[problems/emptied-note-and-tags-came-back]], [[problems/cost-basis-from-total-refused-by-float-digits]],
  [[problems/import-undo-restored-row-of-previous-merge]].

## What comes next

- Complete Phase 7: F-048 Staging Modal, F-050 File Preview, F-051 TX↔AssetEvent link. *(F-050 delivered on 2026-06-04 — lint 2026-10-12.)*
  *(F-048 shipped in 1.0.0; its residuals K-1 … K-4 are low, after 1.2 — C-64, 2026-10-12.)*
  *(F-051 shipped too — `implemented` since 2026-04-25; lint 2026-11-07.)*
- [[F-081]] Fiscal Sale Method (FIFO/LIFO/PMC/SelectID) — user selects accounting method for realized gain calculation; FIFO is the Phase 7 default. *1.4: FIFO and LIFO shipped side by side in the lots panel ([[decisions/lots-fifo-and-lifo-one-request]]); a saved preference and SelectID are what still comes.*
- [[F-082]] Cash Split Transactions — represent cash from dividends as a separate CASH asset.
- [[F-083]] Multi-File Multi-Broker Import — batch upload and parse multiple files in one workflow. *2026-11-07 lint: delivered — `documented`.*
- [[F-084]] Transaction Gain Chart — per-asset gain/loss visualization over time.

## Where this comes from

- One API for all changes: [[sources/phase07-part3-api-consolidation]]; the modals round by round: [[features/F-048]].
- Average cost on transfers: [[sources/r2-sp-a-cost-basis-wac]], [[sources/r2-sp-b-backend-tests]].
- Release 1.5: [[sources/release15-imports-and-transactions]].

## Source files

| Role | Path |
|------|------|
| Primary mkdocs | `mkdocs_src/docs/developer/architecture/database/brokers_transactions.md` |
| Transaction API | `backend/app/api/v1/transactions.py` |
| Transaction service | `backend/app/services/transactions/transaction_service.py` |
| DB model (Transaction) | `backend/app/db/models/` |
| Transaction pages | `frontend/src/routes/(app)/transactions/` |
| BRIM abstract base | `backend/app/services/brim/brim_provider.py` |
