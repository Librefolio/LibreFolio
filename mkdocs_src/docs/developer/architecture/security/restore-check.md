# 🧱 What a Restore Refuses

The check of a restore runs on a copy of the uploaded archive ([Backup and Restore](backup-restore.md)). This page
covers what it refuses beyond the manifest: a database that brings SQL able to run by itself, or that the server could
not read, an archive that unpacks to more than the instance accepts, and where the copy lives.

---

## 🧱 Triggers, Views and Virtual Tables {: #backup-restore-foreign-objects }

The database of an uploaded archive brings its own schema, and a schema can hold SQL that runs by itself:

- **A trigger** fires when the check writes the copy: the post-migration fixes, the rekey of the plugin secrets.
- **A view** that takes the name of an app table runs whenever that name is read. A recursive one never ends: it would
  hold the lock of the checks until a restart, and keep a managed instance awake.
- **After a restore**, they would run in the server.

LibreFolio's migrations create none of them, only tables and their indexes. Such an object means that LibreFolio did
not make the database, or that someone changed it, so the check refuses it before anything of it can run.

**First, before anything else opens the copy.** `_refuse_foreign_objects()` (`staging.py`) runs in `_stage()` right
after the unpacking, and after a secure backup's decrypted archive is removed. It comes before `describe_database()`
(the integrity check, the rows), the upgrade, the post-migration fixes, the rekey, the administrators and the totals.
It opens the copy read only (`mode=ro`), turns `trusted_schema` off, and reads every row of `SELECT sql FROM
sqlite_master`: it runs nothing of the archive, and writes nothing.

**By the SQL text.** `_schema_object_kind()` reads each object from its SQL, since SQLite builds its schema from that
text whatever the row's `type` says. It takes the first words, past spaces and SQL comments (`-- …`, `/* … */`),
case-insensitive. A comment between the keywords, as in `CREATE/**/TRIGGER`, hides nothing.

| SQL text | Kind | Accepted |
|----------|------|----------|
| `CREATE TABLE` | table | Yes |
| `CREATE INDEX`, `CREATE UNIQUE INDEX` | index | Yes |
| SQL `NULL` | one of SQLite's own automatic indexes | Yes |
| `CREATE TRIGGER` | `trigger` | No |
| `CREATE VIEW` | `view` | No |
| `CREATE VIRTUAL TABLE` | `virtual` | No |
| Any other text, `CREATE TEMP …` included | `other` | No |

**The refusal.** One foreign object or more is `StagingError` `database_foreign_objects`,
`The backup's database holds triggers, views or other objects LibreFolio never creates: it cannot be restored`.

- One warning in the log, `A backup's database holds schema objects LibreFolio never creates`, with `objects` (their
  count) and `kinds`: never a name nor any SQL, which are the archive's text.
- As for every refusal, the whole copy is removed.
- The code is in `RestoreErrorCode`. The restore card shows `backup.restore.errors.database_foreign_objects`; the
  command line prints `❌ … (database_foreign_objects)`.

**A schema SQLite refuses to read** is `database_damaged`: any `sqlite3.DatabaseError` of that read. Examples are a
row whose SQL does not parse, or a row that disguises its object, a trigger whose row says `type = 'table'` (SQLite
then refuses the whole schema, «malformed database schema», checked on 3.54.0).

## 🔍 Functions the Schema Calls {: #restore-schema-functions }

`_refuse_foreign_objects()` takes each object's kind, never the expressions inside a table or an index. Those
expressions can call functions, and three cases follow.

**A function plain `sqlite3` lacks**, such as `regexp`:

- In an index's expression, it fails the integrity check of `describe_database()` («unknown function»), read only or
  not.
- In a generated column, it fails that check when the check computes the column: a virtual column with a declared
  type, a `NOT NULL` one, one an index or a `STRICT` table relies on. An untyped virtual column or a stored one passes
  (checked on 3.54.0).
- In a `CHECK`, it passes that check: on a read-only connection SQLite leaves the `CHECK` constraints out, and its
  `integrity_check` answers `ok` even for a violated built-in `CHECK` (checked on 3.54.0).
- Such a `CHECK` fails at the first read-write `integrity_check`, the post-migration fixes', as it would at a write to
  its table.

