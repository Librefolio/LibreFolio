# 📊 Coverage Swap and Worker Parts

This page covers what the runner does with Python coverage data in the parallel pass: the per-worker files, how
`_coverage.py` combines them, and the files it leaves on disk. The reports, the `--coverage` flag, how coverage is
collected and the swap of `.coverage_data/backend` around each pytest run are in
[Coverage Model](../coverage-model/index.md).

---

## 🔄 The swap, in one line

`run_command()` copies the accumulated database (`.coverage_data/backend`) to `.coverage` before a pytest command,
lets pytest-cov append to it, and copies it back in a `finally` block, so a red test still keeps its data. The full
picture, with the test server's parts: [Python Coverage Data](../coverage-model/python-data.md).

The swap works for one process at a time: a single global `.coverage` cannot be shared by two writers. That is why
each parallel worker gets a file of its own.

---

## 🧩 Worker parts

```mermaid
flowchart LR
    W["worker N<br/><small>COVERAGE_FILE</small>"] --> D[".coverage_data/parts/<br/>run-‹time›-‹pid›/"]
    K["spawn children,<br/>resource tracker"] -->|"late parts"| D
    D -->|"combine_coverage_dir()<br/>up to 3 rounds"| B[".coverage_data/backend"]
```

Each worker writes `.coverage_data/parts/run-<YYYYMMDD-HHMMSS>-<pid>/.coverage.p<pass>.wN`. The pass number counts
the parallel passes of one run, and the directory per runner process keeps every pass's parts until a combine folds
them in, without ever folding in another run's leftovers.

**Late parts.** Spawn children and multiprocessing's resource tracker write
`.coverage.p<pass>.wN.<host>.pid<N>.X<random>x` beside the worker's file, and can finish after the worker returns.
coverage.py renames each to `….X<random>x.H<hash>h` when it finishes writing.

**Combine.** After the pass, `combine_coverage()` (`_executor.py`) swaps the accumulated database in and calls
`combine_coverage_dir()`, which gives `coverage combine` the directory, never a list of names: a name listed before
such a rename makes the whole combine fail. A part that lands after coverage's own listing is folded in by a later
round, three rounds at most.

**Removal.**

- A part holding data is removed only once it has been folded into the accumulated database.
- After a successful combine the run directory is removed.
- When a combine fails, the directory stays, the error names it with the parts left in it, and the parallel pass is
  reported red: a pass whose coverage was not combined is not green.

!!! info "An empty part does not fail the combine"

    A finished part (coverage's final `….H<hash>h` name) that holds no data is removed and named in a warning. It is
    the schema without a row, left when a SIGTERM stopped its writer while coverage.py was already saving. A part
    with a transient name is never judged empty: it may still be filling up.

    One exception: a transient part of **0 bytes** whose writer, named in it (`.pid<N>.`, on this host), no longer
    exists. SQLite had created the file and the writer was killed before the first page was written: nothing will
    ever fill it, and it holds nothing. It is removed and named too. A live writer, or another host's part, is kept,
    and the combine fails as before.

`--cov-clean-backend` empties `parts/` of coverage data: loose `.coverage*` files, `run-*` directories and the parts
in `server/`. It keeps the JUnit reports.

---

## 📁 Runner files under `.coverage_data/parts/`

| Path | What it holds |
|---|---|
| `run-<YYYYMMDD-HHMMSS>-<pid>/` | One runner process's parallel-pass parts, until they are combined. |
| `junit.wN.xml` | The workers' JUnit reports, rewritten by each parallel pass: per-unit verdicts and durations. |
| `server/` | The test servers' parts ([Python Coverage Data](../coverage-model/python-data.md)). |

The durations read from the JUnit reports are kept in `.coverage_data/unit_durations.json`, which the scheduler reads
to balance the next run.

---

## 🧮 Why per-worker files work for Python only

Python coverage is a SQLite database and combining is native to it, which is what makes per-worker files work.

JS coverage does not accumulate across runs: its data belongs to the build that produced it, so it cannot survive a
rebuild and `_clean_js_coverage_dirs()` wipes it at the start of every JS coverage run. `_finalize_js_coverage()`
merges it on a path of its own, under `frontend/coverage-js/`: [Coverage Model](../coverage-model/index.md).

---

## 🔗 Related

- 📊 **[Coverage Model](../coverage-model/index.md)** — the reports, the flag, how coverage is collected
- 🧮 **[Scheduler, executor and `--workers`](scheduler-executor.md)** — the workers that write the parts
- 🖥️ **[Shared test backend](shared-backend.md)** — the server whose parts go to `parts/server/`
