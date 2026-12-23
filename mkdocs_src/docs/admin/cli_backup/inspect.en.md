# 🔍 Check an Archive {: #check-an-archive }

**Where: any installation**, with the server running or stopped; it needs no data directory, except for a secure archive (below). Docker: [inside the container](docker.md#backup-docker), with the container's path.

```bash
# Check every entry against the manifest, and show what the archive holds
pipenv run ./dev.py backup inspect /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip

# Faster: compare the entry names with the manifest, without reading the entries
pipenv run ./dev.py backup inspect /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --no-verify
```

Result: the report of the archive, and `✅ Every entry matches the manifest` once the size and SHA-256 of every entry are compared with the manifest.

- 📋 The report: who made the archive and when (`Made by LibreFolio <version> (cli) on <date> UTC`), the database's migration revision, its size and integrity check, rows and tables, number and size of the files, whether the instance key is included.
- 🔐 A secure archive, recognised by its first bytes whatever its name, asks the password first, once. The report adds `Secure backup: decrypted with its password`.
    - It is decrypted (`🔓 Decrypting <path>`) into a private folder `inspect-…` of the [work folder](../filesystem.md#work-folder), outside the data directory, removed at the end even if the command fails: the data directory is needed, and room in the work folder for the decrypted archive, about the size of the `.lfbk`.
    - A folder left by an `inspect` interrupted abruptly (power cut, `kill -9`) is removed by the next `inspect`, or by the next start of LibreFolio, once it is an hour old: a younger one may be another `inspect`'s, still running.
    - Wrong password: `❌ The password does not open this backup (wrong_password)`; `password_required`, `envelope_damaged` and `envelope_unsupported` are among the [refusals of a restore check](dry_run.md#dry-run-refusals).
- ❌ It exits with `1` when entries are missing, differ from the manifest or are not in it (the first five of each kind).
- ❌ It exits with `1` too when the file is not a readable archive: the message ends with a code, such as `archive_unreadable` (not a zip, or cut short), `manifest_missing`, `manifest_unknown_format` (not a LibreFolio backup) or `manifest_newer_format` (made by a newer LibreFolio: check it with that version or a newer one).

---

## ⚙️ Options {: #inspect-options }

### `--no-verify` {: #inspect-no-verify }

Compares only the entry names, without reading them: `ℹ️ The entry names match the manifest; their contents were not read (--no-verify)`.

**Default**: off: the size and SHA-256 of every entry are compared with the manifest.

### `--password-file FILE`, `--password-stdin` {: #inspect-password }

The password of a secure archive, from the same sources as `create` ([Where the Password Comes From](secure.md#secure-password)); a `.zip` ignores them.

**Default**: asked at the terminal.

### `--identity-file FILE` {: #inspect-identity }

The private key of a [sealed archive](sealed.md#backup-sealed).

**Default**: none.

---

## 🗂️ What the Archive Holds {: #what-the-archive-holds }

The archive has the layout of the data directory and holds only:

| Entry | What it is |
| --- | --- |
| `manifest.json` | The description of the archive, below |
| `sqlite/app.db` | The copy of the database |
| `custom-uploads/` | The files uploaded in the app |
| `broker_reports/` | The broker reports |
| `scenario_catalog/` | Your own stress scenarios, if you added any |
| `secrets/instance.key` | In a [secure archive](secure.md#backup-secure) only, when LibreFolio generated the instance key: its text, outside the manifest's list of files. A restore reads it to re-encrypt the saved secrets, and never unpacks it |

Everything else stays out:

- `secrets/` (but `secrets/instance.key` in a secure archive), `logs/`, `scheduler_state.json`, the `backups/` folder and the `.librefolio-production-data` marker;
- SQLite's working files next to the database: `app.db-wal`, `app.db-shm`, `app.db.migrate.lock`, `app.db.post-migration.lock` and the `.bak` copies of the [post-migration fixes](../cli_tools/post_migration_fixes.md#post-migration-fixes). The copy of the database already holds what was waiting in `app.db-wal`;
- symbolic links and special files, never followed nor archived.

!!! warning "🔑 The instance key is in a secure archive only"

    A clear archive leaves out `secrets/`, with the [instance key](../configuration_secrets/instance_key.md#instance-key). Back it up separately ([Filesystem Structure → What to Back Up](../filesystem.md#what-to-back-up)) and keep the copy as private as the archives.

    Before you start LibreFolio on the data of a clear archive, put `secrets/` back with it: without its key, what LibreFolio encrypted can no longer be read.

    A [secure archive](secure.md#backup-secure) holds the key LibreFolio generated, never one from `LIBREFOLIO_INSTANCE_KEY` or `LIBREFOLIO_INSTANCE_KEY_FILE`: keep that one where you set it. With a copy of the key, a restore on another installation still reads the saved secrets of a clear archive: [The Instance Key of Another Installation](instance_key.md#backup-restore-instance-key).

??? info "📋 `manifest.json` — what it records"

    - the format, `librefolio-backup`, and its version;
    - the LibreFolio version that made the archive, how (`cli` for this command, `ui` for the web interface) and when, in UTC;
    - the database: the migration (Alembic) revision, the result of SQLite's integrity check, the number of foreign-key violations, the rows of each table and the ledger's control totals, the cash of every broker in each currency and the quantity of every position (an archive made before them has none);
    - every entry, the database first, with path, size and SHA-256;
    - whether the archive holds the instance key, and the SHA-256 of that entry: only a secure archive holds it.
