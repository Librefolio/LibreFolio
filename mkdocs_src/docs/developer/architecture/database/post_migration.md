# 🩹 Post-migration Fixes {: #post-migration-fixes }

Some repairs cannot be Alembic revisions. Rebuilding a table that others reference with `ON DELETE CASCADE` is one:
the Alembic process imports `backend.app.db.session`, whose engine listener turns foreign keys on, and dropping the
old table would then empty the tables that point at it.

These repairs live in `backend/app/db/post_migration/` as ordered `PostMigrationFix` subclasses. `FIXES` lists them;
a new fix is appended, never inserted before an older one. The admin side (log lines, the offline run) is in
[Command-Line Tools](../../../admin/cli_tools/index.md).

## 🚀 When They Run

At startup, right after the [`database` step](migrations.md#migrations), two steps of the lifespan repair what the
migrations cannot:

```mermaid
flowchart LR
    A[database] --> B[post-migration-fixes]
    B --> C[lone-transfer-legs]
    C --> D[global-settings]
```

- **`post-migration-fixes`** runs `run_post_migration_fixes_at_startup()`
  (`backend/app/services/platform/database_bootstrap.py`) in a worker thread. It never lets an error stop the
  startup.
- **`lone-transfer-legs`** converts the [lone giving legs](#lone-transfer-legs).
- Both are skipped when the restore's state cannot be read (`restore_interrupted`): it may hide a restore stopped
  half way, and this process then serves no data.

Offline, with the server stopped, `python -m backend.app.db.post_migration` runs the same fixes, then the same
lone-legs step (see [The offline run](#offline-run)).

## ⚙️ How a Run Works

`run_post_migration_fixes()` works on a direct `sqlite3` connection, with `trusted_schema` off before anything else.

```mermaid
flowchart TD
    L[Take the lock file] --> I{integrity_check ok?}
    I -- no --> X[Touch nothing]
    I -- yes --> D[Each fix: detect]
    D -- nothing found --> E[Done, nothing logged]
    D -- anomaly --> B[Checkpoint WAL, back up the file]
    B --> A[Each pending fix: prepare, apply, verify, commit]
    A -- all applied --> R[Delete the backup]
    A -- a fix failed --> K[Keep the backup]
```

1. **Lock.** It holds an exclusive `fcntl.flock` on `<db file>.post-migration.lock`, from the integrity check to the
   cleanup, dry runs included. The workers of a multi-worker server and the offline script take turns; the later runs
   find nothing to do.
2. **Integrity.** It touches nothing unless `PRAGMA integrity_check` answers `ok`.
3. **Detect.** Every fix `detect()`s its anomaly without writing. Nothing found: nothing written or logged.
4. **Backup.** It checkpoints the WAL (`wal_checkpoint(TRUNCATE)`) and copies the database with SQLite's backup API to
   `<db file>.pre-<fix ids>-<UTC %Y%m%dT%H%M%SZ>.bak`. No copy, no fix.
5. **Apply.** Each pending fix runs as described below. A failed fix stops the ones after it.
6. **Close.** All applied: the backup is deleted and *Post-migration fixes applied and verified* is logged. Otherwise
   the backup is kept, and *Post-migration fix failed: the database was left as it was* gives its path and the
   errors. Both lines carry `seconds`.

### 🔒 The lock file

The lock file is never deleted. It is opened with `O_NOFOLLOW` and, when missing, created `0600`:

- a symbolic link in its place raises `OSError` before the database is opened, and nothing behind the link is
  created or locked;
- at startup that is logged as the WARNING *Post-migration fixes could not run; starting normally* (`error`), and
  the server starts without the fixes;
- the offline script does not catch it and ends with the traceback, exit code `1`.

On a non-POSIX system the runs are not serialised.

### 🧪 One fix, inside its transaction

1. `prepare()` runs outside the transaction: filesystem work to undo on failure.
2. With `foreign_keys = OFF` (SQLite switches it only outside a transaction): `BEGIN IMMEDIATE`, `apply()`,
   `verify()` and the common checks, then `COMMIT`.
3. Any problem rolls back. `finish()` runs after either outcome.

The common checks:

- no `PRAGMA foreign_key_check` row that was not there just before the fix;
- the row count of every table unchanged, but for the changes the fix declares (`row_count_changes()`,
  `{table: delta}`, checked exactly).

A broken reference the database already held is not the fix's to judge: it stays. The run logs those it found once,
as the WARNING *Foreign key violations already in the database, left as they are* (`count`, and up to 20 of the rows
`foreign_key_check` gives).

### 💻 The offline run {: #offline-run }

`python -m backend.app.db.post_migration [--db PATH] [--data-dir PATH] [--dry-run]` (`__main__.py`) runs the same
function with the server stopped, which it does not check, then the
[lone giving legs](#lone-transfer-legs) step.

- Each fix reports `clean`, `would_apply` (dry run), `applied` or `failed` (`PostMigrationReport`).
- The exit code is `1` when a fix, the integrity check or the lone-legs step failed.
- It logs what the server logs at startup on the console only
  (`configure_logging(LOG_LEVEL, enable_file_logging=False)`, JSON on stdout between its summary lines): it writes no
  log file in the data directory.
- `main()` called from code configures no logging.

## 🔢 `autoincrement` {: #autoincrement }

`autoincrement.py` gives `AUTOINCREMENT` to the id of the tables whose ids leave the backend (`AUTOINCREMENT_TABLES`:
`users`, `brokers`, `assets`, `transactions`, `fx_conversion_routes`, `asset_events`).

Without it SQLite gives a new row `max(id) + 1`. A row created after the newest one was deleted would inherit its id,
and whatever outside the database still points at it: a saved URL, a benchmark in `localStorage`, a `broker_<id>`
report folder. New databases get it from `001_initial.py`; the fix converts existing ones, once.

- **Rebuild.** Each table is rebuilt from its current `CREATE TABLE` text with that single change, so the columns
  added by later migrations stay: renamed aside under `legacy_alter_table = ON` (the foreign keys of the other tables
  keep naming it), recreated, rows copied as they are, old table dropped, indexes recreated.
- **Guard.** Any other shape of the id column stops the fix before anything is touched.
- **Own checks.** The stored DDL and indexes match the plan, and `sqlite_sequence` is not behind `max(id)`.
- **Report folders.** When `brokers` is converted and the database lies inside the data directory, the
  `broker_reports/<status>/broker_<n>` folders whose broker does not exist are first renamed to
  `.quarantine-autoincrement-<UTC>-broker_<n>` (out of the listing's `broker_*` glob). They are deleted once the fix
  is verified, renamed back if it fails: the first broker created afterwards may reuse `<n>` once, and must not
  inherit them.

`test_autoincrement_schema.py` keeps the census of `AUTOINCREMENT_TABLES`. The tables outside it have no
`AUTOINCREMENT`: none of their ids leaves the backend.

## 🔗 `orphan_pair_halves` {: #orphan-pair-halves }

`orphan_pair_halves.py` converts the half of a pair whose partner is gone.

A database may hold such halves: a broker deletion in releases up to 1.2 left the other half of each pair it had with
another broker as a `TRANSFER`, `CASH_TRANSFER` or `FX_CONVERSION` without its partner, its link cleared
(`related_transaction_id` NULL) or, when foreign keys were off, naming a missing row. The FIFO lots refuse such a
`TRANSFER` (`TRANSFER_PAIR_MISSING`), and the Dashboard counts it as capital at its market value on its date.

`delete_by_broker()` converts that half as it deletes the broker
([Broker Deletion](../../backend/transactions/service/broker_deletion.md#broker-deletion)); this fix converts, once, the halves
already in a database.

- **Detect.** `detect()` writes nothing. It selects the rows of the three paired types whose link is NULL or names a
  missing row, and the rows of any other type whose link names a missing row. A row whose partner exists is never
  selected.
- **Convert.** A half becomes what a split of the pair leaves (`STANDALONE_TYPES`, the values of
  `TransactionService.SPLIT_TYPE_MAP`). The link goes, `updated_at` moves to now, every other column stays.

| Half | Becomes |
|------|---------|
| A received `TRANSFER` (positive quantity) | An `ADJUSTMENT` with its quantity, asset, cost basis and its currency |
| A `CASH_TRANSFER` or `FX_CONVERSION`, negative amount | A `WITHDRAWAL`, without asset |
| A `CASH_TRANSFER` or `FX_CONVERSION`, otherwise | A `DEPOSIT`, without asset |

A received `TRANSFER` with no cost basis stays without one, since the sender is gone: `MISSING_COST_BASIS` until the
user enters it. (`delete_by_broker()` writes the sender's Auto cost instead, while the sender's rows still exist.)

- **Left alone.** The giving leg of a `TRANSFER` (negative quantity) is counted, not changed: the step after the fixes
  converts it ([Lone giving legs](#lone-transfer-legs)). So are a row whose quantity or amount sign cannot be read,
  and the rows of other types (an `ADJUSTMENT` can carry a link). Each keeps its type, and loses its link only when
  that link names a missing row, so that the run's `foreign_key_check` can pass.
- **Own checks.** No convertible half left, and each row changed has its expected type and no link.

??? info "Logs of `orphan_pair_halves`"

    - **Detection** logs whenever it finds such a row, dry runs included, even with nothing to change: a WARNING with
      `count` (every row found), `conversions` (the ids per `TYPE->TYPE`), `without_cost_basis`, `unlinked_only`,
      `left_giving_transfer_legs` and `left_unreadable_sign`.
    - It comes back at every start while a giving leg, or a row of unreadable sign, remains. A giving leg remains only
      when the step after the fixes did not run or failed. With nothing left to change, the outcome is `clean`.
    - **After the commit**, `finish()` logs one INFO line per row changed, *Transaction without its pair converted* or
      *… unlinked*, with `transaction_id`, `broker_id`, `date`, `from_type`, `to_type`, `quantity`, `amount`,
      `currency`, `asset_id`, `cost_basis`, `cost_basis_currency`, `missing_cost_basis` and `former_partner_id` (the
      missing row the link named, `null` when the link was already cleared). The offline script prints them too.

`./dev.py test db post-migration-orphan-pairs`
(`backend/test_scripts/test_db/test_post_migration_orphan_pairs.py`) pins this contract.

## 🏷️ `event_types` {: #event-types }

`event_types.py` repairs the asset events stored with a type the app does not know.

A database may hold such events: releases up to 1.2 saved an event type as it came, so a CSV written by hand could store
`dividend` or `dividendo`. The column is the `AssetEventType` enum, so every read of that asset's events fails
(`LookupError`, a 500) and none of them is shown. `FAAssetEventPoint` trims and upper-cases the type on the way in
and refuses one that is still unknown (422); this fix repairs the rows already stored, once.

- **Detect.** `detect()` writes nothing. It selects the events whose `type` is not exactly one of the enum's values.
- **Correct.** A type that becomes valid once trimmed and upper-cased (Python's `str.strip().upper()`, the schema's
  own rule) is corrected in place: the event keeps its id, and its transactions stay linked.
- **Delete.** Any other event is deleted, a provider's included (none of them is shown anyway). Its transactions are
  unlinked first (`asset_event_id` NULL, `updated_at` now) and stay, without their event.
- **Own checks.** It declares its deletions (`row_count_changes()` → `{"asset_events": -n}`), so the framework checks
  that exactly those rows went. Its `verify()` wants no unknown type left, each correction in place, each deleted
  event gone and named by no transaction.

!!! example "Three stored types"

    An asset holds events typed ` dividend `, `SPLIT` and `dividendo`. ` dividend ` becomes `DIVIDEND` in place;
    `SPLIT` is valid and not selected; `dividendo` is deleted, and its transactions keep their rows with
    `asset_event_id` NULL.

??? info "Logs of `event_types`"

    - **Detection** (dry runs included): a WARNING with `count`, `corrections` (ids per `stored->CORRECTED`),
      `deletions` (ids per stored type) and `unlinked_transactions`.
    - **After the commit**, one INFO line per corrected event (*Asset event type corrected*), per unlinked transaction
      (*Transaction unlinked from an asset event of unknown type*) and per deleted event (*Asset event of unknown type
      deleted*, with its date, value, currency, `is_auto` and the transactions unlinked).

`./dev.py test db post-migration-event-types`
(`backend/test_scripts/test_db/test_post_migration_event_types.py`) pins this contract and the declared row counts.

## 📤 Lone Giving Legs, After the Fixes {: #lone-transfer-legs }

A database may hold the giving leg of a `TRANSFER` without its partner: a broker deletion in releases up to 1.2 left it so
when the deleted broker had received units through it. `delete_by_broker()` turns such a leg into an `ADJUSTMENT`
taking its units out, with no value: its units only leave the quantity, and the FIFO lots and the Dashboard realize
their cost as a loss ([Broker Deletion](../../backend/transactions/service/broker_deletion.md#broker-deletion)).

The legs already in a database get the same from `backend/app/services/transactions/lone_transfer_legs.py`, a step
that runs right after the fixes, in two places.

### 🚀 At startup

The `lone-transfer-legs` step runs `convert_lone_giving_legs_at_startup()`, right after `post-migration-fixes`. It does
not read the fixes' report: it opens its own session on the configured engine.

1. It looks for one lone giving leg. With none, it returns at once: the common case costs one query.
2. The database must pass `PRAGMA quick_check`. Any other answer leaves every row as it is, with the WARNING *Lone
   transfer legs left as they are: the database failed its quick check*.
3. It converts and commits.

It never stops the startup: a failure is logged as the WARNING *Lone transfer legs could not be converted; starting
normally*, every row stays as it was, and the next start tries again.

### 💻 In the offline run

In `python -m backend.app.db.post_migration`, the step runs after the fixes, only when their integrity check passed
and no fix failed: `run_lone_giving_legs(db_path, dry_run=...)`, on the same file through an engine of its own.

So neither path touches a damaged database. One difference: after a fix that failed on a database that passes the
check, the startup step still runs, and the offline script does not.

After the fixes' lines, the offline script prints one line per lone giving leg (`LoneLeg.describe()`), *became*
instead of *would become* on a real run:

```text
Lone transfer leg <id> (broker <id>, <date>, quantity <quantity>, asset <id>): would become an ADJUSTMENT-out without a value
```

When the step itself raises, the script prints `Error: lone transfer legs: <error>` and exits with `1`.

### 🔁 `convert_lone_giving_legs()`

Both paths call `convert_lone_giving_legs(session, *, dry_run=False)`:

- **Selection.** A `TRANSFER` with a negative quantity is lone when its link is NULL or names a row that does not
  exist: the fix clears such a link first, and a dry run, which applies no fix, still sees the leg. SQLite reads the
  sign (`quantity < 0` in the query), so a row whose quantity it cannot read as a number is never selected. A lone
  receiving leg (the fix's) and a linked `TRANSFER` are never touched.
- **Conversion.** Every lone giving leg becomes an `ADJUSTMENT` (`make_standalone()`: the same quantity, asset, date,
  description and tags, no link, a new `updated_at`), and its `cost_basis_override` and `cost_basis_currency` are
  cleared. No cost is computed, so no leg needs a rate or a readable pool, and every one is converted.
- **Transaction.** The function commits nothing: its caller commits, or rolls back after a dry run. Outside a dry run
  it first calls `begin_writes(session, Transaction)`, which takes the write lock: of several workers starting
  together, the first converts and the next find nothing.
- **Answer and logs.** It returns one `LoneLeg` per lone giving leg found (`id`, `broker_id`, `date`, `quantity`,
  `asset_id`). Each leg gets an INFO line with `transaction_id`, `broker_id`, `date`, `quantity` and `asset_id`: *Lone transfer leg converted to an ADJUSTMENT-out
  without a value* (on a dry run, *Lone transfer leg would become an ADJUSTMENT-out without a value*).

`./dev.py test services lone-transfer-legs`
(`backend/test_scripts/test_services/test_lone_transfer_legs.py`) pins this contract.
