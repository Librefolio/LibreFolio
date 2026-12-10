---
title: Tool frontend and documentation
description: How the frontend binds a Tool descriptor to a compiled renderer, the unavailable reasons, version labels, privacy, and documentation links.
---

# 🖥️ Frontend and documentation {: #frontend-and-documentation }

How the frontend decides that a catalogue descriptor can open a Tool, what it shows when it cannot, and how a Tool links its guide. The backend contract behind it is in [Plugin contract](contract.md) and [API and result contract](api.md).

## 🔗 Compatibility check

Frontend compatibility first resolves the exact service code and contract version in the generated contract map. It then compares:

- the schema fingerprint;
- `descriptor.ui.component_key`;
- the string SemVer `descriptor.ui.version`;
- the operation set.

The request separately pins the live `descriptor.implementation_version`; the UI version is never inferred from it.

## 🧩 Compiled renderer registrations

`registry.ts` accepts only source-owned literal component imports. A registration repeats the service code, contract version, component key, and UI SemVer, and must agree with the generated contract before it can bind a catalogue descriptor.

- Duplicate code/version registrations, cross-tool component-key collisions, missing registrations, and mismatches stay unavailable.
- A server descriptor never becomes an arbitrary module URL.
- Incompatibility never falls back to a generic generated financial form.

The compiled registry holds two registrations, both at contract version `2.0.0`:

| Service | Component key | UI version | Lazy import |
|---------|---------------|------------|-------------|
| `pac_allocator` | `pac-allocator` | `2.0.0` | `frontend/src/lib/features/tools/pac-allocator/planner/PacPlannerTool.svelte` |
| `portfolio_rebalancer` | `portfolio-rebalancer` | `1.0.0` | `frontend/src/lib/features/tools/portfolio-rebalancer/RebalancerPlannerTool.svelte`, which sets the Rebalancer profile and mounts the same planner shell (`pac-allocator/planner/PlannerShell.svelte`) |

With these registrations both catalogue cards open a Tool, at `/tools/pac_allocator` and `/tools/portfolio_rebalancer`.

- A compatible catalogue descriptor without a registration resolves as unavailable with `renderer_missing`, while its backend service stays listed in the catalogue.
- A custom component owns domain-specific input and result presentation; the backend owns the calculation.
- A descriptor and schema do not make a service usable until its generated contract and compiled renderer registration are present and compatible.

## 🚫 Unavailable reasons

`resolveToolRenderer` returns either a `ready` binding or one `unavailable` reason. The hub card (`ToolsHub.svelte`) and the Tool host (`ToolHost.svelte`) then show that reason's `unavailableMessage` (`presentation.ts`, keys under `tools.availability.*`) instead of a link or a mounted renderer, so no calculation can start:

| Reason | Source | Cause | Message key |
|--------|--------|-------|-------------|
| `tool_not_installed` | `inspectToolCompatibility` | The code is neither in `items` nor in the `unavailable` summaries, for example a stale `/tools/<tool_code>` URL. | `notInstalled` |
| `tool_unavailable` | `inspectToolCompatibility` | The backend lists the code only as an `unavailable` summary. | `backendUnavailable` |
| `contract_not_compiled` | `inspectToolCompatibility` | No generated contract exists for that code and `contract_version`. | `incompatible` |
| `schema_mismatch` | `inspectToolCompatibility` | The live schema fingerprint differs from the generated one. | `incompatible` |
| `ui_mismatch` | `inspectToolCompatibility` | `ui.kind`, `ui.component_key`, or `ui.version` differs from the generated contract. | `incompatible` |
| `operation_mismatch` | `inspectToolCompatibility` | The descriptor's operation set differs from the generated one. | `incompatible` |
| `renderer_missing` | Renderer registry | The contract is compatible, but no compiled registration exists. | `rendererMissing` |
| `renderer_registration_invalid`, `renderer_collision` | Renderer registry | A registration disagrees with its generated contract, repeats a code/version, or shares a component key with another tool. | `rendererInvalid` |

The hub counts the two failure families separately in one banner: backend `unavailable` summaries, and descriptors whose interface is unavailable or whose compiled module failed to load. It points to **Settings → About → Plugin diagnostics**, where `ToolAboutPanel.svelte` resolves the same reasons per service. An empty `items` list renders the **No tools available** state.

## 🔒 Privacy in a renderer

A renderer that shows money, holdings, or rates follows the privacy masking contract:

- money only through the shared currency formatters (`formatCurrencyAmountPlain`, `formatCurrencyAmountHtml`) with an explicit `sensitivity`;
- held quantities through `maskableQuantity`;
- rates and percentages explicitly `public`;
- `—` for a missing value.

See [Contract for Tool renderers](../../../frontend/state/app-state/privacy-masking.md#tool-renderer-privacy-contract).

## 🏷️ Version labels

| Where | Label |
|-------|-------|
| Tools hub card (`ToolsHub.svelte`) and opened Tool header (`ToolHost.svelte`) | `Backend/API <contract_version> · UI <ui.version>` |
| **Settings → About → Plugin diagnostics** (`ToolAboutPanel.svelte`, with its nested `ToolDiagnosticsPanel.svelte`) | `Version: <contract_version>` per service |

No screen renders `implementation_version`. It exists only in API payloads: the catalogue and diagnostics descriptors, the pin of every compute item, and the identity of every result. The client pins it per request and checks it on each result (`client.ts`). It identifies the deployed implementation, not the frontend contract users need to match.

## 📖 Documentation links

Use `DocsLink` for documentation destinations. It builds `/mkdocs/` URLs from the current language and a relative path rather than forcing English. For an EN-only destination, a caller can supply an existing localized destination through `localizedFallbackPath`; the helper selects that fallback for non-English languages. It does not discover missing pages automatically.

The hub card, the Tool header, and both About panels pass `descriptor.documentation.path` through `toolDocumentationPath` (`presentation.ts`):

- It accepts only `/`-separated segments of letters, digits, `-`, and `_`, with an optional trailing slash.
- It refuses a `mkdocs/` or language prefix (`en/`, `it/`, `fr/`, `es/`). A refused path shows **Documentation link unavailable** instead of a link; the diagnostics list simply omits it.
- `DocsLink` then opens `/mkdocs/<path>` in English or `/mkdocs/<lang>/<path>` in another language, in a new tab and without a `localizedFallbackPath`, so a Tool guide opens in the app's current language.

!!! example "A Tool guide in Italian"

    A descriptor declares `documentation.path` `user/tools/my-tool/`. With the app in Italian, the link opens `/mkdocs/it/user/tools/my-tool/`; in English, `/mkdocs/user/tools/my-tool/`. A path `en/user/tools/my-tool/` is refused and shows **Documentation link unavailable**.

Keep submitted financial data out of documentation URLs, logs, and HTML attributes. Documentation metadata identifies a page and its version, not a scenario transport channel.
