---
title: Tool plugins
description: Atomic Tool contracts, multi-service packages, transactional discovery, process-owned execution, generated codecs, and compiled frontend renderers.
---

# 🧰 Tool plugins

Tools package an **atomic calculation** behind a typed, versioned contract. The caller supplies a complete scenario; the backend computes a result without obtaining portfolio data or authority on the caller's behalf.

The platform covers transport models, multi-service discovery, schema export and generated codecs, authenticated API routes, a per-process executor, worker and process-tree ownership, catalogue cards, per-service frontend routes, and compiled custom renderers. Source integration does **not** replace runtime evidence for every cancellation race or kernel-level descendant-cleanup scenario.

The bundled `PacAllocatorTool` exposes two services on the same [planner engine](../../../backend/pac_allocator/index.md): `pac_allocator` (the PAC allocator) and `portfolio_rebalancer` (the Portfolio rebalancer).

## 📚 In this guide

- 🧩 **[Plugin contract](contract.md)** — metadata, models and operations, `compute()`, settings, discovery, folder and translations.
- 🌐 **[API and result contract](api.md)** — routes, batches, error codes, progress phases, diagnostics, JSON and codec generation.
- ⚙️ **[Isolated execution](isolated_execution.md)** — the worker process, its log lines, descendant cleanup, budgets, rows by usable CPUs, timing metrics.
- 🖥️ **[Frontend and documentation](frontend.md)** — compiled renderers, unavailable reasons, version labels, documentation links.

## 🎯 Scope and authority

All calculation inputs must be explicit and packed before dispatch. A calculation must not receive a principal, database session, provider, or service-layer dependency.

Authentication belongs at the API boundary: `get_current_user` performs the authenticated-user database lookup there, not in the calculation child.

