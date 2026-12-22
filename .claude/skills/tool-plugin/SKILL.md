---
name: tool-plugin
description: "Use this skill when creating, extending, or reviewing a LibreFolio atomic Tool plugin (backend/app/services/tool_plugins/). Covers Pydantic contracts, isolated execution, compiled UI binding, diagnostics and generated codecs."
---

# Atomic Tool plugins

Use when adding or changing a Tool plugin, not an Asset/FX/BRIM provider.

## Read the actual contract first

- `backend/app/services/tools/base.py`
- `backend/app/schemas/tools.py`
- `backend/app/services/tools/registry.py`
- `backend/app/services/tools/schema.py`
- `mkdocs_src/docs/developer/architecture/patterns/tool_plugins/` (`index.md`, `contract.md`, `api.md`, `isolated_execution.md`, `frontend.md`)

Code is authoritative. Never turn an old plan or a successful test-only fixture into
a claim that the real Tool is integrated.

Rules every plugin family shares (folder, imports, registry, labels, settings, financial math, versions): `.claude/rules/backend-plugins.md`.

## Model and compute boundary

1. Define actual Pydantic input/output models in the appropriate schema module.
   All nested models forbid extra fields. A strict model or a required-discriminator
   union is supported; a free-form schema dictionary is not a plugin contract.
2. Require `operation` explicitly, without a default, and declare the matching
   `ToolOperationPolicy` entries. Do not advertise unfinished operations.
3. Derive the packaged plugin from `ToolPlugin` and declare a nonempty
   `services: tuple[ToolService, ...]`. Every public service owns its stable
   `tool_code`, metadata, policies, `input_type` and `output_type`, including the
   actual annotated output union when applicable.
4. Implement synchronous `compute(tool_code, parameters, context)` and dispatch only
   the declared service/model combinations. Forward `context.checkpoint` into reusable
   pure numerical kernels rather than importing the Tool runtime there.
   Common financial math (returns, FX conversion, valuation, weights) comes from its one home,
   `backend/app/services/financial_math/`, never from a local copy; the tool's own algorithm stays in the plugin.
5. Return a complete model. Output is serialized and revalidated at the process
   boundary; unchecked `model_construct` is not a validation bypass.

The API authenticates the caller. The worker receives no principal, DB session,
provider client, request, cookie or ambient portfolio authority. Collect every
required datum through authorized domain APIs before submitting the item.
No financial writes, live provider fetch, broker order or service-layer lookup belongs
inside a current Tool computation.

## Static declaration and discovery

Put the thin wrapper in its own folder, `backend/app/services/tool_plugins/<name>/`
(`__init__.py` with the docstring only, `plugin.py` with the code), and register it with
`@register_plugin(ToolPluginRegistry)`. Reuse this registry specialization; do not
introduce another discovery system. Import and patch from `….<name>.plugin`.

`contract_version` and `implementation_version` belong to the packaged plugin and are
shared by its services. A plugin may expose one or more complete public calculations;
each becomes an independent catalogue card/route/compute identity. Do not use a mode
selector to disguise separate services.

Required metadata for every `ToolService`:

- Stable lowercase `tool_code`.
- Plain `name`/`description`, optional `name_i18n_key`/`description_i18n_key`, whose texts live
  in the plugin's own `i18n/` (`./dev.py i18n add … --into tool_plugins/<name>`); the tool's
  UI vocabulary stays in its catalogue subsystem (e.g. `pac-allocator`, `portfolio-rebalancer`: the feature folders that hold an `i18n/`).
- Category and compiled icon key.
- `ToolUIDescriptor(kind="custom", component_key=..., version="x.y.z")`. UI version
  is an independent SemVer compatibility contract, not the plugin implementation
  version.
- `ToolDocumentation(path=..., version=...)`, relative to the MkDocs root.
- A nonempty tuple of operation policies.
- Real Pydantic `input_type` and `output_type`.

Initialization takes no user parameters and is attempted once. Never recover a
constructor `TypeError` by silently trying another signature.

Do not compute, fetch data or run a self-test at import/registration. Claims remain
private until discovery finishes. The registry expands each plugin claim into its
declared services. Import failures and invalid declarations are quarantined; every
distinct claimant of a colliding service code loses. Re-registering the same class
object is not a new claimant.

