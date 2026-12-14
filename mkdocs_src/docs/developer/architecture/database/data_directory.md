# 📂 Data Directory on Disk {: #data-directory }

Everything LibreFolio writes lives under one data directory: the database, the uploads, the broker reports, the logs,
the backups. The admin view of the same layout is [Filesystem Structure](../../../admin/filesystem.md).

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
one of its paths (the instance key and the PDF font cache included).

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
| `cache/pdf-fonts/<package>/<file>` | `services/files/pdf_fonts.py` (`cache_dir()`) | The PDF viewer's CJK fonts ([below](#pdf-font-cache)) |
| `scenario_catalog/{historical,hypothetical}/` | the administrator | Optional host scenarios ([Scenario Catalogue](../../backend/risk/architecture/data_quality.md#scenario-catalog)); carried whole by an instance backup |
| `backups/` | `services/platform/instance_backup/paths.py` (`BACKUPS_FOLDER`) | The instance-backup archives, never archived themselves; the background jobs keep their state and work files in `backups/.jobs/<job id>/` |
| `.restore/` | `services/platform/instance_backup/paths.py` (`RESTORE_FOLDER`) | The restore's own folder, never archived ([below](#restore-folder)) |
| `panel_tickets.sqlite3` | `services/platform/hosting_panel/ticket_registry.py` (`REGISTRY_FILE`) | The hosting panel's registry of used tickets: a small SQLite file of its own, created on first use with permissions `600`; not in a backup, and a restore does not touch it |

## 🖼️ Uploads {: #uploads }

- **Sidecar.** Each `<uuid>.json` holds `id`, `original_name`, `extension`, `mime_type`, `size_bytes`, `uploaded_at`,
  `uploaded_by_user_id`, `description` and `scope`
  ([Uploaded Files: Common and Personal](../security/requests-and-errors.md#upload-scope)).
- **Atomic write.** The sidecar is written to a temporary file, then renamed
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

## 🔤 PDF Font Cache {: #pdf-font-cache }

`cache/pdf-fonts/<package>/<file>` holds the PDF viewer's CJK fonts, fetched once by the server and kept only when
their sha256 matches `pdf_font_hashes.json` ([The PDF Viewer's CJK Fonts](../security/response-headers-third-party.md#pdf-fonts)).

- A font is written to a temporary name in the same folder, then renamed; a file of the wrong size is fetched again.
- The folder is safe to delete, and never archived by a backup: `ARCHIVED_FOLDERS` of
  `services/platform/instance_backup/paths.py` does not hold it.

## ♻️ Restore Folder {: #restore-folder }

`.restore/` is never archived. It holds:

- the copies being checked (`stage/<stage id>/`);
- the uploaded archives and the state of each check;
- the restore confirmed for the next start (`restore.json`);
- the hash of the outcome's one-time ticket (`outcome-ticket.json`).
