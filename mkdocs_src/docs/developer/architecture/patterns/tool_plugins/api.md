---
title: Tool API and result contract
description: Tool routes, batches and outcomes, error codes, progress phases, the pause between two rounds, process-local diagnostics, and the JSON and codec-generation boundary.
---

# 🌐 API and result contract

How a caller reaches a Tool: the routes, the batch and its per-item outcomes, the error codes, the progress stream and its pauses, diagnostics, and the JSON rules shared with the generated frontend codecs.

## 🚪 Routes

The route module declares handlers on a `/tools` router. `api/v1/router.py` includes that router, and `main.py` mounts the API v1 router with `API_V1_PREFIX`. The Tool API paths are:

| Method and path | Purpose |
|-----------------|---------|
| `GET /api/v1/tools/catalog` | Catalogue version `"2"`, effective policy, one full descriptor per healthy service, and coarse unavailable summaries. |
| `POST /api/v1/tools/compute` | One heterogeneous batch of atomic calculation items. |
| `POST /api/v1/tools/compute/stream` | The same batch and the same answer, streamed as JSON lines: progress messages, then the result line ([Progress phases](#progress-phases)). With `?pausable=true`, a resumable calculation may pause between two rounds. |
| `POST /api/v1/tools/rounds/{execution_id}` | The user's answer to a paused calculation: `continue` or `enough` ([Rounds and pause](#rounds)). |
| `GET /api/v1/tools/diagnostics` | Sanitized, read-only diagnostics for the API process handling the request. |

**All five handlers depend on `get_current_user`. Diagnostics does not require an administrator.** The same dependency rejects a disabled account with `401`, so catalogue, compute (plain and streamed), round answers, and diagnostics share one active-account boundary.

At startup, the application initializes the catalogue with `await asyncio.to_thread(ToolPluginRegistry.get_snapshot)`. This is discovery, not worker prewarming. The lifespan wraps its serving `yield` in `try/finally` and awaits `shutdown_tool_executor()` on exit.

## 📦 Batches and outcomes

A request carries `request_id` and one to four items. Each item includes:

- A distinct `correlation_id`.
- `tool_code`, `contract_version`, `implementation_version`, and `schema_fingerprint`.
- Its own JSON `parameters`, allowing different Tools and operations in one batch.

`ToolExecutor.compute` gathers one task per input item in submission order and retains `request_id`; `_identity` copies each item's correlation and version pins into its result. The DTOs also enforce distinct correlations and bounded arrays; those checks alone do not establish input-to-response order or cardinality.

### ✅ Success and error

- Results discriminate on `status`: `"success"` carries `result`, `"error"` carries `error`. These payloads are exclusive.
- A success requires `execution_id`; a failure can have no execution identifier when execution never started.
- Before queueing an item, the executor compares its `contract_version`, `implementation_version`, and `schema_fingerprint` with the live definition. A stale pin returns a per-item `version_mismatch` without starting a worker: a compatibility error, not a result for the submitted scenario.
- The child rechecks all four Tool identity fields against its own discovered definition.

`success_count` and `failed_count` count **platform outcomes**, not domain readiness. A valid domain response such as `invalid` or `needs_input` can be a platform success. Likewise, a domain's initial-valuation `ready` status must not be presented as proof of trade feasibility or an optimized plan.

## 🧯 Error boundaries

| Area | Platform error codes |
|------|----------------------|
| Lookup and availability | `unknown_tool`, `tool_unavailable`, `version_mismatch`, `service_unavailable` |
| Parameters | `invalid_parameters`, `input_limit_exceeded` |
| Admission and waiting | `queue_full`, `queue_timeout` |
| Execution | `execution_limit`, `execution_timeout`, `memory_limit`, `worker_crashed`, `execution_failed` |
| Output | `invalid_output`, `output_limit_exceeded` |
| Termination | `cleanup_failed` |

A crash, hard timeout, memory-limit breach, invalid output, or failed cleanup is a platform failure. Do not turn it into a domain answer such as “infeasible” or “needs more input.”

### 🚧 Whole-request errors

Transport failures are distinct from per-item results. The route rejects malformed JSON, duplicate object keys, and nonfinite numbers as invalid requests. It bounds received bytes, sanitizes envelope validation failures, and applies request deadlines.

| Answer | When |
|--------|------|
| `400` | Invalid JSON. |
| `413` | Oversized input. |
| `422` | Invalid envelope. |
| `429` | A top-level `queue_full` execution error. |
| `503` | Any other raised execution error, and request deadline failures. A body that has not fully arrived in time has its own detail, `request_not_received` ([Request deadlines](isolated_execution.md#request-deadlines)). |

Admission is decided once per batch, before any item task exists (`ToolExecutor._admit`):

- A batch that would exceed the batch, process, or per-principal capacity — including a second concurrent batch from the same principal — is refused whole with `queue_full`.
- A closed, non-POSIX, or fully quarantined pool refuses it with `service_unavailable`.

### 🧾 Per-item errors and retry

Per-item `ToolError` exposes a code, `retryable`, and bounded validation issues. The sanitizer omits input values, validator context, URLs, and raw messages. It returns at most 32 issues, each with at most 16 safe path segments; `issue_count` retains the total issue count.

The platform sets `retryable=True` only on `queue_full`, `queue_timeout`, `execution_limit`, `execution_timeout`, `version_mismatch`, and a `service_unavailable` raised by the supervisor.

- Every other platform code carries `retryable=False`, and so do the `service_unavailable` of the child's non-POSIX guard and that of a Tool whose required [setting](contract.md#settings) has no value.
- A plugin's own `ToolExecutionError` keeps the flag it was raised with.
- Renderers read this flag to decide whether to offer a retry: the planner's `ToolErrorPanel.svelte`, shared by both Tools, shows **Retry** only when it is set.

### 🔌 Client disconnection

The handler watches for client disconnection and cancels the awaited computation task. The executor propagates cancellation to item tasks and signals owned jobs; tickets and cleanup callbacks govern capacity release. Cancellation alone is not evidence that physical cleanup has completed.

## 📶 Progress phases {: #progress-phases }

A long calculation can tell the page which phase it is in. Progress is a side channel: it never changes the result, and a message the platform does not accept is dropped, never a failure.

```mermaid
flowchart LR
    C["compute()"] -->|report_progress| W["worker frame"]
    W -->|pipe| P["executor check"]
    P --> L["ToolComputeProgress"]
    L -->|NDJSON line| F["frontend"]
```

### 📝 Declaring

- An operation lists its phases, in order, in `ToolOperationPolicy.progress_phases` (`backend/app/schemas/tools.py`).
- Each name follows the Tool code format, at most 32 characters, declared once. An operation declares at most `TOOL_MAX_PROGRESS_PHASES` (16) of them, and none by default.
- `effective_operation` copies the list into the effective policy, so the catalogue publishes it.
- The planner's `plan` declares `validate`, `model`, `search`, `verify`, `report` (`PLANNER_PHASES`, explained on the [planner engine](../../../backend/pac_allocator/tool_envelope.md#progress) page); `preview` declares none.

### 📣 Reporting

Inside `compute`, call `context.report_progress(phase, step=None, total=None)`.

- A message is a phase name and at most two optional whole counts, «step of total»: never a datum of the scenario or of the result, never a percentage.
- The call never blocks, raises, or slows the calculation, and without a channel it does nothing.

### 🚦 Bounds along the way

| Stage | Rule |
|-------|------|
| **Child** | `PipeProgressReporter` (`worker.py`) writes a progress frame on the worker's response pipe, between `ready` and the result frame. It stops after `CHILD_PROGRESS_FRAME_CAP` (64) frames per round and as soon as `compute` returns. A frame is at most `PROGRESS_FRAME_MAX_BYTES` (256 bytes, `wire.py`). A process forked from the worker sends nothing. |
| **Parent** | `_accept_progress` (`executor.py`) forwards a frame only when it has the exact shape, its phase is on the operation's list, its counts are whole numbers of at least 1 with `step ≤ total` (a `total` needs a `step`), and it is new. It checks that the phase is declared, not the order. |
| **Parent cap** | Each item forwards at most `TOOL_PROGRESS_MESSAGE_CAP` (50) distinct `(phase, step, total)` messages per round; a repeat is dropped. |
| **Message** | Each accepted message becomes a `ToolComputeProgress`: `kind: "progress"`, the item's `correlation_id`, `phase`, `step` and `total`. It reaches the listener before that item's result. A listener that fails is logged and never fails the calculation. |

### 📡 Transport

`POST /tools/compute` carries no progress. `POST /api/v1/tools/compute/stream` takes the same request, with the same admission, deadlines, cancellation, and result, and answers `application/x-ndjson`:

- one `ToolComputeStreamLine` per line: `{"kind": "progress", …}` messages, then `{"kind": "result", "response": …}`, whose `response` is the `ToolComputeBatchResponse` that `/compute` returns;
- until the first line, a refusal stays a plain HTTP answer (`429` for `queue_full`, `503` otherwise), and a disconnect answers `499`;
- once lines flow, a deadline, an unexpected failure, or a result line over `max_response_bytes` ends the stream **without** a result line, and the client reads that as a broken answer.

The GZip middleware excludes the media type (`MIDDLEWARE_STACK`, `platform/middleware.py`). The response asks proxies not to transform or buffer it (`Cache-Control: no-cache, no-transform`, `X-Accel-Buffering: no`).

### 🖥️ Frontend

- `runTool` (`client.ts`) uses the streaming route when the caller passes `onProgress` or `onRound`, and `/compute` through Axios otherwise.
- `postComputeStream` (`computeStream.ts`) reads the body with `fetch` and its `ReadableStream`. It skips a progress line that fails validation and a line of an unknown kind, returns at the result line, and treats a stream that ends without one as `invalid_response`.
- It sends `?pausable=true` only when the caller passes `onRound`, as the planner does ([On the page](#rounds-frontend)). Without it, the calculation has one round.
- It does not retry on `/compute`. If a proxy still buffers the answer, every line arrives together at the end: the result is the same and only the progress comes late.
- Until a phase arrives, the planner's waiting panel (`BusyPanel.svelte`) keeps its generic wait message beside its elapsed-time bar. When phases arrive, it shows the latest declared phase and its position in the declared list. The `step`/`total` counts are not shown: they only tell [which turn the searches are in](../../../backend/pac_allocator/tool_envelope.md#progress).

## ⏸️ Rounds and pause {: #rounds }

A [resumable](contract.md#rounds) calculation can show the best answer it has, wait, and go on searching from where it stopped. The page asks for it with `POST /tools/compute/stream?pausable=true`. Only a batch of **one** item may pause; without the flag, and on `/compute`, the calculation has one round.

```mermaid
sequenceDiagram
    participant P as Page
    participant A as API
    participant W as Worker
    P->>A: compute/stream?pausable=true
    A->>W: job
    A-->>P: progress …
    W->>A: the round's result
    A-->>P: round
    P->>A: rounds/{execution_id}: continue
    A->>W: go on, new deadlines
    A-->>P: progress …
    W->>A: the round's result
    A-->>P: round
    P->>A: rounds/{execution_id}: enough
    A->>W: stop
    A-->>P: closed (accepted)
    A-->>P: result
```

### 📨 The lines of a pausable stream

| `kind` | Carries | When |
|--------|---------|------|
| `progress` | As above. | While a round searches. |
| `round` | `result`, a whole `ToolComputeSuccess` with its `execution_id`, and `answer_within_ms`. | A round has ended and the calculation is paused. |
| `waiting` | Nothing. | After 10 s of silence, in a pause or in a search, so that no proxy takes the stream for a dead connection. |
| `closed` | `correlation_id` and a `reason`. | The calculation searches no more, for a cause from outside the search. |
| `result` | The `/compute` answer. | Always the last line. |

- After `closed`, `result` carries the last result the calculation delivered, whatever ended it: a later round that fails never loses it.
- A search that ends by itself sends no `closed`: `result` carries its final answer.
- A failure before the first round is a per-item error, as on `/compute`.

### 🏁 Why it was closed

| `reason` | Cause |
|----------|-------|
| `accepted` | The user answered `enough`. |
| `unanswered` | Nobody answered in time. |
| `yielded` | Another calculation needed its lane. |
| `replaced` | The same user started a new plan. |
| `memory` | Its memory was near or over the limit. At the end of a round, this `closed` line comes without a `round` line, and `result` shows the plan. |
| `failed` | The round after the shown one failed, or the paused worker ended. |
| `server_stopping` | The server was asked to stop, during the pause or during a round after the shown one. |

When each one applies is in [The paused state](isolated_execution.md#paused-state).

### 💬 Answering

`POST /api/v1/tools/rounds/{execution_id}` takes `{"answer": "continue"}` or `{"answer": "enough"}` and echoes both values. The `execution_id` is the one of the `round` line, and the lines that follow arrive on the stream that is already open.

`409` with the code `not_paused` is the one answer when nothing can be done: an unknown calculation, another user's, one that is not paused, or one already decided. It changes nothing, and the plan on the page stays valid.

**The open stream keeps the calculation alive.** When the client closes it, the calculation ends.

### 🖥️ On the page {: #rounds-frontend }

`runTool` (`client.ts`) takes three listeners and resolves once, with the last result:

| Option | Receives |
|--------|----------|
| `onProgress` | Each progress message of the item. |
| `onRound` | Each paused round: its `result`, checked and decoded like a final one, `metrics`, `executionId`, `answerWithinMs`, and `answer()`. Passing it is what asks for the pause. |
| `onClosed` | The server's `reason`, before the result. |

- **`answer('continue' | 'enough')`** posts the answer. It resolves to `false` on a `409`; any other failure rejects.
- **The client timeout follows the calculation** (`postComputeStream`). Every round has the whole `client_timeout_ms`: it restarts when `continue` is accepted, or at the next round's first progress line.
- **During a pause** the client waits `answer_within_ms` plus 15 s (`ROUND_ANSWER_MARGIN_MS`), so that the server, which closes an unanswered pause itself, speaks first.

In the planner, `PlannerRun` (`pac-allocator/planner/run.svelte.ts`) puts each round's plan on screen at once, and nothing that ends the search later removes it. `SearchPause.svelte` asks, and `SearchClosed.svelte` says why the search ended:

- two reasons are the page's own, never sent by the server: `configuration`, when the user went back to the draft or changed it and the page closes the stream, and `connection_lost`;
- `connection_lost` is a shown plan whose connection dropped: reading the answer fails or it ends without its result (`ToolClientError.connectionLost`), or the answer to a pause meets a network failure;
- any other failure after a shown plan, a timeout included, reads as `failed`;
- `accepted` shows no line. «This is fine» during a further round has no pause to answer, so it closes the stream.

## 🔬 Process-local diagnostics

`ToolDiagnosticsResponse` has `scope="api_process"`, an opaque runtime identifier, the effective policy, loaded descriptors, sanitized registration failures, and a pool snapshot.

- **Pool fields** report availability, active, queued, pending, degraded lanes, completed, and failed counts.
- They describe one API process, **not global deployment capacity**.
- The catalogue exposes only coarse unavailable summaries; diagnostics adds safe filenames (`<name>/plugin.py` for a plugin folder) and bounded failure reasons.

### 🔢 What the counters mean

- `_item_finished` increments `completed` for every tracked item task that reaches a terminal state, including cancellation or an exception.
- `failed` is the subset without a platform-success result, not an additional disjoint total.
- The counters can advance while physical cleanup remains outstanding; `completed` does not certify process termination or released capacity.
- Both start at zero when `get_tool_executor()` lazily creates the process-local executor, normally on the first Tool request the process serves. With `LIBREFOLIO_IDLE_SUSPEND_MODE=fly`, the idle monitor's `tools` busy check can ask first.
- They count the items of every principal: they are neither installation-wide totals nor a per-user history.

Diagnostics must not expose submitted scenarios, results, cookies, raw traces, or logs. It is not a probe, reset, repair, or other mutation interface.

## 🔤 JSON and generation boundary

`wire.py` validates values before encoding: string keys, JSON-compatible values, finite numbers, valid Unicode scalars, and bounded nesting. Surrogate code points are rejected rather than replaced.

Encoding produces compact UTF-8 JSON with sorted keys, `ensure_ascii=False`, `allow_nan=False`, and compact separators. Limits are measured in **encoded bytes during encoding**, not characters. Parsing rejects duplicate keys and nonfinite values; `decode_json` also validates the decoded value.

The API's envelope check deliberately excludes heterogeneous parameter contents from its early string validation. Per-item parameter validation keeps its own error boundary instead of turning every invalid parameter string into an envelope error.

### 🛡️ Validation is a gate, not a rewrite

Before dispatch, validation must not rewrite the scenario. Preserve the original parameter values, text, and explicit choices rather than replacing them with a validator's transformed or default-populated output.

Canonical encoding can change whitespace and key order; it must not change the scenario. Inside the child, `_validated_input` builds the typed model and checks that its operation still matches the original JSON operation.

## ⚙️ Generation requirements

`schema_export.py` roots the real registry adapters in a **build-only OpenAPI 3.1 document with `paths: {}`**. It emits one manifest entry per `(tool_code, contract_version)` service identity with the schema fingerprint, `componentKey`, `uiVersion`, operation names, and separate validation/serialization schema roots. This is a build artifact, not a runtime schema endpoint.

`frontend/scripts/generate-tools-client.mjs` validates that manifest, generates strict Zod transport and service codecs, and publishes `generated-tools.ts` with `tool-contract-map.generated.ts` as one generation.

- The literal map is keyed by service code and contract version and points to that service's input/output codecs.
- `implementation_version` is intentionally not a renderer or codec key. The client reads it from the live descriptor and pins it separately in every compute request.

Cross-language acceptance must match for valid inputs, valid outputs, and error envelopes:

- Reject unknown fields in nested models, not only at the envelope boundary.
- Validate Unicode scalar content before canonical JSON or dispatch.
- Apply string bounds in Unicode code points, not JavaScript UTF-16 `length`.
- Do not send transformed/defaulted validation output in place of the caller's original scenario.
- Preserve discriminators, correlation identifiers, versions, fingerprints, and exclusive success/error shapes.

Do not maintain a second handwritten I/O contract beside the Pydantic models. Canonical encoding is not evidence of request deduplication: deduplication remains disabled.