Pydantic is the source and validator; no additional `jsonschema` dependency is needed.
Published schemas are derived from the TypeAdapters, use resolved local references
and must fit the supported export profile. Do not provide handwritten replacement
input/output JSON Schema.

## Atomic execution and resources

Each accepted compute item has its own job, even when two parameter sets are equal.
There is no physical deduplication or cross-user/request result cache.

Jobs run concurrently within the declared capacity. Queue time starts at the same
batch admission origin; it is not renewed for each execution wave. Hard time includes
cold process start/import, validation, computation and output work.

Child processes and threads are allowed only inside the owned job's cleanup domain.
They must not detach or survive job completion. Cleanup applies to success, failure,
timeout, observed disconnect and shutdown. A live/unreaped descendant is not a
successfully released execution slot.

Report financial availability through the domain output. Execution limits, crashes,
invalid output and failed cleanup are platform errors, never fabricated infeasibility
or a zero-valued result. Aborting the HTTP request stops client waiting; it is not a
server cancellation acknowledgement.

Metrics belong to the platform envelope: measured queue/startup/compute/output/
execution/cleanup and item/batch elapsed durations. Missing observations remain null.
Do not add timing fields to a numerical result or sum parallel job times into latency.

## Progress phases

A long calculation may tell the page which phase it is in. Declare the phases, in order, on the operation policy:
`ToolOperationPolicy.progress_phases` (`schemas/tools.py`; at most `TOOL_MAX_PROGRESS_PHASES` = 16, names
`^[a-z][a-z0-9_]*$` of at most 32 characters, each once). An operation that reports nothing declares none.

Inside `compute()`, call `context.report_progress(phase, step=None, total=None)` before each phase (`tools/base.py`).
Pass the context's function down to a pure engine as an optional callable; never import the Tool runtime there.

- A message is a declared phase name and at most two whole counts (`step` of `total`): **never a datum of the
  scenario or of the result, never a percentage.**
- It never blocks or raises. The platform drops what it does not accept: an undeclared phase, bad counts, a repeat,
  anything past the caps of a round (64 frames from the child, `CHILD_PROGRESS_FRAME_CAP` in `worker.py`; 50 messages per item,
  `TOOL_PROGRESS_MESSAGE_CAP` in `executor.py`). Keep the reports few: one per phase and per named stage, never one per
  loop iteration.
- `POST /api/v1/tools/compute` is unchanged. The page that wants the phases calls `POST /api/v1/tools/compute/stream`
  (NDJSON: `progress` lines, then one `result` line carrying the `/compute` answer), through `runTool` with
  `onProgress` (`frontend/src/lib/features/tools/client.ts`, `computeStream.ts`). If a proxy holds the answer back,
  every line arrives at the end: same result, late progress; nothing falls back to another route.
- The phase texts are the Tool's i18n keys, `tools.<tool>.progress.<phase>`, in four languages, written whole in the
  renderer (a key composed at run time is one the i18n audit cannot prove; see `BusyPanel.svelte`).

The planner's phases (`validate`, `model`, `search`, `verify`, `report`) are in
`backend/app/services/pac_allocator/progress.py`. Details: the developer page
`tool_plugins/api.md`, «Progress phases»; the planner's own:
`mkdocs_src/docs/developer/backend/pac_allocator/tool_envelope.md`, «Progress phases».

## Rounds and pause

A search that can still improve its answer may show it and wait for «keep searching» or «this is enough». Declare
`resumable=True` on the operation policy (off the wire; the same in every row of `operations_by_usable_cpus`). In
`compute()`, when `context.can_pause`, call `context.deliver_round(result)` with a whole result of the output contract.

- It returns only when the user asked to go on: the context's deadlines are the new round's, so claim a new engine
  window. Every other end raises `execution_limit`: let it out and free the search; the platform answers with the last
  delivered result.
- `can_pause` is False without `?pausable=true`, on `/compute`, and in a batch of more than one item: calculate as if there
  were no rounds.
- Offer a pause only when going on can improve the answer; never show a plan worse than the one already shown.
- **What waits stays in the job's memory and process tree.** From 80 % of the memory limit no pause is offered, and a paused
  job gives its lane up to whoever waits for one. Every way out of the wait frees every child.