**Any `sqlite3` error** while the check reads or checks the copy's database (not a `ProgrammingError`, which is a bug of
LibreFolio's) ends the check with `database_damaged`,
`The backup's database cannot be read or checked: it cannot be restored`. The warning in the log,
`A backup's database could not be read or checked on its copy`, carries the error's class and SQLite's error name
only: the error's message names the archive's function, and no text of the archive reaches the log.

**The functions the server registers.** The schema is first read as the server's connections read it:
`_refuse_foreign_objects()` registers the functions SQLAlchemy registers there, `regexp` and `floor`, as stand-ins that
never run (`_register_server_functions()`).

- **In an index or a generated column**, a call to them is refused by every connection of the server («unsafe use of
  …»), so the first start after the restore would fail. It cannot be read at the check either: `database_damaged`,
  before anything else opens the copy.
- **In a `CHECK` or a `DEFAULT`**, a call passes that read, since SQLite resolves them only when used. After a restore,
  the writes that need them fail, and nothing of the archive runs.
- **When the copy needs an upgrade**, the upgrade runs first. A `CHECK` calling `regexp`, which its connections refuse
  ([below](#trusted-schema-server)), or one on a table it writes, ends the check there, as `upgrade_failed`.

## 🔤 Text That Is Not UTF-8 {: #restore-non-utf8-text }

Text that is not UTF-8 is `database_damaged` too. The server's driver decodes every text it reads, and a value that is
not UTF-8 makes it raise («Could not decode to UTF-8 column …»). The whole read fails, not the row: after a restore,
every list holding such a value would fail, and no page could correct what it cannot read (checked through the app's
own engine, on SQLite 3.54.0).

LibreFolio writes UTF-8 only: such text means that another program wrote to the database, or that the archive was
changed.

**What is read.** `_refuse_undecodable_text()` reads every text value of the copy right after the manifest's counts are
compared, before the upgrade, so no migration meets it first:

- every table but SQLite's own, unknown ones included;
- every column, generated ones included (`table_xinfo`: `table_info` hides them);
- values by storage class (`typeof(…) = 'text'`): dates and timestamps are text in their `DATE` and `DATETIME`
  columns.

**How.** It reads each table by keyset windows of its rowid, 200 000 rows a query. Each column's text values are
joined by SQLite with a comma and decoded once by a strict `text_factory` that raises `UnicodeDecodeError`. The comma,
a byte of its own, never completes a character split over two values.

- A table without a rowid, or whose columns take all of `rowid`, `_rowid_` and `oid`, is read row by row, in constant
  memory.
- So is the rest of a table whose window SQLite cannot join (texts past its length limit, `DataError`).
- **The cost.** On a 488 MB database (2 million prices, 1 million exchange rates, 200 000 transactions) the scan took
  3.3 s, against 5.5 s for one `integrity_check` (measured at a normal load).

**The refusal** says `The backup's database holds text that is not UTF-8: it cannot be restored`, and logs one warning,
`A backup's database holds text that is not UTF-8`, with the number of tables (`tables`). Never a text, its bytes, a
table or a column name: they are the archive's.

## 🔒 `trusted_schema` Off on the Copy {: #restore-trusted-schema-copy }

Every connection to the copy runs `PRAGMA trusted_schema=OFF` before any other statement. The SQL the schema keeps in
its tables and indexes (a `CHECK`, a `DEFAULT`, a generated column, an index's expression) may then call only the
functions SQLite marks innocuous.

| Connection | Where |
|------------|-------|
| The read of the schema, `_refuse_undecodable_text()`, `_plugin_secrets()`, `_administrators()`, `_holds_non_iso_currencies()` | `staging.py` |
| `describe_database()`, which also describes the backup's own snapshot | `snapshot.py` |
| The totals' `aiosqlite` connection | `totals.py` |
| The post-migration fixes | `run_post_migration_fixes()`, `db/post_migration/__init__.py` |
| The upgrade | `set_sqlite_pragma()`, then `_schema_untrusted` in `backend/alembic/env.py` |

**The post-migration fixes** are shared code that runs after the refusal. They turn the pragma off first on their own
connection, on the live database too, where nothing changes, since LibreFolio's schema holds only tables and indexes.
Their `count(*)` of each table quotes the name, doubling `"`, since an archive's tables may be named anything.

**The upgrade** runs `alembic upgrade head` in a process of its own, stopped after an hour
(`UPGRADE_TIMEOUT_SECONDS`).

- On its connections `set_sqlite_pragma()` turns the pragma off first
  ([`trusted_schema` Off in the Server's Engines](#trusted-schema-server)).
- `backend/alembic/env.py` turns it off again with a `connect` listener of its own, `_schema_untrusted`, once the
  dialect has registered `regexp` and `floor`. It does so whatever the URL: the copy's, given with
  `-x sqlalchemy.url`, and the live database's alike.

**Why the upgrade needs it.** SQLAlchemy's SQLite dialects (`pysqlite`, which `aiosqlite` inherits; SQLAlchemy 2.1,
`SQLiteDialect_pysqlite.on_connect()`) register two Python functions on every connection:

- `regexp` (`re.search`), behind the `REGEXP` operator;
- `floor` (`math.floor`), in place of SQLite's own `floor()` where the build has one.

The upgrade runs on such connections. With `_schema_untrusted`, an insert of the upgrade that needs an archive's
`DEFAULT` calling them is refused («unsafe use of …»), and the upgrade fails (`upgrade_failed`) instead of running
Python code on the archive's pattern. A `CHECK` or an index's expression calling `regexp` is refused there at the
first statement ([`trusted_schema` Off in the Server's Engines](#trusted-schema-server)).

## 🧪 Tests of the Refusals {: #restore-refusal-tests }

- `./dev.py test services backup-staging` (`backend/test_scripts/test_services/test_backup_staging.py`, section (l)):
    - a trigger, a recursive view, an `fts5` virtual table and a comment between the keywords, each refused before
      `describe_database()` runs; the log with the count and the kinds and no name;
    - a disguised row and a row that does not parse, `database_damaged`;
    - the head database, tables and indexes only: a guard for the day a migration adds a trigger or a view;
    - `trusted_schema` off first on every connection of a whole check, the post-migration fixes' included;
    - a function plain `sqlite3` lacks, in an index's expression, a generated column and a `CHECK`, each
      `database_damaged`; one warning, the function named in no log;
    - `regexp` in a generated column and `floor` in an index, refused at the read of the schema, before anything else
      opens the copy;
    - a `CHECK` on a built-in function, restored as usual; LibreFolio's own index on `lower()`, read with the stand-ins.
- `./dev.py test db post-migration` (`backend/test_scripts/test_db/test_post_migration.py`): tables named `x"y` or
  `a" WHERE 1 --`, counted while a fix runs.
- `./dev.py test utils dev-cli-db-path` (`backend/test_scripts/test_utilities/test_dev_cli_db_path.py`): the `connect`
  listener of `env.py`.
- `./dev.py test utils backup-cli-restore`: the refusal on the command line, with no traceback.

## 🔒 `trusted_schema` Off in the Server's Engines {: #trusted-schema-server }

`set_sqlite_pragma()` in `backend/app/db/session.py` is the `connect` listener every SQLAlchemy engine of the process
gets. It is registered on the `Engine` class, so it holds for each engine, the synchronous one under the async engine
included. It turns `trusted_schema` off first, before `foreign_keys`, WAL and `busy_timeout`, and ends with
`PRAGMA writable_schema=RESET`.

**Why.** The check refuses triggers, views and virtual tables by their kind, but does not read the expressions inside
tables and indexes. Its plain `sqlite3` connections never evaluate a `DEFAULT`, so `PRAGMA integrity_check` answers
`ok`. Without the pragma, an archive whose column has `DEFAULT (regexp(…))` would pass the check, and in the server
every insert that omits that column would run SQLAlchemy's Python `regexp` with the archive's pattern and value,
through the async engine too.

The other calls are stopped at the check: an index's expression or a generated column calling such a function at
`describe_database()`, a `CHECK` at the post-migration fixes' `integrity_check`. Either way the check ends with
`database_damaged`, unless an upgrade runs before and fails on the `CHECK` first (`upgrade_failed`)
([Functions the Schema Calls](#restore-schema-functions)).

**Why the reset, last.**

- SQLAlchemy calls the listeners registered on a class before those of one engine, so this one runs before the
  dialect's `on_connect()` registers `regexp` and `floor`. Its `PRAGMA journal_mode=WAL` makes SQLite read the schema
  right then.
- SQLite marks a call as the schema's own only when it finds the function, and checks nothing again later. Read at
  that moment, a `CHECK` or an index's expression calling `regexp` would run SQLAlchemy's Python function at each
  insert into its table, `trusted_schema` off or not.
- `writable_schema=RESET` drops that reading: SQLite reads the schema again at the next statement that needs it, with
  the functions registered and `trusted_schema` off.
- **The cost.** One more read of the schema per new connection; both engines of `session.py` open a new connection for
  each use (`NullPool`).

**When SQLite refuses.**

- A `CHECK` or an index's expression calling `regexp`: at the first statement of the connection that needs the
  schema, a `SELECT` of another table included (`malformed database schema (<object>) - unsafe use of REGEXP()`).
- A `DEFAULT` calling `regexp` or `floor`: at the insert that needs it («unsafe use of regexp()»).
- The refusal comes at a statement, never inside the listener.

**Nothing of the app changes.** LibreFolio's own schema calls only the built-in `lower()` (the index
`ux_users_email_lower`, step 6 of migration `005_release_1_3_0_schema`). The pragma restricts only the SQL the schema
holds, never top-level SQL.

**In the upgrade's process too.** `backend/alembic/env.py` imports `backend.app.db.base`, so the package's
`backend/app/db/__init__.py`, which imports `session.py`. The upgrade's connections get `set_sqlite_pragma()` as well,
before `_schema_untrusted`, which `env.py` registers on its own engine. With the pragma off first and the schema reset
last, the rule holds there for a `DEFAULT`, a `CHECK` and an index's expression alike.

Tests: `./dev.py test db session-pragmas` (`backend/test_scripts/test_db/test_session_pragmas.py`), through a sync and
an async engine:

- `trusted_schema` at 0 on two new connections in a row;
- a `DEFAULT` calling `regexp` or `floor` refused at the insert that needs it, nothing written;
- a `CHECK` calling `regexp` through `REGEXP` refused at the first statement of every new connection, a `SELECT` of
  another table included, both tables left as the archive wrote them;
- guards: `foreign_keys`, WAL and `busy_timeout` unchanged; `lower()`, `length()` and `abs()` in the schema; `REGEXP`,
  `regexp_match` and `floor` in a statement's own SQL; the schema at head, migrated under the listener, taking a user
  through the async engine.

## 📂 The Copy and Its Room {: #restore-copy }

`_stage()` unpacks the archive into the [work folder](../database/data_directory.md#work-folder),
`<work>/jobs/stage-<stage id>/` (`paths.stage_work_dir`). Only the report, `report.json`, stays in
`.restore/stage/<stage id>/` on the data directory. `stage_data_dir()` names the copy: the work folder's, or `data/`
inside the stage for a check an earlier version left there.

- **Free space** on the copy's disk, before anything is unpacked (`_check_space`): every entry, twice the database for
  the upgrade, and a margin (`space_needed`); otherwise `no_space`, with `missing_bytes` in the check's state (the
  bytes the work folder lacked). A disk that fills while the copy is written ends `no_space` with `missing_bytes`
  `null`. Either way the hosting panel reads the need in [`space_needed`](endpoints.md#space-needed).
- **The space limit and the disk at the restore's peak**, after the copy is up to date (`with_storage_limit`):
  [How Much Room](backup-restore-apply.md#backup-restore-measures). The report also carries `safety_backup_bytes`.
- **Not past a start.** The start's `sweep_work_folder()` keeps the copy of the restore not finished yet (every copy
  when the restore's state cannot be read), and every copy while a check runs; any other goes, with its report and
  check state ([Leftover Files](secure-backups-leftovers.md#backup-leftovers)).
- **Removed together.** `remove_stage` removes the copy and its report; `drop_copy` the copy only, so a check the space
  limit refused still says why.

### 🔑 A Password Tried on the Copy {: #restore-verify-password }

`POST /backup/restore/stage/{stage_id}/verify-password` compares a password with the hash an active administrator has in
the copy (`stage_peek.verify_admin_password()`). `matches` says whether it is the right one, `reason` why it will let
nobody in after the restore:

| `reason` | `matches` | When |
|---|---|---|
| `no_password` | `false` | The account signs in only from the [provider](sign-in-provider.md) |
| `password_login_off` | `true` | The password is right, but nobody will use one |

The second reason mixes two sources, as the start after the restore will: the variable, the profile and the provider of
**this** instance with the `password_login` setting of the **copy**. `password_login.state_with()` holds the rule, the
same one the sign-in reads.

**On a managed instance the tries are limited**, since a right password can keep the owner's account open after the
restore. This route and [the confirmation](backup-restore.md#backup-restore-owner-password) share one count,
`login_throttle.check_restored_password()` ([Failed Sign-in Limit](passwords.md#login-limit)):

- Ten wrong passwords in fifteen minutes, per signed-in account and client address. The next try, right or wrong,
  answers `429` `TOO_MANY_ATTEMPTS` with `Retry-After`, and no password is looked at.
- **Nothing empties the count early**: whoever knows one password of the backup would otherwise get ten fresh tries at
  another.
- An instance that is not managed counts nothing here, and neither does one with `LIBREFOLIO_LOGIN_LIMIT=off`: the
  switch of the sign-in limit turns this one off too.

The app draws its box, «Check a password before you restore», only where no owner is to be chosen (`canVerify` in
`RestoreReportModal.svelte`).

## 📏 The Restore Limit {: #backup-restore-limit }

The upload limit bounds the archive as it travels, compressed. The check unpacks what the manifest declares: those
sizes equal the zip's headers and the reads stop at them, so nothing unpacks past its declared size. But a small
archive can declare far more than the disk holds, deflate reaching about 1000:1. `LIBREFOLIO_BACKUP_MAX_RESTORE_MB`
caps the declared total.

!!! example "A limit of 4000 MB"

    In the `managed` profile the upload limit is 500 MB, so the restore limit is 8 × 500 = 4000 MB. An archive of
    300 MB whose manifest declares 1 200 MB passes; one of 10 MB that declares 5 000 MB is refused before a byte is
    unpacked.

**The reader.** `backup_max_restore_mb()` (`config/backup.py`, beside the upload limit's), in megabytes, `0` for no
limit.

- A value set wins, `0` included. Anything but a whole number of ASCII digits raises `BackupConfigError`
  `BACKUP_MAX_RESTORE_MB_INVALID`.
- Unset or blank: `0` in the `selfhosted` profile. In any other, `RESTORE_TO_UPLOAD_RATIO` (8) times
  `backup_max_upload_mb()`, `0` when that is `0`.
- It then raises what the upload limit raises (`BackupConfigError`, `ProfileDefaultError`): it fails closed through the
  upload limit's own entry.
- It has no entry of its own in `ENVIRONMENT_PROFILE_DEFAULTS` ([Settings](../settings/index.md)): a multiple, it follows a
  provider's own upload limit.

**Why 8.** SQLite databases deflate about 4:1 (measured: the test database 4.1×, a 52 MB synthetic price history
3.9×); uploads (images, PDF, XLSX) about 1:1. An archive heavy with its database sits near 4×: a ratio of 4 would
refuse it at the upload limit. 8 leaves it twice its room, and still cuts deflate's worst case by more than 100.

**The check.** `stage_archive(..., max_unpacked=)` takes the limit in bytes, `None` for no limit.

- `_stage` adds up the sizes of `manifest.files` after `_checked_entries()`, which holds each entry to the manifest,
  and before `_check_space()`. So a total above the limit is refused first: `StagingError` `unpacked_too_large`,
  «Unpacked, the archive is larger than this LibreFolio accepts for a restore».
- Nothing is unpacked, and the stage is removed, as for any refusal.
- A secure archive is decrypted first, about its own size, which the upload limit bounds, then measured the same way.
- `unpacked_too_large` is one of `RestoreErrorCode` (`schemas/backup.py`).

**Its callers.**

- `POST /backup/restore/stage` reads it with `_restore_limit()`, as `_upload_limit()` reads the upload limit. It turns
  megabytes into bytes (× 1024²) and `0` into `None`, and passes it through
  `restore_jobs.start_check(..., max_unpacked=)` and `_run_check()`.
- A limit the route cannot read is logged as an error and answered `503` `backup_restore_unavailable`
  ([The Routes](backup-restore.md#backup-restore-routes)).
- `backup restore` reads the same variable in `_check_on_a_copy()`. A limit it cannot read gives
  `❌ <message> (backup_restore_unavailable)` and exit `1` before the check; a refusal gives the usual
  `❌ … (unpacked_too_large)`. `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` lifts it for one command.
- The startup checks report a limit that cannot be read (`backup.restore_limit`,
  [Configuration Checks of the Backup](secure-backups-leftovers.md#backup-config-checks)).

Tests: `./dev.py test services backup-staging` (under, at and over the limit, refused before any byte is written, a
secure archive, `None` for no limit) and `./dev.py test services backup-checks` (the reader in each profile, and its
check).
