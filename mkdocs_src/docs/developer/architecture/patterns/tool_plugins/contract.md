---
title: Tool plugin contract
description: What a Tool package declares — metadata, Pydantic models and operations, synchronous compute, settings, discovery, folder and translations.
---

# 🧩 Plugin contract

What a Tool package declares and how the registry turns it into published services. The platform around it is in [Tool plugins](index.md).

## 🏷️ Metadata

The packaged plugin and its public services are distinct contract levels. `ToolPlugin` owns the package-wide versions and a nonempty `services: tuple[ToolService, ...]`; each `ToolService` is one complete public calculation.

| Owner | Attribute | Contract |
|-------|-----------|----------|
| Packaged plugin | `contract_version` | String SemVer copied into every service descriptor in the package. |
| Packaged plugin | `implementation_version` | Separate string SemVer for the packaged implementation, also copied into every service descriptor. |
| Packaged plugin | `services` | One to sixteen statically declared `ToolService` values. |
| Service | `tool_code` | Stable identifier matching `[a-z][a-z0-9_]*`, at most 64 characters. |
| Service | `name`, `description` | Required human-readable metadata. |
| Service | `name_i18n_key`, `description_i18n_key` | Optional translation keys, both `None` by default; preserve them in catalogue and frontend integration. Texts live in the plugin's `i18n/` fragment ([Folder and translations](#folder-and-translations)); a missing key falls back to `name` or `description`. |
| Service | `category`, `icon_key` | Required identifiers using the Tool code format. |
| Service | `ui` | `ToolUIDescriptor(kind="custom", component_key=..., version=...)`, with a service-owned string SemVer at `ui.version`. |
| Service | `documentation` | `ToolDocumentation(path=..., version=...)`, pointing to a real documentation destination. |
| Service | `operations` | A nonempty tuple of `ToolOperationPolicy` objects with unique operation names. |
| Service | `operations_by_usable_cpus` | Optional table of `(fewest usable CPUs, operations)` rows; defaults to `()`. See [Rows by usable CPUs](isolated_execution.md#rows-by-usable-cpus). |
| Service | `input_type`, `output_type` | Real Pydantic model types or supported model-union type expressions, used to construct `TypeAdapter` instances. |

### 🔖 Versions

- `contract_version` and `implementation_version` belong to `ToolPlugin`, so every service in one packaged class shares them.
- UI compatibility is independent: each service owns `ToolUIDescriptor.version`, serialized as `descriptor.ui.version`.
- `ui.version` is a SemVer string, not a numeric compatibility flag. It does **not** inherit from or have to equal `implementation_version`, even when their values happen to match.

### 🧮 One package, several services

One package may expose multiple complete service definitions and tool codes:

- the registry expands them independently;
- the catalogue publishes one descriptor per service;
- the frontend renders one catalogue card and `/tools/<tool_code>` route per descriptor;
- compute resolves the submitted `tool_code` to that service's adapters and policy.

These identities share the generic `/api/v1/tools/*` transport routes, not a service-specific backend endpoint.

`PacAllocatorTool` (`contract_version` `2.1.0`, `implementation_version` `2.1.5`) declares two services, each with its own name, description, category/icon, input/output models, UI descriptor, and documentation descriptor:

| Service | `tool_code` | Input / output | `ui.component_key` / `ui.version` | `documentation.path` |
|---------|-------------|----------------|-----------------------------------|----------------------|
| PAC allocator | `pac_allocator` | `PacPlannerRequest` / `PacToolOutput` | `pac-allocator` / `2.0.0` | `user/tools/pac-allocator/` |
| Portfolio rebalancer | `portfolio_rebalancer` | `RebalancerPlannerRequest` / `RebalancerToolOutput` | `portfolio-rebalancer` / `1.0.0` | `user/tools/portfolio-rebalancer/` |

Both services declare the same two operations and the same table of rows by usable CPUs:

- `plan` — the optimization, built by `plan_policy`;
- `preview` — the numbers the screen shows before a calculation, `_PREVIEW_POLICY`.

The synchronous dispatcher resolves on the service code **and** the declared operation, not on the shape of the submitted parameters, so the two services cannot confuse their model pairs. What each operation computes is on the [planner engine](../../../backend/pac_allocator/tool_envelope.md#tool-envelope) page.

### 🔗 Component keys and documentation paths

A `component_key` is an identifier for a source-owned compiled renderer, not a module URL. The descriptor alone does not prove that the frontend bundle contains a compatible registration.

Documentation paths are relative, extensionless documentation routes. They cannot start with `/` or `mkdocs/`, contain empty interior segments, `.` or `..`, or include a URL, query, fragment, or escape. Documentation has its own semantic version; it is not the schema fingerprint.

## 🧱 Models and operations

Pydantic types are the canonical source for both validation and published schemas:

- Every `BaseModel`, including nested models, must forbid extra fields. The schema check walks the adapter's core schema; validating only the outer model is insufficient.
- Each schema root must resolve to an object with `additionalProperties: false`, or a union of such model roots. Use a discriminated model union when operations have different input shapes.
- Every input root must require an `operation` string literal or literal enum. It must have **no default**.
- The complete set of input operation values must exactly match the declared policies. Neither an undocumented operation nor an unreachable policy is accepted.
- Input and output validation use the real adapters. Do not substitute handwritten JSON Schema or handwritten TypeScript transport types.

`ToolOperationPolicy` declares:

| Field group | Contract |
|-------------|----------|
| Purity | `pure=True` is required; `deduplication` is fixed to `"none"`. |
| `deterministic` | A declaration only: `effective_operation` copies it into the effective policy and the catalogue publishes it, but no backend or frontend code branches on it. It enables no caching or shared execution. |
| Byte limits | Input and output bytes. |
| Time budgets | Queue, engine, soft, hard, cleanup, request, and client. |
| Memory | A per-job memory limit. |
| `progress_phases` | Optional ordered phase names ([Progress phases](api.md#progress-phases)). |
| `resumable` | `False` by default. The calculation can pause after a round and go on ([Pausing between two rounds](#rounds)). The catalogue does not publish it, and every row of `operations_by_usable_cpus` must repeat it. |

The platform clamps every limit and budget ([Supervisor and budgets](isolated_execution.md#supervisor-and-budgets)).

## ⏱️ Synchronous computation

Implement synchronous `compute(tool_code, parameters, context)` and return a complete `BaseModel` result belonging to the selected service's output contract. Dispatch only declared service-code and input-model combinations. Coroutine implementations are rejected during definition validation.

The class must be constructible with no arguments. Discovery checks this with signature binding, without constructing the plugin. Worker construction is a single attempt; the Tool registry's instance helper likewise does not retry a constructor after `TypeError`.

### 🧭 The execution context

`ToolExecutionContext` contains an execution identifier, monotonic soft and hard deadlines, a cancellation callback, the effective `engine_timeout_ms`, an optional progress channel behind `report_progress` ([Progress phases](api.md#progress-phases)), and an optional round channel behind `can_pause` and `deliver_round` ([Pausing between two rounds](#rounds)).

The soft deadline gives `compute` its own time: it counts from right before the call, not from the worker's start ([From when the budgets count](isolated_execution.md#budget-start)).

Call **`context.checkpoint()` without arguments** at bounded intervals. It raises `ToolExecutionError("execution_limit", retryable=True)` when cancellation is observed or the soft deadline has elapsed. It is cooperative: it does not itself terminate a process at the hard deadline.

### 🔧 Claiming an engine window

A calculation that hands its work to a long-running engine, such as a solver, first claims one engine window, and one more for each further round: `context.claim_engine_window(post_engine_reserve_ms=...)`.

- The claim runs a checkpoint, then raises the same `execution_limit` error unless the remaining soft window still holds the engine budget plus the reserve the caller needs for its own post-processing.
- It returns a `ToolEngineWindow` whose `deadline` and `timeout_ms` the engine must honour.
- For `plan`, `PacAllocatorTool` gives the planner the whole `window.timeout_ms` as the window of its search turns, and `min(30 s, window.timeout_ms)` as the limit of each search ([The plan's time limits](../../../backend/pac_allocator/tool_envelope.md#time-limits)). `preview` claims no engine window.

!!! example "An engine window that does not fit"

    An operation has 40 s of soft window left and an engine budget of 30 s. It claims a window with a 15 s post-engine reserve: 30 + 15 = 45 s does not fit in 40 s, so the claim raises `execution_limit` instead of starting a search it could not finish.

### ⏸️ Pausing between two rounds {: #rounds }

A search that can still improve its answer may hand over what it has and ask whether to go on. The operation declares `resumable=True`; inside `compute`, the plugin reads `context.can_pause` and calls `context.deliver_round(result)`.

```python
while True:
    window = context.claim_engine_window(post_engine_reserve_ms=2_000)
    result = search.run_round(window.timeout_ms)
    if search.finished or not context.can_pause:
        return result
    context.deliver_round(result)  # returns only when the user asked to go on
```

- **`can_pause`** is `False` when the caller did not ask for the pause, the batch has more than one item, or the operation is not `resumable`. The plugin then calculates as if there were no rounds.
- **`deliver_round(result)`** takes a whole result of the output contract. The worker checks it as it checks a final one, sends it, and waits.
- **It returns** with the context's deadlines moved to the new round, so `checkpoint` already reads them. Claim a new engine window.
- **Every other end** of the pause raises `execution_limit` there. The platform already holds the result: let the error out, and free the search on the way.
- **What stays in memory** during the wait is the plugin's: it counts towards the job's memory limit.

Offer a pause only when going on can improve the answer. The planner's rule is in [Searching in rounds](../../../backend/pac_allocator/solving.md#rounds); who ends a pause is in [The paused state](isolated_execution.md#paused-state).

A reusable calculation library can accept a no-argument checkpoint callback without depending on Tool types. Constructors, imports, and calculation code respect the same authority and job-lifetime boundaries.

## 🎛️ A Tool's settings {: #settings }

A Tool plugin may declare `settings_fields`, exactly like an asset, FX or BRIM plugin (family `tool`). No shipped Tool declares a field.

- **Scopes.** Personal fields (the user who asks) and instance fields are allowed. A secret field is refused at registration, because a Tool calls no external source.
- **Keyed by tool code.** A plugin that bundles several services gets one independent set of values per service.
- **Delivery.** The core resolves the values in the parent for each batch and delivers them with the job (`ToolWorkerJob.settings`). The worker binds them right after constructing the plugin.
- **Reading.** `compute()` reads `self.settings.get("key")` — never `__init__`, where nothing is bound yet.
- **Defaults.** A field's default must be the behaviour before the field existed.
- **Failures.** A required field without a value ends that item with the non-retryable `service_unavailable` and starts no worker. A declaration the registry refuses quarantines that service with the discovery reason `invalid_settings`.

The rules, a worked example, the delivery path and the tests are in [Plugin Settings → A Field in a Tool Plugin](../plugin_settings/index.md#tool-field).

## 🔎 Discovery and version lifecycle {: #discovery-and-version-lifecycle }

`ToolPluginRegistry` extends `AbstractPluginRegistry`, selects the `tool_plugins` discovery folder, and registers packaged classes with `register_plugin(ToolPluginRegistry)`. Its static declaration is the `services` tuple; publication expands each service into a definition keyed by that service's `tool_code`. Each package is a folder of `tool_plugins/`, whose `plugin.py` discovery loads ([Folder and translations](#folder-and-translations)).

Discovery is transactional:

1. The shared registry discovers modules; Tool registration stages claims attributed to the calling module, not merely to a class's mutable `__module__`.
2. Every packaged claim is expanded into its declared services. Canonical code collisions are collected across all service claims, including claims made by a module whose import subsequently failed.
3. **Every claimant to a duplicate code is quarantined.** There is no first-wins or last-wins selection. Resolution prioritizes `duplicate_code`, then `import_failed`, then definition validation.
4. Claims from failed imports cannot become usable partial registrations. Unrelated healthy definitions remain available.
5. Publication creates a code-sorted, read-only service-definition mapping and a tuple of sanitized failures. New registration claims are closed after publication.

### 🩺 Definition validation

Each expanded definition retains both the packaged class and its `ToolService`. Definition validation checks:

- a concrete `ToolPlugin` class, synchronous computation, and the zero-argument constructor signature;
- real adapters, schema validity, and operation agreement;
- the settings declaration, when the plugin has one (an invalid one quarantines the service with the reason `invalid_settings`; see [A Tool's settings](#settings));
- the service's complete descriptor metadata.

One invalid service is quarantined without hiding a healthy sibling service. The shared registry module imports no domain base class; importing it is not permission for a Tool to import or use provider services.

### 🔐 Schema fingerprint

The schema fingerprint is SHA-256 over canonical JSON containing `input_schema`, `output_schema`, and sorted operation names. It is generated from the schemas, not supplied by a plugin author.

- Input schemas use Pydantic's **validation** mode; output schemas use **serialization** mode. Both include the Draft 2020-12 `$schema` declaration.
- Only resolvable local references are accepted, including discriminator mappings. `$id`, `$dynamicRef`, and `$recursiveRef` are rejected.
- There is no additional `jsonschema` validator dependency: Pydantic and `TypeAdapter` remain the schema source and validators.

### 🏷️ Descriptor versions

The registry constructs each descriptor with package-owned `contract_version` and `implementation_version`, service-owned `ui` and `documentation`, and a generated fingerprint. Keep the four concerns deliberate:

| Field | What it does |
|-------|--------------|
| Schema fingerprint | Detects schema and operation changes. |
| `implementation_version` | Identifies the live packaged code. |
| `descriptor.ui.version` | Selects a compatible compiled UI contract. |
| `contract_version` | Keys the generated contract and codecs, with the tool code. |

None of them is automatic compatibility negotiation or hot replacement.

The catalogue publishes full schemas, including their local definitions and references. It clamps operation limits to the platform policy and reserves output time within the hard deadline. An unusable effective operation policy makes that definition unavailable in the catalogue projection. Effective limit values are not inputs to the schema fingerprint.

## 🗂️ Folder and translations {: #folder-and-translations }

A Tool package is a folder of `tool_plugins/`:

```text
backend/app/services/tool_plugins/
└── pac_allocator/
    ├── __init__.py    ← its docstring and nothing else
    ├── plugin.py      ← PacAllocatorTool, loaded as backend.app.services.tool_plugins.pac_allocator.plugin
    └── i18n/          ← en.json, it.json, fr.json, es.json: tools.pacAllocator and tools.portfolioRebalancer, .name and .description
```

- Registration claims are attributed to that `plugin` module, and a failure is reported under the filename `<name>/plugin.py` (`_safe_filename()` in `backend/app/services/tools/registry.py`, `ToolDiscoveryFailure.filename` in `backend/app/schemas/tools.py`).
- Import and patch the package's names from its `plugin` module: the package re-exports nothing.
- A helper only this Tool uses sits beside `plugin.py` as `_*.py`.
- The layout rules, and the gate that keeps them (`./dev.py test utils gate-plugin-layout`), are in [Plugin Folder Layout](../registry_pattern.md#plugin-layout).

### 🌍 Translations

A service's translation space is exactly its `name_i18n_key` and `description_i18n_key`, and both keys live in the package's fragment. The rest of a Tool's wording belongs to a frontend subsystem of the translation catalogue:

| Keys | Subsystem |
|------|-----------|
| The PAC planner's `tools.pacAllocator.*` | `pac-allocator` |
| The Rebalancer's `tools.portfolioRebalancer.*` | `portfolio-rebalancer` |
| The hub's `tools.*` | `tools` |

Name the folder with `--into` when you add the two keys. Without it, `add` writes a new Tool's keys into the `tools` subsystem, and `./dev.py test utils gate-plugin-i18n-ownership` fails ([A Plugin's Translations](../registry_pattern.md#plugin-translations)). From the repository root:

```bash
./dev.py i18n add "tools.myTool.name" --en "My tool" --it "…" --fr "…" --es "…" --into tool_plugins/my_tool
./dev.py i18n add "tools.myTool.description" --en "…" --it "…" --fr "…" --es "…" --into tool_plugins/my_tool
./dev.py i18n where "tools.myTool.name"   # backend/app/services/tool_plugins/my_tool/i18n/en.json (exists)
```
