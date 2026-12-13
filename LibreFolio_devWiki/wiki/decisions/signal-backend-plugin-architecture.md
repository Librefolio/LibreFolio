---
title: "Backend plugin architecture for technical signals"
category: decision
status: resolved
date: 2026-07-23
tags: [backend, frontend, signals, plugins, bulk-api, architecture]
related: [concepts/backend-only-calculations, decisions/provider-registry-decision, decisions/signal-label-unification]
---

# Decision: Backend plugin architecture for technical signals

## Context

Technical indicators were calculated in TypeScript inside chart classes and recalculated separately by AI Export. This violated the backend-only calculation rule, prevented reuse by future AI/MCP consumers, and made every new indicator a frontend implementation task.

## Options Considered

1. **Keep the TypeScript engine** — lowest migration cost, but preserves duplicated math and blocks non-UI consumers.
2. **Expose a generic raw-array compute endpoint** — reusable, but creates an unbounded public calculation API detached from Asset/FX data policy.
3. **Backend plugin service enriched through existing Asset/FX bulk APIs** — central calculation contract, domain adapters remain responsible for loading/conversion, and no new raw endpoint.

## Decision

LibreFolio uses one domain-neutral `SignalService` with auto-discovered, pure Python `SignalPlugin` classes. Plugins accept canonical price/event arrays, own params/warm-up/library calls, and return flat canonical line/bar/band series plus annotations. Asset and FX remain thin adapters: each view sends all applicable instances in one bulk POST; cached Asset prices use `include_price=false`; FX daily rates stay separate from grouped signal results.

The frontend keeps `SignalConfig` and all local style/view behavior. Backend catalog JSON Schema drives technical controls and compatibility. Comparison signals, synthetic benchmarks, and Measure remain frontend-local. No generic public raw-array endpoint and no persisted computed results are introduced.

## Consequences

- New technical indicators are normally one Python plugin plus i18n/docs metadata.
- Asset exposes 17 plugins; FX exposes the 9 close-only compatible plugins. *2026-11-07 lint:* 22 signal plugin folders
  today; the FX subset was not recounted.
- Status is explicit per instance (`ok`, `partial`, `unavailable`, `failed`); one failure never removes prices or sibling results.
- One bulk request is mandatory for list views; no request-per-card/pair/signal.
- The old TypeScript technical classes remain only as rollback until Gate E visual review, then are removed.
  *2026-11-07 lint:* removed — `frontend/src/lib/features/signals/` holds only the comparison, measure and synthetic signals and
  the backend catalogue, request and renderer modules.
- *Delivered on 2026-10-12* (U-1, `0848f26bf`): each signal plugin is a folder (`<plugin>/plugin.py`) with its own
  translations —
  [[decisions/plugin-folders-and-split-i18n]].


How each plugin sizes its warm-up against the reference library: [[decisions/signal-indicator-warmup-sizing]]. The same
migration commit isolated client sessions: [[problems/spa-logout-cross-user-cache-leak]].

The July brainstorm that put the signals first in Release 2: [[sources/release2-ai-ideas-2026-07]].

## Source files

| Role | Path |
|------|------|
| Canonical contracts | `backend/app/schemas/signals/` |
| Signal orchestration | `backend/app/services/signals/service.py` (façade), `planning.py`, `execution.py`, `validation.py` |
| Plugin registry | `backend/app/services/platform/provider_registry.py` |
| Production plugins | `backend/app/services/signal_plugins/` |
| Asset adapter | `backend/app/services/assets/price_query.py` |
| FX adapter | `backend/app/api/v1/fx/currencies.py` |
| Frontend catalog/renderer | `frontend/src/lib/features/signals/catalogMapper.ts`, `backendRenderer.ts` |
| Bulk request/result mapping | `frontend/src/lib/features/signals/requestBuilder.ts`, `resultMapper.ts` |
| Execution plan | `LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/01_signalMigration/plan-phase00SignalsBackendMigrationImplementation.prompt.md` |
