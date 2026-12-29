---
title: Tool isolated execution
description: The owned spawn worker of each Tool item, its log lines, descendant cleanup, the supervisor's budgets, the paused state, rows by usable CPUs, and timing metrics.
---

# ⚙️ Isolated execution

Every Tool item runs in its own spawn process, owned by a per-process supervisor from admission to confirmed cleanup. This page covers the worker, the supervisor and its budgets, the pause between two rounds, and the timings an item reports.

```mermaid
flowchart LR
    S["ToolExecutor<br/>(API process)"] -->|spawn + job| W["worker<br/>(own session)"]
    W -->|ready frame| S
    S -->|start ACK, go on, stop| W
    W -->|progress, log, round, result frames| S
    W -.->|may fork| D["descendants"]
    S -->|cleanup: terminate, kill, join| W
    S -->|cleanup| D
```

## 🧵 Worker primitives

`ToolWorkerJob` carries bounded parameter bytes and server-owned identity, deadlines, and limits. It has no principal, database session, or provider handle. Its optional `settings` field holds the `BoundSettings` the parent resolved for the user who asks (`None` for a Tool without fields): plain values only, picklable to the spawn child.

### 🤝 Handshake

`execute_tool_job` is a child-only entry point run in an owned spawn process. It rejects invocation outside a multiprocessing child.

1. On POSIX, the child creates a fresh session with `setsid` and sends a `ready` frame containing execution and process identity.
2. The executor checks the execution identifier, PID, process group, and creation time.
3. Only then does it send the start ACK (`b"\x00"`). Plugin discovery and computation wait for that ACK.

On non-POSIX systems this entry point reports `service_unavailable`; it is not a portable process-containment implementation.

### ▶️ What the child does

Once started, the child:

1. Resolves the definition and verifies the requested versions and fingerprint. `ToolPluginRegistry.load_definition` discovers the plugins and refuses them as the catalogue does, but builds the schemas and the fingerprint of the called Tool alone.
2. Bounds and decodes input, validates it with the input adapter in strict mode, and verifies the operation.
3. Constructs the plugin once, binds the job's settings on it when it carries any (`bind_settings`), and calls synchronous `compute`, with checkpoints around the execution phases.
4. Requires a model result, serializes through the output adapter, encodes bounded JSON, and validates the emitted bytes with the output adapter in strict mode.
5. Checks the hard deadline and cancellation before returning a result frame. Exceptions become sanitized platform failures.

The worker closes its pipe endpoints on exit. **A result frame is not a cleanup acknowledgement.**

## 📝 Log lines from the worker

A spawn child never runs the server's `configure_logging`, so the worker routes its own lines to the parent:

- `route_logs_to_parent` installs one handler. It renders every record as the server does (one JSON object, secrets masked) and sends it as a `log` frame on the response pipe, sharing the progress frames' channel and lock.
- The level is the parent's, carried by `ToolWorkerJob.log_level`.
- The parent writes each line through its own logger, with the same level and logger name and the line's fields. It adds `worker: "tool"`, `worker_logger`, `worker_at` (the child's timestamp), `execution_id` and the request's `request_id`.
- The server's log file keeps a single writer.

### 📐 Rules of the log channel