- A pause lasts 120 s at most, and each round has the operation's whole limits.
- The pause is guaranteed only with one API process (the Docker image's way).

The planner is the example: `_plan_in_rounds` (`pac_allocator/planner.py`), `SeedRounds`, `PausableSearch`. Details: the
developer pages `tool_plugins/api.md` «Rounds and pause» (the stream's lines, the answer route), `contract.md` «Pausing
between two rounds», `isolated_execution.md` «The paused state».

## Limits by usable CPUs

When an operation's time limits depend on how many CPUs the machine can use (an engine that runs several searches
at once), declare `ToolService.operations_by_usable_cpus`: rows of (fewest CPUs, operations), starting at one CPU and
going up, where a row may change **only the time fields** of the operations (otherwise the registry quarantines the
service with `invalid_operation_policy`). The platform counts the usable CPUs once (`services/tools/cpus.py`: affinity
and cgroup quota) and picks the last row the machine reaches (`catalog.operations_for`), for the catalogue and for
every job. Empty: the declared `operations` hold on every machine. The planner's table: `turns_for` and
`_PLANNER_OPERATIONS_BY_CPUS` in `tool_plugins/pac_allocator/plugin.py`. Details: the developer page
`tool_plugins/isolated_execution.md`, «Rows by usable CPUs».

`deterministic` on an operation policy is a declaration only: the catalogue publishes it, nothing branches on it. It
enables no cache and no shared execution.

## Log lines

Lines logged in `compute()` (`get_logger(__name__)`) reach the server's log through the
worker's pipe, at the server's level, with `execution_id` and `request_id`: at most 200
per job (per round, if it pauses), secrets masked. Log identifiers, counts, timings and states; never the parameters
or personal data. Details: the developer page
`tool_plugins/isolated_execution.md`, «Log lines from the worker».

## Typed client and custom UI

After an authorized API/schema change, use the existing `./dev.py api sync` pipeline.
Export the real bundled model roots and generated code/version-to-codec mapping.
Never write PAC/domain TypeScript fields or a fake endpoint to force schema generation.

Preserve required literals, nested extra-forbid, nullable versus omitted fields and
conditional output shapes. JSON Schema/Pydantic lengths count Unicode code points,
not JavaScript UTF-16 units. Reject lone surrogates before encoding; compact UTF-8
must not repair, normalize or silently shorten raw text. Validate input without sending
default-expanded parser output in place of the original draft.

Register only compiled component imports. Compatibility checks exact code, contract,
schema fingerprint and UI component key/string SemVer (`descriptor.ui.version`); the
request separately pins the live implementation.
An unknown/incompatible renderer is unavailable, not a reason to execute arbitrary
server-provided code or fall back to a generic financial form.

Use the existing `DocsLink` component so links follow the frontend language.
Financial calculations stay in the backend: the renderer only shows what the run returned (`CLAUDE.md`,
decision 1, «Frontend or backend — the pole star»). Guard result application by account
generation, component identity, request sequence and draft revision.

Money in a custom renderer goes only through the shared currency formatters
(`frontend/src/lib/utils/currency/currencyFormat.ts`) with an explicit `sensitivity`:
`personal` for wealth, `public` for prices, rates and percentages. Held quantities go through
`maskableQuantity()`; empty, non-finite or unavailable values render `—` and are never masked.
A renderer that formats money by hand is caught by the privacy gate only when the line carries a
currency token; any other form breaks privacy mode without a red test.

## Settings

A tool may declare `settings_fields` (family `tool`): personal (`user`) or instance (`system`) fields, **never secret**.
The values are keyed by the **tool code** of each service. The parent resolves them for the user who asks
(`services/tools/settings.py`) and the job carries them to the worker; `compute()` reads `self.settings.get("key")` and still
touches no database. A required field without a value makes that item `service_unavailable` before any worker starts. Details and
a worked example: `mkdocs_src/docs/developer/architecture/patterns/plugin_settings/index.md#tool-field`.

## Completion evidence

- New or repaired tests go through `test-author`; follow actual runner ownership.
- MkDocs pages go through `docs-writer`; English sources and explicit translation workflow.
- Verify authorized-user diagnostics without exposing scenarios, traces or credentials.
- Exercise the real plugin through catalog, compute, worker, codec and its approved UI.
- Test exact correlation/order/cardinality and failure isolation, not global DB counts.
- Respect shared server/codegen/build/i18n/runner leases; isolated worktrees do not isolate runtime.
- Do not mark a real pilot complete using an empty registry or a disposable demonstration plugin.