The one thing besides the parameters that reaches a calculation is the values of its [settings](contract.md#settings). `compute()` touches no database, request or provider; its settings arrive with the job, already resolved by the parent for the user who asks.

The contract excludes:

- Portfolio writes and automatic broker orders.
- Chained Tools, workflows, or a Tool state machine.
- Runtime fetching or service-layer enrichment inside a calculation.
- A schema, prefill, jobs, or cancellation endpoint, or an MCP server.

A future service-layer integration is not part of this contract. The backend owns calculation semantics; a Tool-specific frontend owns its form, host, and result presentation.

### 📥 Filling a draft from the user's data

Filling a draft from the user's own data is a renderer action that runs before dispatch, through an ordinary domain endpoint rather than the Tool API.

- The planner's copies, in both Tools, are explicit: each is a single read of the authenticated, uncached, read-only `POST /api/v1/portfolio/allocation-source` (`backend/app/api/v1/portfolio_api.py`; client in `frontend/src/lib/features/tools/pac-allocator/planner/source.ts`).
- The copy is previewed in a dialog before it is written into the draft.
- From then on the copied facts are ordinary compute parameters. Neither the copy nor the calculation refreshes a missing price or rate from a provider.

## 🗺️ Source map

Paths are relative to the repository root.

| Source | Responsibility |
|--------|----------------|
| `backend/app/schemas/tools.py` | Descriptors, policies, batch envelopes, errors, metrics, and diagnostics DTOs. |
| `backend/app/services/tools/base.py` | `ToolPlugin` (which inherits `PluginSettingsMixin`), `ToolService`, `ToolExecutionContext`, and typed definition/execution errors. |
| `backend/app/services/tools/settings.py` | `bound_settings_for_batch()`: the settings values of a batch, resolved in the parent for the user who asks ([A Tool's settings](contract.md#settings)). |
| `backend/app/services/tools/registry.py` | Staged registration claims, quarantine, definition validation, and the published snapshot. |
| `backend/app/services/tools/schema.py` | Pydantic schema profile, local references, operation discovery, and fingerprinting. |
| `backend/app/services/tools/schema_export.py` | Build-only Tool manifest and schema bundles derived from registry definitions. |
| `backend/app/services/tools/catalog.py` | Read-only catalogue projection, effective operation limits, and the choice of a service's row of operations by usable CPUs (`operations_for`). |
| `backend/app/services/tools/cpus.py` | `cpu_count_usable()`: the CPUs the API process can use at once (affinity and cgroup CPU quota). |
| `backend/app/services/tools/wire.py` | Unicode-safe bounded JSON and sanitized validation issues. |
| `backend/app/services/tools/executor.py` | Per-process admission, item tickets, lane scheduling, absolute deadlines, handshake, cancellation, and cleanup ownership. |
| `backend/app/services/tools/rounds.py` | What a calculation that may pause between rounds carries: its limits, the pause in progress and the first decision that ends it. |
| `backend/app/services/tools/worker.py` | Child handshake, version-pin checks, validation, computation, and result frames. |
| `backend/app/services/tools/process_tree.py` | Owned process identities, descendant tracking, and termination checks. |
| `backend/app/services/tools/resources.py` | Memory-enforcement capability detection and per-job cgroup-v2 memory containment. |
| `backend/app/services/tool_plugins/pac_allocator/plugin.py` | The packaged plugin with two public services (`pac_allocator`, `portfolio_rebalancer`) and code-based compute dispatch. |
| `backend/app/services/tool_plugins/pac_allocator/i18n/` | Both services' names and descriptions in English, Italian, French and Spanish: the texts of their `name_i18n_key` and `description_i18n_key`. |
| `backend/app/api/v1/tools.py` | Bounded transport handlers (including the streaming compute route), authentication dependencies, and disconnect handling. |
| `backend/app/api/v1/router.py` | Inclusion of the Tool router in the API v1 router. |
| `backend/app/api/v1/auth.py` | `get_current_user`, the authentication dependency used by all Tool routes. |
| `backend/app/main.py` | API prefix mounting. |
| `backend/app/services/platform/app_lifespan.py` | Off-event-loop catalogue initialization (the `tool-catalog` startup step), and executor shutdown in the lifespan's `finally` block (the `tool-executor` step of `FINALLY_STEPS`). |
| `backend/app/services/platform/provider_registry.py` | Shared discovery and `register_plugin`. |
| `frontend/scripts/generate-tools-client.mjs` | Strict codec generation and the generated code/version-to-codec map. |
| `frontend/src/lib/api/tool-contract-map.generated.ts` | Generated (build output) service identities, schema fingerprints, UI versions, and codecs. |
| `frontend/src/lib/features/tools/contracts.ts` | Runtime catalogue validation, compiled-contract compatibility, and typed execution preparation. |
| `frontend/src/lib/features/tools/client.ts`, `computeStream.ts` | Compute calls: `POST /tools/compute` through Axios, or the streaming route read line by line when the caller wants progress or the pause between rounds. |
| `frontend/src/lib/features/tools/registry.ts` | Source-owned compiled renderer registrations and renderer resolution. |
| `frontend/src/lib/features/tools/ToolsHub.svelte` | One catalogue card per returned service descriptor. |
| `frontend/src/lib/features/tools/presentation.ts` | Stable `/tools/<tool_code>` frontend route construction. |
| `frontend/src/routes/(app)/tools/[tool_code]/+page.svelte` | Dynamic per-service Tool host route. |
| `frontend/src/lib/components/ui/DocsLink.svelte` | Language-aware documentation URLs and an optional localized fallback. |

Tools specialize the [shared registry pattern](../registry_pattern.md) rather than inheriting provider capabilities. A Tool's settings are the exception: they follow the [plugin settings](../plugin_settings/index.md#tool-field) of the other plugin families.

## ✅ Addition and integration checklist

Complete and verify the following before presenting a new Tool as available:

- [ ] Define the atomic boundary and pack every required input before dispatch. Exclude ambient authority and side effects.
- [ ] Declare package-wide contract/implementation versions and a nonempty service tuple; give every service complete metadata, policies, models, UI SemVer, and documentation.
- [ ] Define strict nested models, operation discriminators without defaults, and matching operation policies.
- [ ] Declare `progress_phases` only for phases `compute` reports, and `operations_by_usable_cpus` only when the time limits depend on the machine's CPUs.
- [ ] Register the packaged class and verify service expansion, healthy siblings, failed imports, duplicate-code quarantine, invalid definitions, and closed registration.
- [ ] Place the package in its folder, `tool_plugins/<name>/plugin.py` beside a docstring-only `__init__.py`.
- [ ] Add each service's `name_i18n_key` and `description_i18n_key` texts to its `i18n/` fragment in the four languages (`./dev.py i18n add … --into tool_plugins/<name>`). `./dev.py test utils gate-plugin-layout` and `gate-plugin-i18n-ownership` hold the folder and the keys.
- [ ] Implement a zero-argument constructor and synchronous code-based dispatch with bounded checkpoints and job-scoped child work.
- [ ] If the Tool declares `settings_fields`: personal or instance fields only, no secret; defaults that keep the behaviour before the field; read in `compute()`, never `__init__`.
- [ ] For those settings, copy the tests from `tool-settings-contract`, `tool-settings-runtime` and `tool-settings-lifecycle` ([A Field in a Tool Plugin](../plugin_settings/index.md#tool-field)).
- [ ] Verify input/output adapters, schema references, fingerprints, Unicode and byte limits, safe errors, and unchanged caller scenarios.
- [ ] Integrate generated codecs and the compiled renderer map; verify acceptance parity, unsupported renderer/version handling, and language-aware documentation links.
- [ ] Verify authenticated route mounting, response order/cardinality/pins, platform-versus-domain outcomes, and process-local diagnostic privacy.
- [ ] Verify genuine parallel execution, distinct workers for identical items, admission limits, cold startup deadlines, cancellation, crashes, invalid output, and subtree cleanup on every exit path.
- [ ] Integrate documentation navigation and cross-boundary targets, then run the project's established tests and documentation checks when runtime verification is authorized.

Treat passing those checks as evidence to gather during integration, not as a consequence of adding a descriptor or writing a guide.
