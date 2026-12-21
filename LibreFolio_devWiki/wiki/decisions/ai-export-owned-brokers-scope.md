---
title: "AI Export reads the brokers you own: no list means owned, never «every accessible»; an empty scope never widens"
category: decision
status: resolved
date: 2026-11-24
tags: [ai-export, broker-scope, sharing, ownership, security, backend, api, release-1.4, project-78]
related:
  - entities/ai-export-snapshot-service
  - features/F-010
  - domains/brokers
  - decisions/ai-export-prompts-answer-first
  - decisions/lots-at-the-owners-share
  - problems/lots-failed-when-a-transfer-crossed-the-broker-scope
  - problems/portfolio-cache-ignored-role-and-share
  - decisions/ai-export-version-bump-once-per-release
  - sources/project78-71-ai-export-prompts-and-open-decisions
---

# Decision: an AI Export without a broker list counts the brokers the user owns

## Context

Before 1.4, `prepare_request` (`runtime_service.py`) widened a request without `broker_ids` to **every accessible
broker**, whatever the role. The Dashboard always sends the owned brokers (`getOwnedBrokers`), but the asset and FX
pages never send a list. The lane's analysis of 24/11/2026 (`L10b-analisi.md`, on the test user: 2 owned brokers at
30 %, 3 as viewer, 2 as editor) showed three effects:

- **(a)** asset and FX exports counted brokers only **shared** with the user, and counted them whole (for a non-owner
  the share is the whole broker): positions on 5 brokers instead of 2, an asset's portfolio weight off by a factor
  of six, the entity directory naming 7 brokers, other people's included. No screen of the app shows positions that
  way;
- **(b)** `asset.position_scope.broker_scope_mode` was always `SCOPED_BROKERS`, even when the scope was «all
  accessible»: a false label;
- **(c)** `broker.concentration_comparison` compared a broker with a «whole portfolio» built on an empty scope, i.e.
  every accessible broker.

The same lot family also found that the portfolio **drawdown** read every accessible broker, ignoring the Dashboard's
filter (78 L10).

## Decision

**D13 (developer, 24/11/2026, (a) + (c1), the consultant's proposal):**

| Export | Which brokers | How they count |
|---|---|---|
| Portfolio, asset, FX without a list | the owned ones (`BrokerScopeSource.OWNED`) | at the user's share, as the Dashboard |
| Portfolio with the Dashboard filter | the requested ones (`REQUESTED`) | at the user's share |
| A broker's page | that broker | whole (R11: the broker page shows the broker whole) |
| The broker comparison inside a broker export | the owned ones | **whole**, so the two sides have the same basis |

1. **No list = owned** (`7f0447757`). `prepare_request` reads `_owned_broker_ids` and records the source in
   `BuildScope.broker_scope_source`. Explicit ids still go through the access check (`broker_access_denied`).
2. **An empty scope means «no broker», never «all»** (`broker_scope.py`). The services under AI Export read
   `broker_ids=None` or `[]` as «every accessible broker»; nine readers would have handed a user who owns nothing the
   brokers only shared with them — the opposite of D13. Every broker reader asks `scope_broker_ids(scope, reader=…)`,
   which raises `NoBrokerScopeError` on an empty scope: a gap fails loudly instead of widening.
3. **The gate before the build, path (R)** (coordinator, 24/11 night). A selection that reads brokers with no owned
   broker and none named is refused with 422 `selection_not_applicable` and reason **`no_owned_brokers`**: the rule
   already released for the Dashboard in 1.2.0. `ASSET_FX_BROKER_COMPONENT_IDS` lists the asset and FX components that
   read brokers; the market-only selections (`asset.market_history`, `asset.market_analysis`, `fx.market_history`,
   `fx.pair_analysis`) stay available, and the panel opens on one of them. The panel text
   (`aiExport.noOwnedBrokers`) says the cause first. An export suggestion the user could not select is listed in the
   snapshot's `unavailable_dataset_ids` and never suggested (`renderAdditionalData`).
   - Rejected path (S): change services outside AI Export so an empty scope works — wider blast radius.
4. **A filtered export says so** (78 L10, `856879e50`). When the Dashboard filter leaves out a broker the user owns,
   every prompt opens with «Export Scope»: a fixed sentence (`AI_EXPORT_EXPORT_SCOPE_INSTRUCTIONS`: totals, weights,
   drawdown and risk refer to the included brokers only) and, as data under it, the names of the included **and** the
   excluded brokers (D12, 24/11 night: all brokers by name). Without a filter the prompt is byte-identical to before.
   The drawdown and the L8 risk facts follow the same scope (one function builds the risk scope for both).
5. **Domain notes** say it in the prompt: asset and FX «count the brokers the user owns, each at the user's ownership
   share; brokers only shared with the user are left out»; the portfolio note says a co-owned broker's quantities and
   cash are the user's part.

## Consequences

- Breaking for the API (CHANGELOG 1.4 «Breaking changes»): a snapshot request without `broker_ids` reads the owned
  brokers; `asset.position_scope` v2 says `OWNED_BROKERS` / `REQUESTED_BROKERS` (before `WHOLE_ACCESSIBLE_PORTFOLIO` /
  `SCOPED_BROKERS`); `broker.concentration_comparison` v3 says `owned_brokers_whole` and is unavailable
  (`broker_not_owned`) on a broker the user does not own; a new 422 reason `no_owned_brokers`.
- The probe's «all» portfolio scope became the owned brokers too (`164ff4977`), so the probe exercises D13.
- Open at 1.4, not decided: a user with **no** broker at all, not even shared, also gets the refusal on the four
  position and exposure selections; and the selection stays clickable, the reason arriving only after the click.

## Source files

| Role | Path |
|------|------|
| Owned-by-default scope, the gate | `backend/app/services/ai_export/runtime_service.py` (`prepare_request`) |
| Empty scope guard, the broker-reading components | `backend/app/services/ai_export/components/broker_scope.py` |
| `OWNED_BROKERS` / `REQUESTED_BROKERS` | `backend/app/services/ai_export/components/asset_core.py`, `backend/app/services/ai_export/components/asset_payloads.py` |
| Broker comparison on owned brokers, whole | `backend/app/services/ai_export/components/broker_concentration_context.py` |
| Export Scope block, domain notes | `frontend/src/lib/features/ai-export/templates/sharedInstructions.ts`, `frontend/src/lib/features/ai-export/templates/promptRenderer.ts` |
| Panel refusal | `frontend/src/lib/features/ai-export/ui.ts`, `frontend/src/lib/features/ai-export/__tests__/aiExportNoOwnedBrokers.test.ts` |
| Tests | `backend/test_scripts/test_services/test_ai_export_owned_broker_scope.py`, `backend/test_scripts/test_services/test_ai_export_broker_scope_contract.py`, `backend/test_scripts/test_services/test_ai_export_export_scope.py`, `backend/test_scripts/test_services/test_ai_export_drawdown_broker_scope.py` |
| Analysis and lot | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/L10b-analisi.md`, `.../L10b-analisi-implementazione.md`, `.../L10-analisi-implementazione.md` |