| Rule | Behaviour |
|------|-----------|
| **Bounded** | At most `CHILD_LOG_FRAME_CAP` (200) lines per job, counted again in each round of a [paused](#paused-state) one; one more line, «Tool worker log lines dropped», counts the rest. A line too long for its frame (`LOG_FRAME_MAX_BYTES`) keeps its head. A malformed frame, or one past the parent's cap, is dropped, never a crash. |
| **Masked** | The job's setting secrets are in flight while it runs (`secrets_in_flight`), so a line that shows one carries `***`. |
| **Open until the result** | The log lines stay open until the result frame; only the progress frames stop when `compute` returns. |
| **One process** | A process forked from the worker (the planner's seeded runs, in both Tools) inherits the handler but sends nothing on the pipe; its warnings go to stderr. |

### 💥 A plugin failure keeps its cause

When `compute` (or the plugin's output) fails, the worker writes one line, «Tool plugin failed». It names the Tool, the phase, the exception's class and where it was raised (`code_site`: code locations only). It never carries the message, which can carry the user's amounts.

- A failure the plugin already logged, which carries the «reported» mark, gets no second line.
- Invalid parameters are the caller's and get none.

Log what helps a diagnosis, such as identifiers, counts, timings and states. Never log the parameters or personal data.

## 🧹 Descendant cleanup

`OwnedProcessTree` tracks the multiprocessing root, its fresh process group, and captured descendants. Process identities include PID and creation time; session adoption verifies that the group belongs to the worker and is not the supervisor's own group.

Cleanup proceeds in order:

1. Observe recursive descendants and group members.
2. Request termination, and escalate to a kill if needed.
3. Check for observed termination within the cleanup deadline.
4. Only then join and close the root process handle.

A `False` cleanup result retains the handles instead of pretending the job is gone. These methods perform blocking I/O and must run off the event loop.

Plugin-created processes and threads are allowed only within the job's lifetime. No detached or daemonized work may outlive the job. The supervisor must clean up the entire owned subtree after success, error, timeout, abort, and shutdown.

!!! warning "Ownership is not a security sandbox"

    These POSIX primitives manage the lifetime of packaged plugin work. They do not establish an OS sandbox, filesystem isolation, or permission to run arbitrary untrusted plugins; the per-job memory limit caps consumption, it does not isolate memory. Descendant tracking does not make detaching work a supported escape from job ownership.

## 📏 Supervisor and budgets {: #supervisor-and-budgets }

`ToolExecutor` coordinates admission, queueing, absolute deadlines, cancellation, and cleanup for one API process. Its constructor starts no workers.

### 🎟️ Lanes, tickets and capacity

- **One I/O owner per job.** Each physical job is owned by `_run_owned_job`, dispatched through `asyncio.to_thread`; its `finally` path attempts cleanup even after a successful result.
- **One task per item.** The executor creates an independent task per batch item and gates execution through a bounded queue of lane tokens.
- **One process per item.** Every item that reaches execution gets a distinct non-daemon spawn process, even for identical inputs. There is no coalescing or cross-user cache.
- **Queue deadlines** use the batch's shared admission time, effective operation limits, and the request deadline. The job's own deadlines are in [From when the budgets count](#budget-start).
- **Capacity returns after cleanup.** `_job_finished` returns a lane and its admission credit only after confirmed cleanup. An unconfirmed outcome quarantines the job instead of silently recycling capacity.
- **Helpers that outlive their worker** become children of process 1, which in the container is the server itself. The cleanup collects them. When process 1 is something else that never does, processes that have all ended count as gone: they run nothing and hold no memory.

Each item task has an `_ItemTicket` and a registered done callback:

- If cancellation occurs before the coroutine starts, or before it owns a physical job, `_item_finished` still releases its admission credit.
- Once a job is attached to the ticket, physical cleanup owns that release, preventing a premature or double refund.
- Queue bookkeeping also returns an acquired lane when no job was started.

### ⏹️ Shutdown {: #shutdown }

A stop has two moments:

1. **At the signal**, before uvicorn's drain ends, `begin_shutdown()` refuses new jobs with `service_unavailable`, ends a paused calculation and cancels every other running job. It never cancels an item's task, so an open request, streamed or not, still answers: the last result shown, closed with the reason `server_stopping`, or a retryable `service_unavailable` when none was. It needs no shutdown budget (`0` included), and a further signal changes nothing.
2. **After the drain**, `shutdown()` (the lifespan's `tool-executor` step) finishes the cleanup: it cancels the item tasks still tracked, signals the owned jobs, and waits within the cleanup budget. Jobs with unconfirmed termination remain quarantined. The process-local executor reference is cleared only when its pending count reaches zero.

### 📋 Platform defaults

These are the `ToolPlatformPolicy` defaults declared in `backend/app/schemas/tools.py`. The process-local executor runs with them: `get_tool_executor()` builds `ToolExecutor(usable_cpus=...)` without a policy override. They are limits, not measured throughput or latency guarantees.

| Limit or budget | Platform default |
|-----------------|------------------|
| Items per batch | 1–4 |
| Worker lanes per API process | 2 |
| Pending items per API process | 8 |
| Concurrent batches / pending items per principal | 1 / 4 (a paused calculation is not counted) |
| Request body / response body | 1 MiB / 3,136 KiB (four 768 KiB results plus a 64 KiB envelope reserve) |
| Parameters per item / result per item | 192 KiB / 768 KiB |
| JSON nesting depth | 32 |
| Compute ingress / shared queue budget | 3 s / 5 s |
| Engine budget (one claimed engine window) | 100 s |
| Hard job budget, including startup | 115 s |
| Cooperative soft budget / output reserve | 114 s / 1 s |
| Cleanup / response reserve | 5 s / 2 s |
| Server request / client budget | 130 s / 136 s |
| Memory limit per job | 1 GiB |

`ToolPlatformPolicy` validates its own coherence:

- the engine budget fits within the soft deadline;
- the soft deadline plus the output reserve fits within the hard deadline;
- ingress + queue + hard job + cleanup + response reserve fits within the request deadline;
- the client timeout exceeds the request deadline;
- a full batch of maximum-size items plus the envelope reserve fits both the request and the response caps.

At the defaults the server bound equals the request deadline exactly (3 + 5 + 115 + 5 + 2 = 130 s). The time ceilings are sized for the longest operation a shipped Tool declares: the planner's `plan` in three turns of searches on one usable CPU ([Rows by usable CPUs](#rows-by-usable-cpus)). They are the same on every machine.

### ⏲️ From when the budgets count {: #budget-start }

- **The hard budget** counts from the moment the item gets its lane, so it includes the worker's start. The hard deadline is never later than what the request leaves for cleanup and response.
- **The soft budget** counts from the start of the calculation, right before `compute`: the moment `compute_ms` starts (`_calculation_deadline` in `worker.py`).
- **Before the calculation**, the process start, the imports, the Tool discovery and the input validation have one soft limit: the hard deadline minus the output reserve. The executor sends it as `ToolWorkerJob.soft_deadline`, and the calculation cannot pass it either.

So the start has a time of its own: what the hard budget leaves over the soft budget and the output reserve. A start that takes longer eats into the calculation's time. When hard is exactly soft plus reserve, as in every row of the planner's `plan`, nothing is left over, and the whole start comes out of the soft budget.

!!! example "A quick start and a slow one"

    An operation has 10 s hard, 3 s soft and a 1 s output reserve, so the start has 6 s. After a 5 s start, the calculation has its whole 3 s. After an 8 s start it has 1 s, because it must stop at 9 s.

### ✂️ Clamping an operation

A `ToolOperationPolicy` declares its own values. A field the plugin omits takes the model's default, so an operation that needs longer budgets must declare them:

| Field | Model default |
|-------|---------------|
| Engine / soft / hard | 4 s / 4 s / 5 s |
| Queue / cleanup | 5 s / 2 s |
| Request / client | 20 s / 25 s |
| Parameters / result | 128 KiB / 256 KiB |
| Memory | 1 GiB |

`effective_operation` (`backend/app/services/tools/catalog.py`) then clamps each operation to the platform:

- every limit becomes the smaller of the two values;
- the soft deadline is also capped at the hard deadline minus the output reserve, and the engine budget at the soft deadline;
- a clamped soft deadline that is not positive, or a server bound that does not fit the clamped request deadline, rejects the definition with `invalid_operation_policy`, and the whole service leaves the catalogue.

The catalogue publishes, and the executor enforces, only the clamped values.

!!! example "The planner's operations after the clamp"

    The `plan` and `preview` operations of both `PacAllocatorTool` services (`backend/app/services/tool_plugins/pac_allocator/plugin.py`) declare 192 KiB of parameters and 768 KiB of results, exactly the platform's limits, so the clamp leaves them as declared.

    `preview` declares short time budgets with room for the worker's start ([The preview's time limits](../../../backend/pac_allocator/tool_envelope.md#preview-time-limits)). `plan` derives its time budgets from the number of search turns (`plan_policy`, table on the [planner engine](../../../backend/pac_allocator/tool_envelope.md#time-limits) page): 30 s engine, 44 s soft, 45 s hard, 60 s request, and 66 s client in one turn, up to the platform ceilings above in three.

    Every row of `plan` has 5 s queue and cleanup. The server bound of both operations equals their request budget, so there is no slack: a request budget one millisecond lower would make the service unavailable.

## ⏸️ The paused state {: #paused-state }

A [resumable](contract.md#rounds) calculation may end a round, show its result, and wait. Its process stays whole and still, with its search in memory, and keeps its lane. `JobRounds` (`backend/app/services/tools/rounds.py`) holds the state; the first decision ends the pause and later ones have no effect.

```mermaid
stateDiagram-v2
    [*] --> Searching
    Searching --> Paused: a round is shown
    Paused --> Searching: continue
    Paused --> Closed: enough, 120 s,<br/>lane, new plan,<br/>memory, failure,<br/>server stop
    Searching --> Closed: near the memory limit,<br/>or a later round fails
    Searching --> Ended: the answer is final
    Closed --> [*]
    Ended --> [*]
```

`Closed` answers with the last result delivered. The lines the page receives are in [Rounds and pause](api.md#rounds).

### 🚪 Who ends a pause

| Who | When | `reason` |
|-----|------|----------|
| The user | The answer is `enough`. | `accepted` |
| The clock | No answer within `round_answer_timeout_ms` (120 s). | `unanswered` |
| Another calculation | It waits for a lane, and no lane is free or coming back. The longest paused gives its lane up first. | `yielded` |
| The same user | They start another resumable calculation, in either planner Tool, on either compute route. | `replaced` |
| Memory | The job goes over its limit while it waits. | `memory` |
| The worker | It exits while it waits. | `failed` |
| The server | It is asked to stop ([Shutdown](#shutdown)). | `server_stopping` |

- **No pause near the limit.** A round that ends with the job at `round_memory_percent` (80 %) of its memory limit or more offers no pause: the calculation closes with `memory`.
- **Other calculations of a paused user.** A paused calculation keeps nobody busy: it is left out of the user's and the process's admission counts. So the user can still run a `preview`, which closes the pause only when no lane is free; a new plan always closes it.
- **The machine stays awake.** The open stream is a request in flight and the paused job is still pending, so the idle monitor does not suspend the instance.

### ⏱️ Limits per round

`continue` gives the calculation a whole new round. The supervisor sends the new soft and hard deadlines on the command pipe (`encode_continue`, `wire.py`); to a paused child, any other message means stop.

- The soft and hard budgets of the operation start again, both from the answer: the new round has no worker start.
- The caps on progress messages and log lines start again.
- There is no cap on the number of rounds.

!!! example "Two rounds of a plan"

    A plan with a 45 s hard budget searches for 40 s and pauses; the user answers after 20 s. The second round has 45 s again. It pauses, nobody answers for 120 s, and the answer is the second round's plan with the reason `unanswered`.

!!! warning "The pause is guaranteed only with one API process"

    The paused calculation lives in the API process that started it. The Docker image runs one process, so the answer always reaches it. With several (`uvicorn --workers N`), `continue` or `enough` may reach a process that does not know the calculation and refuses it with `409`. The page keeps the plan it shows. After `enough` it also closes the stream, which ends the pause; after `continue` the pause ends on its own at 120 s.

## ⌛ Request deadlines

- **Catalogue and diagnostics** declare no request body, so they have no ingress phase (`ToolRoute` in `backend/app/api/v1/tools.py`). Their 20 s request budget, capped by the platform `request_timeout_ms`, starts with the request and covers authentication.
- **A compute request** opens under the 3 s ingress window. It bounds receiving, decoding, and validating the envelope together with the dependencies resolved with it, authentication included.
- **When that window ends** before the whole body has arrived, the `503` carries the detail `{code: "request_not_received", retryable: true}`: the planner says the connection is too slow and, for a calculation, offers **Retry**. When the body is in and something else took the window, the detail is the plain sentence «Tool request deadline exceeded».
- **Then the batch budget.** The deadline moves to the largest effective `request_timeout_ms` among the batch's resolvable items (`ToolExecutor.batch_request_timeout_ms`), or 20 s when none resolves.
- **A pausable stream** moves its deadline at every pause and round: to the end of the time to answer, or of the round, plus the cleanup and response reserves.
- **An answer to a round** has a body, so it opens under the ingress window, then has the 20 s of the read routes.
- **The client** applies the `client_timeout_ms` of the operation the sent parameters name, read from the live descriptor (and so from the machine's row). This is `clientTimeoutFor` from `prepareToolRun` in `frontend/src/lib/features/tools/contracts.ts`, called by `client.ts`. With pauses it starts again at every round ([On the page](api.md#rounds-frontend)). It is a client transport budget, not a throughput or completion guarantee.

## 🧠 Memory limit per job

Each job runs under its `memory_limit_bytes`. The mode in use is detected by `backend/app/services/tools/resources.py`; the API does not send it:

| Mode | When | How |
|------|------|-----|
| `cgroup_v2_hard` | Linux, the API process's own cgroup-v2 directory is writable and enables the memory controller for its children. | Every job gets a private child cgroup holding that hard limit. |
| `process_tree_observed` | Otherwise, on POSIX. | The supervisor sums the resident memory of the owned process tree while it waits for the worker, at most 50 ms apart. |
| `unavailable` | A non-POSIX host. | — |

A breach ends the item with `memory_limit`.

## 🔢 Rows by usable CPUs {: #rows-by-usable-cpus }

A service whose time limits depend on the machine declares `operations_by_usable_cpus` beside `operations`: rows of `(fewest usable CPUs, operations)`, the first for one CPU, then in increasing order.

- Registration (`_check_cpu_table` in `registry.py`) requires every row to hold the same operations as `operations` and to change only their time limits (`queue`, `engine`, `job`, `soft`, `cleanup`, `request`, and `client` timeouts). Otherwise the service is quarantined with `invalid_operation_policy`.
- Each row is still clamped by `effective_operation`, like `operations`.

### 🖥️ Counting the CPUs

The row is picked once per API process. `get_tool_executor()` counts the usable CPUs with `cpu_count_usable()` (`backend/app/services/tools/cpus.py`):

- the smaller of the process's CPU affinity and the whole CPUs of its cgroup CPU quota (v2 `cpu.max`, or v1 `cpu.cfs_quota_us` over `cpu.cfs_period_us`), for the process's cgroup and every ancestor;
- never below 1.

The count happens when the executor is first built, lazily, normally on the process's first Tool request rather than at startup. It is logged as `Tool executor built` with `usable_cpus`, and the executor keeps it.

### 🎯 Choosing the row

`operations_for` (`catalog.py`) takes the last row whose CPU count the machine reaches. One chooser serves everything: the catalogue and diagnostics routes pass the executor's count to it, and the executor resolves every item's operation through it, so the published limits and the enforced limits are the same row.

Without a table, or for an executor built without a count (as tests build it), the declared `operations` hold.

!!! example "The planner's three rows"

    Both planner services declare three rows, built by `turns_for` with `plan_policy` (`_PLANNER_OPERATIONS_BY_CPUS`, and `RUN_LIMIT_MS` = 30 s per search). The declared `operations` are the one-turn row.

    | Usable CPUs | Turns of searches |
    |-------------|-------------------|
    | 1 | 3 |
    | 2 | 2 |
    | 3 and more | 1 |

    A container limited to 2 CPUs on an 8-core host counts 2 usable CPUs and gets the two-turn row.

## 📊 Timing metrics

Per-item metrics are measured monotonic durations in milliseconds, not estimates derived from the requested budgets. An unobserved phase is `null`, not an invented zero.

| Metric | Measured by | What it covers |
|--------|-------------|----------------|
| `queue_wait_ms` | Executor | From admission until a lane is allocated. |
| `startup_ms` | Executor | Worker startup, from lane allocation through the accepted `ready` frame. |
| `input_validation_ms` | Child | Input validation. |
| `compute_ms` | Child | The plugin's computation, over all its rounds, without the pauses. |
| `output_validation_ms` | Child | Output validation. |
| `serialization_ms` | Child | Output serialization. |
| `execution_ms` | Executor | From lane allocation until cleanup begins, so it already contains `startup_ms`, the child's phases, and the pauses. |
| `cleanup_ms` | Executor | Cleanup duration. |
| `total_ms` | Executor | From item admission to its recorded outcome, not from HTTP request arrival. |

For API calls, batch `server_processing_ms` runs from the start that `ToolRoute`'s bounded handler records, before the request body is read, until every item of the batch has an outcome. Response encoding and network transport are outside it. Neither these timings nor result counts are a benchmark or SLA.

### 🧠 Memory and crash fields

The executor keeps these two on the item's metrics, in the process: the response does not carry them, the log line below does.

- **`resources.memory`.** Once a started job has gone through cleanup, it adds its enforcement mode, its limit, and the peak observed bytes (`null` when nothing was observed).
- **`worker_exit_code`.** Only on `worker_crashed`: the worker's own exit status, read before the cleanup that may signal it. It is an exit code, or the negative number of the signal that ended it (`-9` for SIGKILL, as the kernel's out-of-memory killer sends), and `null` when the crash was seen while the worker still ran. Every other outcome leaves it `null`.
- **`Tool worker crashed`.** The executor logs one warning with the execution id, the tool code, that exit status, `crash_reason` and the memory figures, never the item's input or output.
- **`crash_reason`** names the site that saw the crash, one of the closed set `CRASH_REASONS` in `executor.py`, each with its meaning beside it. A source scan in `test_tools_executor.py` keeps every raising site on that set.
- **`crash_cause`.** When the crash comes from an exception the executor caught (`start_failed`, `pipe_error`), it adds the exception's class name, never its message.

A worker that finishes its result and exits between two polls of the pipe is not a crash: the executor reads what it left before it decides.

### ➕ Do not add overlapping durations

Do not sum parallel item durations and label the sum as request latency: their execution windows can overlap. Phase measurements and aggregate fields can overlap too. Browser network round-trip time is a distinct observation, not another name for `compute_ms` or the batch's `server_processing_ms`.

!!! example "Two items in parallel"

    A batch of two items runs on two lanes. Each item reports `total_ms` 10,000; the batch reports `server_processing_ms` 10,200. The request took about 10 s, not 20 s.

### 🖼️ Where the timings show

The shared `ToolExecutionMetrics.svelte` (`frontend/src/lib/features/tools/components/`) renders these fields under **Backend timings**:

- batch `server_processing_ms` and item `total_ms` first, then queue wait, worker startup, compute, worker execution, and cleanup;
- the two validation phases and serialization behind a **Detail** disclosure;
- a `null` as the localized *No data available* label, never as `0 ms`.

The caption states that the values are backend measurements excluding network time, that phases can overlap, and that parallel items are not added together. The planner shows it, in both Tools, in its result proof panel (`ProofPanel.svelte`).
