# ⚡ Concurrency and off-loading {: #concurrency-off-loading }

Upload and parse are the two hottest paths in BRIM. Blocking work inside an `async def` handler would stop the whole
application (prices, FX, navigation) while one file parses, and the server would serialise the browser's concurrent
requests however parallel the client is. So each layer runs its work off the event loop.

## 🗺️ What runs where {: #what-runs-where }

| Layer | What runs where |
|---|---|
| **Upload** | `save_uploaded_file` runs in `asyncio.to_thread`. A thread is enough: the transfer is the OS's work; we only write the file and re-read it to sniff compatible plugins |
| **Plugin discovery** | `auto_discover()` (`backend/app/services/platform/provider_registry.py`) imports the plugin modules once, under the registry's own `RLock`, and marks discovery done only after every module has run. An upload that arrives mid-discovery waits for the full catalogue instead of detecting against a half-filled one |
| **Parse** | `backend/app/services/brim/brim_parse_pool.py`: a **lazy** `ProcessPoolExecutor` of `min(cpu_count, 4)` workers. Parsing is CPU work, which a thread would leave serialised by the GIL. With the opt-in [warm-up](#parse-pool-warm-up) each worker is born with the BRIM module and every plugin; without it each imports them at its first parse |
| **Sidecar writes** | Every write of a broker's sidecars holds that broker's lock ([below](#the-broker-metadata-lock)) |
| **File reads** | The preview and download routes (`get_brim_file_preview`, `download_file` in `backend/app/api/v1/brokers/files.py`) resolve the path in a worker thread, `await asyncio.to_thread(storage.get_file_path, file_id)`: `get_file_path` (`backend/app/services/brim/storage.py`) finds and reads the sidecar |
| **Candidate search** | `search_asset_candidates_bulk` ([below](#the-bulk-candidate-search)) |
| **Duplicate search** | `detect_tx_duplicates` (`backend/app/services/brim/duplicates.py`) reads the broker's saved transactions of all the file's days together, 500 days per query, then compares them in `asyncio.to_thread` |
| **Frontend** | `lib/features/transactions/import/requestConcurrency.ts`: `mapWithConcurrency` bounds the upload and parse loops instead of awaiting one file at a time ([limit](#the-browser-connection-limit)) |

`./dev.py test utils gate-event-loop-io` fails on any direct call of a synchronous function of
`backend/app/services/brim/` (storage, combined_files, parsing, candidates, duplicates) inside an `async def` of
`backend/app/api/v1/`. See the [Event Loop Blocking Rule](../../../architecture/patterns/async.md).

### 🔒 The broker metadata lock {: #the-broker-metadata-lock }

`broker_metadata_lock` is a re-entrant thread lock plus an advisory `flock` on `broker_reports/.locks/broker_<id>.lock`,
created `0600` and opened with `O_NOFOLLOW`. A symbolic link in its place makes the lock raise `OSError` as it is
entered, and the write it guards does not run.

`combine_set` holds it, in a worker thread, from the reuse check to the save of the combined file. Analysing one set
twice (a double click, two tabs) reuses the first combined file instead of building a second one. See
[The broker metadata lock](../../../architecture/patterns/brim_plugin_guide/index.md#broker-metadata-lock).

### 🔎 The bulk candidate search {: #the-bulk-candidate-search }

`search_asset_candidates_bulk` issues **one** query per file instead of up to five per extracted asset: one per chunk
of 500 conditions, each name's seven identifier `ILIKE`s counted one by one. It then applies the same five priorities
in memory, in a worker thread (`_classify_candidates` over plain `_CandidateView`s, `asyncio.to_thread`).

Exact ISIN and ticker go through an index that keeps the universe's order, and each needle's `LIKE` pattern is
compiled once. On the event loop, a large universe with generic names would hold it for seconds to minutes.

!!! danger "`%` in bond names"

    The bulk search reproduces in Python predicates that were SQL, and `LIKE` reads `%` as a **wildcard**. Security
    names are full of them (`BTP Valore 3,35%`), so a naive Python `in` would be *stricter* than the SQL and drop
    candidates silently. `_like_to_regex` translates `%`→`.*` and `_`→`.`, everything else escaped: the central case
    of the equivalence test.

---

## 🧵 Why `forkserver`/`spawn`, never `fork`

This process owns an event loop and a thread pool. Forking them is the classic way to produce deadlocks that appear
only in production. The pool prefers `forkserver` and falls back to `spawn`; `parse_file` is DB-free (filesystem and
registry only), so it is safe to run in a child. The pool is shut down from the FastAPI `lifespan`, beside the other
pools.

!!! warning "Two decisions that look like bugs and are not"

    **The fallback is permanent.** If the pool cannot start, or a worker dies with a segfaulting C parser, BRIM falls
    back to a thread *for the rest of the process lifetime*. A degraded parse is slow; a failed one is a lost import.
    An environment that cannot spawn workers will not start being able to halfway through an import, so retrying per
    file would pay the start-up cost again for nothing.

    **A parser error is not a broken pool.** A failure at *submit* is always ours; while awaiting, **only**
    `BrokenProcessPool` counts. Everything else (`ValueError` for the wrong plugin, `FileNotFoundError`,
    `BRIMParseError`) propagates intact. Treating `OSError` as pool trouble would disable the pool forever on the
    first missing file, and turn the user's one useful message («this layout is not supported») into a spinner.

---

## 🔥 Preload and warm-up {: #parse-pool-warm-up }

The warm-up is **opt-in**: it holds about 80 MB from the start and costs about 1.4 s of CPU at every start of the
server, to make the first import after a start about 4 s faster on an idle machine. A bad trade for a small cloud
machine. The startup step asks `brim_prewarm_enabled()` (`backend/app/config/brim.py`), which reads
`LIBREFOLIO_BRIM_PREWARM` at each call, ignoring case and surrounding spaces:

| `LIBREFOLIO_BRIM_PREWARM` | Warm-up |
| --- | --- |
| unset or blank | Off, except in test mode (`is_test_mode()`) |
| `1`, `true`, `yes`, `on` | On |
| `0`, `false`, `no`, `off` | Off |
| anything else | Off: `brim_prewarm_enabled()` raises `BrimConfigError`, which names the variable; the step logs the warning `BRIM parse pool prewarm off: invalid setting` and the startup goes on, and `_get_pool()` reads it as off too |

`configure_test_runtime()` (`scripts/cli_base.py`), called by `./dev.py server --test` and the test runner, drops the
variable with the other `LIBREFOLIO_*` names a test lane does not keep and sets `LIBREFOLIO_TEST_MODE=1`: a test
server always warms up. For operators the variable is one line of
[Configuration](../../../../admin/configuration/index.md).

### ✅ With the warm-up on

1. The `brim-parse-pool` step of the [startup sequence](../../../architecture/overview/startup.md#server-startup) runs
   `prewarm()` in a worker thread, in the background.
2. `prewarm()` sets the forkserver preload, `brim_parse_preload` (`set_forkserver_preload`), calls
   `multiprocessing.forkserver.ensure_running()` and returns at once. `_get_pool()` sets the preload too, which counts
   only while the forkserver has not started.
3. The forkserver imports the preload in its own process: `parsing`, then `BRIMProviderRegistry.auto_discover()`.
4. Every worker is forked from it, born with the BRIM module and every plugin, sharing those pages. A parse that comes
   before the preload ends waits, on the event loop's thread, only for what is left. The pool and its workers stay
   lazy.

### ⏸️ With the warm-up off

Nothing is preloaded, at startup or at the first parse: `_get_pool()` sets the preload only when `_prewarm_enabled()`
answers true (`brim_prewarm_enabled()`, an invalid value counting as off). The first parse starts the forkserver bare,
and each worker imports the BRIM module and its plugins itself, away from the event loop.

A preload has no place on that lazy path. On Python 3.13 the first `run_in_executor()` waits, on the event loop's
thread, for the new worker's pid, which a preloading forkserver sends only once the preload is done: the first parse
after every start would hold every request for the whole import.

!!! example "The first parse after a start, warm-up off"

    Its worker loads the module and plugins: about 4 s on an idle machine, 30-50 s on an overloaded test machine,
    longer than the 30-second request timeout of `backend/test_scripts/test_api/test_brim_api.py`.

### 📏 Rules of the preload

- **Never fatal.** `prewarm()` never raises: a failure is logged as
  `BRIM parse pool prewarm failed; the first parse will start the pool`, and the first parse starts everything, the
  forkserver preloaded, holding the event loop for the import as above. It does nothing where the platform offers only
  `spawn`, or once the pool has been given up.
- **A discovery failure** is logged inside the forkserver
  (`BRIM plugin discovery failed in the parse pool's forkserver; the first parse reports it`) and goes no further: a
  forkserver survives only an `ImportError` in a preload, so `brim_parse_preload` lets nothing escape. The worker's
  first parse reports it.
- **One forkserver per process.** The preload list and the forkserver belong to the whole process, and the BRIM pool
  is their only user: the Tools, the risk worker pools and the market calendar spawn their processes. A new user of
  the forkserver would get this preload too, with the warm-up on.
- **Single-threaded.** The workers are forks of the forkserver, and forking a process that runs threads is what the
  pool avoids: importing the BRIM module or a plugin must not start a thread.

Tests: `./dev.py test services brim-parse-pool` (the preload on, none when off or invalid, `prewarm()`, the
single-thread guard), `./dev.py test services config-brim` (the variable) and `./dev.py test services app-lifecycle`
(the step: on, off, invalid).

---

## 🌐 The browser connection limit {: #the-browser-connection-limit }

No web API exposes the per-host connection cap. `navigator.connection` describes link *quality* (Chromium only);
`navigator.hardwareConcurrency` counts CPU cores. HTTP/1.1 settles by convention on 6 per host; HTTP/2 multiplexes over
one connection. So the frontend limit is a **declared heuristic, not a measurement**:

```ts
max(2, min(6 - 1, navigator.hardwareConcurrency ?? 4))
```

One slot is always left free: an import that starves the rest of the application of connections looks like a freeze,
and the user cannot tell «busy» from «broken».
