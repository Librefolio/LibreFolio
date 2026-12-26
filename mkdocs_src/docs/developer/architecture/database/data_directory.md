# 📂 Data Directory on Disk {: #data-directory }

Everything LibreFolio keeps lives under one data directory: the database, the uploads, the broker reports, the logs,
the backups. What a job needs only while it runs, and copies that can be fetched again, live in two folders outside it
([below](#outside-folders)). The admin view of the same layout is [Filesystem Structure](../../../admin/filesystem.md).

## 📍 Which Directory

`get_data_dir()` (`backend/app/config/__init__.py`) picks the root:

| Mode | Variable | Default |
|------|----------|---------|
| Production | `LIBREFOLIO_DATA_DIR` | `backend/data/prod` |
| Test | `LIBREFOLIO_TEST_DATA_DIR` | `backend/data/test` |

A relative path resolves from the project root.

At every startup, `ensure_data_dirs()` creates `sqlite/`, `custom-uploads/`, `broker_reports/{uploaded,parsed,failed}/`
and `logs/`. Outside test mode it also writes the `.librefolio-production-data` marker.

`validate_test_data_dir()` refuses a test root that overlaps a production root, lies inside a marked one, or aliases
one of its paths (the instance key, `.sqlite-tmp/` and `cache/` included).

## 🗂️ What Is Inside

Paths are relative to the data directory; the writers are under `backend/app/`.

| Path | Written by | Content |
|------|------------|---------|
| `sqlite/app.db` (+ `-wal`, `-shm`) | the engines of `db/session.py` | The database; every connection sets `journal_mode=WAL` and `foreign_keys=ON` |
| `sqlite/app.db.post-migration.lock` | `db/post_migration/` | Empty lock of the [post-migration fixes](post_migration.md#post-migration-fixes), created `0600`, opened with `O_NOFOLLOW`, never deleted |
| `sqlite/app.db.pre-<fix ids>-<UTC>.bak` | `db/post_migration/` | Backup kept after a failed fix |
| `custom-uploads/<uuid>.<ext>` + `<uuid>.json` | `services/files/static_uploads.py` | An uploaded file and its sidecar ([below](#uploads)) |
| `custom-uploads/.avatars_seeded` | `seed_default_avatars()` in `services/files/static_uploads.py` | Marker: the default avatars were copied |
| `broker_reports/` | `services/brim/storage.py` | Reports and sidecars by status and broker, plus `.locks/` ([File Lifecycle](../../backend/brim/architecture/files.md#file-lifecycle)) |
| `logs/librefolio.log` | `logging_config.py` | The server log ([below](#logs)) |
| `scheduler_state.json` | `services/platform/scheduler/state.py` | The scheduler's last runs ([below](#scheduler-files)) |
| `.scheduler.lock` | `services/platform/scheduler/run_lock.py` | Lock that serialises the scheduler's runs ([below](#scheduler-files)) |
| `data_changed.json` + `.data_changed.lock` | `services/platform/data_mark.py` | When data last changed, and the lock of its writers ([The data-changed mark](../security/endpoints.md#data-changed-mark)); not in a backup, and a restore does not swap them |
| `secrets/instance.key` | `services/platform/instance_key.py` | The [instance key](../security/secrets.md#instance-key), when no variable gives it ([below](#instance-key-file)) |
| `.sqlite-tmp/` | `config/work_dir.py` (`prepare_sqlite_tmp_dir()`) | SQLite's temporary files ([below](#sqlite-tmp)) |
| `scenario_catalog/{historical,hypothetical}/` | the administrator | Optional host scenarios ([Scenario Catalogue](../../backend/risk/architecture/data_quality.md#scenario-catalog)); carried whole by an instance backup |
| `backups/` | `services/platform/instance_backup/paths.py` (`BACKUPS_FOLDER`) | The instance-backup archives, never archived themselves; the background jobs keep their state in `backups/.jobs/<job id>/`, their work files in the [work folder](#work-folder) |
| `backups/last-backup.json` | `services/platform/instance_backup/last_backup.py` | When the last sound backup was completed, and since when it is counted ([below](#last-backup)) |
| `.restore/` | `services/platform/instance_backup/paths.py` (`RESTORE_FOLDER`) | The restore's own folder, never archived ([below](#restore-folder)) |
| `attempt_limits.sqlite3` (+ `-wal`, `-shm`) + `.attempt_limits.lock` | `services/platform/attempt_store.py` (`ATTEMPTS_FILE`) | The attempts the sign-in and email limits count, and the lock of its opening ([The Stored Limiter](../../backend/email/limits.md#attempt-store)); permissions `600`; not in a backup, and a restore does not touch it |
| `panel_tickets.sqlite3` | `services/platform/hosting_panel/ticket_registry.py` (`REGISTRY_FILE`) | The hosting panel's registry of used tickets: a small SQLite file of its own, created on first use with permissions `600`; not in a backup, and a restore does not touch it |

## 🖼️ Uploads {: #uploads }

- **Sidecar.** Each `<uuid>.json` holds `id`, `original_name`, `extension`, `mime_type`, `size_bytes`, `uploaded_at`,
  `uploaded_by_user_id`, `description` and `scope`
  ([Uploaded Files: Common and Personal](../security/requests-and-errors.md#upload-scope)).
- **In blocks.** `store_stream()` (`backend/app/utils/runtime/upload_files.py`) copies the received file to its folder in
  blocks of 1 MiB, never whole in memory. The broker reports are stored the same way.
- **Provisional name.** Until it is whole, the file is `.<uuid>.<ext>.part` beside its final name; then it is synced and
  renamed. An error leaves nothing. An instance backup skips the provisional files (`is_provisional_upload()`).
- **After a kill.** The writer holds an `flock` on the provisional file. The startup step `upload-leftovers` removes
  those nobody holds.
- **Atomic sidecar.** The sidecar is written to a temporary file, then renamed
  ([File Upload](../../frontend/components/core-ui/file-upload.md)).
- **Default avatars.** The avatars of `backend/staticResources/Avatars/` (PNG in the repository, WebP in the Docker
  image) are copied with uploader `0` (system). Without the `.avatars_seeded` marker, the next start copies them again.

??? info "Sidecars without `scope`"

    `scope` is absent from the sidecars of the seeded avatars and from those an earlier version wrote.

## 📜 Logs {: #logs }

`logs/librefolio.log` holds structlog `JSONRenderer` lines. A `TimedRotatingFileHandler` rotates it every Monday in
UTC (`when="W0"`, `utc=True`) and keeps 52 archives (`backupCount=52`). Its rotator gzips each archive to
`librefolio.log.<date>.gz`.

## ⏰ Scheduler Files {: #scheduler-files }

- **`scheduler_state.json`** holds the last run of the `current_price` and `history_sync` jobs. With it: the count of
  items a provider's pause deferred (`last_items_deferred`) and their `retry_at`, the failures in a row
  (`consecutive_failures`) and `next_attempt_at`, the end of the wait after them
  ([Provider Pauses and Failures](../../backend/scheduler/pauses_and_failures.md#pauses-and-failures)). It is written then renamed; a
  missing or corrupt file means a fresh state.
- **`.scheduler.lock`** serialises the scheduler's runs across the worker processes
  ([Several Workers](../../backend/scheduler/workers.md#cross-process-lock)). An exclusive `flock`; the file is created `0600`
  by the first run that takes it, opened with `O_NOFOLLOW`, and never deleted.

!!! warning "Never delete `.scheduler.lock` while LibreFolio runs"

    The file is safe to leave in place. It is not used where Python has no `fcntl`.

## 🔑 Instance Key File {: #instance-key-file }

`secrets/instance.key` exists only when neither `LIBREFOLIO_INSTANCE_KEY` nor `LIBREFOLIO_INSTANCE_KEY_FILE` is set.

- **Created** by the first `derive_key()` call, not by `ensure_data_dirs()`: `secrets.token_urlsafe(32)` and a
  newline (43 characters, 44 bytes), folder `0700`, file `0600`.
- **Published with a hard link**, so the first key wins; then never rewritten.
- **A file that goes missing** is generated again: see the [known limitation](../security/secrets.md#instance-key).

## 🧮 SQLite Temporary Files {: #sqlite-tmp }

SQLite's temporary files (a large sort, a temporary index or table) hold the instance's data, so they stay in the data
directory: `.sqlite-tmp/`, `0700`. Two functions of `backend/app/config/work_dir.py` share the work:

- `point_sqlite_tmp_dir()` sets `SQLITE_TMPDIR`, writing nothing. SQLite reads the variable once, when the `sqlite3`
  module is imported (measured on SQLite 3.53: a value set later, even before the first connection, is ignored). So
  `backend/app/main.py` calls it at its top, before the imports that load `sqlite3`; `dev.py backup` calls it once it
  runs as the data directory's owner, before it imports anything that loads it (`_use_sqlite_tmp_dir()` in
  `scripts/backup_cli.py`). Until the folder exists, SQLite uses the system's temporary folder.
- `prepare_sqlite_tmp_dir()`, the startup step `sqlite-tmp`, creates the folder and empties it, before the restore's
  steps open a database ([Startup](../overview/startup.md#startup-steps)). The command line never empties it: a running
  server shares it.
- A `SQLITE_TMPDIR` the operator set to another folder is kept as it is, and never emptied. A value that names a
  `.sqlite-tmp` folder is LibreFolio's, inherited from a parent process: replaced by the process's own.
- The test `test_sqlite_really_writes_its_temporary_files_in_the_data_directory` (`test_work_dir.py`) checks where
  SQLite's temporary file really lands, in a child process that imports the app.
- Emptying it never takes a file from a running process: SQLite unlinks its temporary files as soon as it opens them.

## 📁 Outside the Data Directory {: #outside-folders }

`backend/app/config/work_dir.py` names two folders that hold nothing the instance cannot lose:

| Folder | Variable | Default |
|--------|----------|---------|
| Work | `LIBREFOLIO_WORK_DIR` | `<tempfile.gettempdir()>/librefolio-<euid>` |
| Cache | `LIBREFOLIO_CACHE_DIR` | `<tempfile.gettempdir()>/librefolio-cache-<euid>` |

Each gets one subfolder per instance, `instance_id()`: eight hex digits of the SHA-256 of the data directory's real path.
Two instances on one machine, or two test lanes, never share one. The default base carries the process's effective user id (`_default_name()`): a base folder
another user of the machine created first is never this process's, so it never stops the start; none on Windows.

**The rules**, checked each time a folder is asked for (`ensure_work_dir()`, `ensure_cache_dir()` and their `_subdir`
forms):

- an absolute path, never inside the data directory nor holding it (`_paths_overlap()`);
- base and instance folder created `0700`; an existing one must be a folder itself (`lstat`, not a link), owned by the
  process's effective user, with no group or other bits.

Otherwise `WorkDirError`, whose message names the folder and the variable. The startup step `work-folders` checks both,
so a folder that breaks a rule stops the start ([Startup](../overview/startup.md#startup-steps)).

### 🛠️ Work Folder {: #work-folder }

`<work>/jobs/` holds the jobs' files (`services/platform/instance_backup/paths.py`):

| Path | Content |
|------|---------|
| `backup-<job id>/` (`backup_work_dir()`) | A backup's database copy, its zip, a secure one's `.lfbk`, a sealed one's `.tar` |
| `upload/<upload id>` (`uploads_dir()`) | The archives uploaded for a restore check |
| `check-<stage id>/` (`check_work_dir()`) | A secure archive decrypted for its check, removed with its folder when the check ends |
| `stage-<stage id>/` (`stage_work_dir()`) | The unpacked copy of a checked archive, until the check is dropped or the restore ends ([The Copy and Its Room](../security/restore-check.md#restore-copy)) |
| `inspect-<random>/` | The decrypted archive of `dev.py backup inspect` |

- **At every start**, `sweep_work_folder()` (`instance_backup/leftovers.py`) empties `jobs/`. It skips the `backup-*`
  folders while the backups' run lock is held, `upload/`, `check-*` and `stage-*` while the lock of the checks is held,
  the copy of a restore not finished yet, and an `inspect-*` younger than an hour: the server and the command line
  share the folder. So a check nobody confirmed does not survive a start.
- **A kept backup** moves, once built, to `backups/.jobs/<id>/` (`jobs._place_on_volume()`, then `_keep()`).
  `move_durably()` (`utils/runtime/durable_files.py`) renames on one file system and copies through `.part` across two.
  Across two, the move is refused `BackupNoSpaceError` when the data disk would keep less than
  `storage_limit.disk_reserve_bytes()` free after it.
- **Room by the clean-up.** Before that refusal `_place_kept()` asks `retention.make_room()`: it plans the clean-up with
  the new archive counted, and removes the planned backups only if their sizes cover what is missing. The latest backup
  and the latest sound one there are stay until the new one is placed, since the move may still fail. A restore's safety
  backup never asks.
- **A backup not kept** leaves its archive in its work folder; `job_archive()` finds it there (`_archive_path()`).
  `delete_job()` and the expiry, an hour after its end, remove the work folder with the job. Three kinds: `keep=False`
  (`backup create -o`), a hosting panel's origin, and one with the warning `database_integrity`. A restore's safety
  backup is kept with that warning too, or a damaged instance could never be restored.

### 🔤 PDF Font Cache {: #pdf-font-cache }

`<cache>/pdf-fonts/<package>/<file>` holds the PDF viewer's CJK fonts, fetched once by the server and kept only when
their sha256 matches `pdf_font_hashes.json` ([The PDF Viewer's CJK Fonts](../security/response-headers-third-party.md#pdf-fonts)).

- A font is written to a temporary name in the same folder, then renamed; a file of the wrong size is fetched again.
- LibreFolio never removes a font. The cache folder is safe to delete, and never archived by a backup.
- At every start, `remove_legacy_cache()` (`services/files/pdf_fonts.py`) removes `cache/pdf-fonts/` from the data
  directory when it finds one, and `cache/` when left empty; it logs the bytes freed. Nothing through a link.

### 🎨 Icon Cache {: #icon-cache }

`<cache>/icons/` holds the instance's copies of icons of other sites, two files per icon (`.img`, `.json`) named after the
sha256 of the address ([The Copies on Disk](../security/icons.md#icon-cache)). LibreFolio keeps it within 20 MB, removing
the entries used least recently; deleting it only means the icons are fetched again.

## 🗓️ Date of the Last Backup {: #last-backup }

A job's state goes with the job, so it cannot say when the last backup was made. `backups/last-backup.json`
(`last_backup.py`) can, with two dates: `sound_at`, when the last sound backup was completed, and `counting_since`, where a
reminder counts from while there is no backup.

- **What counts.** A backup from the app, the command line or the hosting panel, once it is built, kept or not.
  `last_backup.recorded()` writes it right before the job's state says `done`, so who reads that state finds the date.
  If that state cannot be written, the date goes back to what it was.
- **What does not.** A backup with the warning `database_integrity`, whose database is damaged, and a restore's safety
  backup. Both leave the file as it is. `last_backup.is_sound()` is the rule, and the clean-up never removes the latest
  backup it accepts (`retention._always_kept()`).
- **The start of the count.** The first start that finds no file writes now (the startup step `last-backup`), on a new
  instance as on an upgraded one. The backups already kept are not looked at.
- **What it outlives.** Neither the clean-up nor the deletion of a backup touches the file. It is not in the archive and
  a restore does not swap it, so a restore on the same machine does not take the date back.
- **Reading.** `last_backup.read()` gives both dates. `None` means nothing is known: the file is missing or cannot be
  read. A start leaves an unreadable file as it is, with a warning in the log; the next sound backup writes it again.
- **A write that fails** is logged. It never changes how the backup ended, nor stops the start.

## ♻️ Restore Folder {: #restore-folder }

`.restore/` is never archived. It holds:

- the report of each check (`stage/<stage id>/report.json`) and its state (the uploaded archives and the unpacked
  copies are in the [work folder](#work-folder));
- the restore confirmed for the next start (`restore.json`);
- while a restore is applied, a folder copied from another file system before its rename (`incoming/<folder>`);
- the hash of the outcome's one-time ticket (`outcome-ticket.json`).

The safety backup a restore makes before it replaces the data is an ordinary kept backup in `backups/`, origin
`pre-restore` ([The Safety Backup](../security/backup-restore-apply.md#backup-restore-safety-backup)).
