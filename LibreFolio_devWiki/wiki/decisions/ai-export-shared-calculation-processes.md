---
title: "The AI Export shares its indicators among processes: one chief that forks its helpers"
category: decision
status: resolved
date: 2026-12-29
tags: [backend, ai-export, multiprocessing, fork, memory, performance, release-1.5]
related:
  - decisions/risk-quant-engine-process-boundary
  - decisions/tool-item-runs-in-owned-process
  - decisions/ai-export-versioned-snapshot-boundary
  - problems/risk-spawn-worker-idle-residency
  - problems/spawn-worker-response-queue-semaphore-leak
---

# Decision: the shared processes of the export

## Context

The indicators of the held assets are most of an export's work, and the server computed them one after the other. The
developer asked for one process that gathers the data, shares out the calculation and puts the answers back together,
within a memory limit.

```mermaid
sequenceDiagram
    participant S as Server
    participant C as Chief
    participant H as Helpers
    S->>S: report, then the price rows, read once
    S->>C: one task per asset, plain values
    C->>H: fork, each takes the next task
    S->>S: meanwhile builds the other sections
    H->>C: one answer per task
    C->>S: all the answers
    S->>S: missing ones computed here, in the fixed order
```

## A chief that forks, not N processes

- **The libraries are loaded once.** A process started from zero loads them again, at a cost in CPU and memory for each.
  A forked helper is a copy of the chief and shares that memory. On the prototype: the same time as independent
  processes, less CPU at start and less memory.
- **The server cannot fork itself.** A fork copies one thread only, so a lock held by another thread stays closed in the
  copy. The server has many threads. The chief is a new interpreter that never opens one, and counts the threads of the
  operating system before forking: with more than one it works alone.
- **The pool is the one of Risk** (`SpawnWorkerPool`, see [[decisions/risk-quant-engine-process-boundary]]): queue,
  deadline, recovery and idle shutdown already existed. The chief and its helpers are one process group, ended
  together.
- **A task is a whole asset** with all its indicators, since some signals read other indicators of the same asset.
- **It never fails because of a process.** A task without an answer (a process died, was too slow, ran short of memory)
  is computed by the server. The text is the same with one process or five.

## One core gains nothing

A second thread of the same core adds almost nothing to a calculation that keeps the CPU busy. Measured on two threads
of one core: little or no gain in time, and from half again to almost twice the CPU. So `one_core_only()` keeps everything in the server, as with one
CPU, whatever `LIBREFOLIO_AI_EXPORT_PROCESSES` says.

- Counting the CPUs is not enough: two CPUs may be one core.
- A CPU quota says for how long, never on which CPUs, so it does not count here.
- Some virtual CPUs hide their core. LibreFolio cannot know, and shares out.

Elsewhere the processes cost more CPU than the server alone, above all when two of them share a core. Time came first;
whoever pays for CPU sets the variable to `1`.

## The «no memory» error that looked like a datum

The indicator code catches every error of a calculation and turns it into «this indicator failed» in the answer. In
another process the same catch turned a `MemoryError` into that answer: the export then said of the data what was true
of one process, and the figures changed without a word. A review found it before the release.

- The chief and its helpers compute inside `process_errors_leave()`, and every catch-all of a calculation calls
  `let_process_error_leave(error)` first. In the server the call does nothing.
- An error of the process (no memory, no file, no thread or process left, causes included) then leaves the task without
  an answer, and the server computes it.
- The list is closed. An error that only one process has and that is not on it still reads as «failed».

**For whoever writes a new catch-all:** a calculation that may run in another process calls `let_process_error_leave`
before it turns an error into a result.

## Python's rarer cleaning

Python stops the whole process to look for groups of abandoned objects. With its own thresholds an export, which creates
millions of objects, spent a large part of its time there, in pauses every page waits for. `make_cleanup_rarer()`, the
last step of the server's start, cleans once, sets apart what is alive and raises the thresholds.

- It was the largest gain for the effort, and costs no CPU: it helps a machine with one CPU too.
- The chief raises the thresholds only (`clean_less_often`): before forking it sets its objects apart itself, so that
  the collector does not write on the memory the helpers share.
- The thresholds are measured on Python 3.13. Another version may look in another way: measure again.

## Limits worth knowing

- The memory left to the server, the chief and each helper are named constants in `calculation_pool.py`; so are the
  deadlines. Short of memory, fewer processes work, then none.
- If the memory ends all the same, the system ends a helper first, then the chief, and the server last.
- Only the export uses it: charts and pages compute in the server.
- While an export shares out its work, the slowest answers of light pages are slower, above all with a broker import
  running. The cause was not looked for.

## Source files

| Role | Path |
|------|------|
| Share out, limits, fallback | `backend/app/services/platform/calculation_pool.py` |
| The chief and its helpers | `backend/app/services/platform/calculation_chief.py` |
| Priority, process group, memory order | `backend/app/services/platform/worker_process.py` |
| Free and held memory | `backend/app/services/platform/memory_limits.py` |
| CPUs and the one-core rule | `backend/app/services/tools/cpus.py` |
| Errors of the process | `backend/app/utils/runtime/process_errors.py` |
| Rarer cleaning | `backend/app/services/platform/memory_cleanup.py` |
| How many processes the export asks | `backend/app/services/ai_export/components/technical_shared/series_processes.py` |
| What the server builds meanwhile | `backend/app/services/ai_export/build_ahead.py` |
| The calculation of one asset | `backend/app/services/assets/asset_series.py` |
| Tests of the pool | `backend/test_scripts/test_services/test_calculation_pool.py` |
| Developer guide | `mkdocs_src/docs/developer/architecture/patterns/ai_export_snapshot.md` |
