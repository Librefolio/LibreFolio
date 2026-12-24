# 📦 Create an Archive {: #create-an-archive }

**Where: terminal of the server, LibreFolio folder** (Docker: [inside the container](docker.md#backup-docker)).

```bash
# Keep an archive in its own folder of <data dir>/backups/, and print its SHA-256
pipenv run ./dev.py backup create

# Copy it into another folder instead, which must already exist
pipenv run ./dev.py backup create -o /mnt/nas/librefolio/

# Or give the archive a name of your own
pipenv run ./dev.py backup create -o /mnt/nas/librefolio/before-update.zip

# A secure archive (.lfbk): the password is asked twice
pipenv run ./dev.py backup create --encrypt -o /mnt/nas/librefolio/
```

Result: the zip archive, in the place chosen with the options below, and its checksum printed.

---

## ⚙️ Options {: #create-options }

### `-o`, `--output PATH` {: #create-output }

**The archive is copied there**, and nothing stays in `backups/`. An existing folder gets the archive with its default name; any other path, even with a trailing `/`, is the archive's file, which must not exist and is never renamed.

**Default**: **the archive stays on the server**, in a folder of its own in `backups/`: `backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip` (moment, origin `cli`, short code), moved there from the [work folder](../filesystem.md#work-folder) once built. It appears in **Settings › Administration › Backup** and in the automatic clean-up: [Backups Kept on the Server](../backup_restore/kept.md#kept-backups).

The path is checked before the backup starts: the command must be able to write there.

```mermaid
flowchart LR
    B["Built in<br/>the work folder"] --> O{"-o given?"}
    O -- no --> K["Kept in its folder<br/>of backups/"]
    O -- yes --> M{"-o receives it?"}
    M -- yes --> X["Moved there"]
    M -- no --> L["Loose file<br/>in backups/, exit 1"]
    L -. backups/ refuses too .-> J["Stays in the work folder:<br/>move it now"]
```

Every archive is built in the [work folder](../filesystem.md#work-folder) first, outside the data directory, whatever `-o` says; its state is written in `backups/.jobs/`, so `backups/` must be a real folder even with `-o`.

### `--encrypt` {: #create-encrypt }

A [secure archive](secure.md#backup-secure) `.lfbk`, with the password asked twice at the terminal.

**Default**: off, a zip archive.

### `--password-file FILE`, `--password-stdin` {: #create-password }

A secure archive with the password from a file or from the standard input, without `--encrypt`.

**Default**: off. Where the password can come from: [A Secure Archive](secure.md#secure-password).

### `--recipient age1…`, `--sealed` {: #create-sealed }

A [sealed archive](sealed.md#backup-sealed) `.tar`, with no password to give.

**Default**: off.

---

## 💡 Good to Know {: #create-good-to-know }

- ✅ It ends with `✅ Backup written: <path>`, the size, the time taken and `SHA-256: <checksum>`: compare that checksum with the file's once it is on another disk. Exit code `0` when the archive is where you asked, warnings included; `1` otherwise, and for a [damaged database](#create-damaged) without `-o`.
- 🟢 The server keeps working, and writing: the database is copied with SQLite's `VACUUM INTO`, a consistent snapshot, then the copy goes through the integrity check and the foreign-key check. A copy that fails the integrity check is made again, up to three copies.
- 🏷️ The name is the moment the backup starts, in UTC: `librefolio-backup-20261015-121500.zip` (`.lfbk` for a secure archive). A name already in an `--output` folder becomes `…-2.zip`, then `-3`: an archive never replaces a file.
- 🚦 One backup at a time: with another one running, the command stops and asks you to try again later.
- 🔒 Without a password the archive is not encrypted: it is written `0600`, for its owner only. Keep it, with every copy, as private as the data directory. The command reminds you: `🔒 The archive holds every user's data: keep it private.`

??? info "💽 Space, and an `-o` that fails"

    - **Space** is checked before writing, in the work folder, and again before a kept archive moves to `backups/`: [The Space a Backup Needs](../backup_restore/space.md#backup-space). For a kept backup the [automatic clean-up](../backup_restore/kept.md#backup-cleanup) may make room first. Too little, or a disk or quota that fills up during the backup → `❌ Backup failed (backup_no_space): not enough free space`.
    - With `-o` on another disk than the work folder, the space there is checked once the archive is built and its size known. The missing folders of `-o` are created only at the move, so a failed backup leaves no empty folder behind.
    - **An `-o` that cannot receive the finished archive**: a file with that name appeared meanwhile, folders that cannot be created, the other disk full, a write error. The archive stays in `backups/` as a loose file, outside the list of kept backups and never removed by the automatic clean-up. Exit code `1`.
    - A move that fails half-way leaves no partial file behind.
    - **`backups/` must be a real folder**, never a link to a NAS or another disk: every backup records its state there, even with `-o`. A link, or a file, in its place → `❌ <data dir>/backups is not a plain folder (a link, or a file): …`.
    - A secure archive ends with `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.`

### 🩺 A Damaged Database {: #create-damaged }

When three copies out of three fail the integrity check, something in the database is damaged:

- **Without `-o`** the backup is not kept in `backups/`, so it never takes the place of a sound one. The command prints `❌ Backup not kept: the database failed its integrity check, three copies out of three`, then the path of the archive in the [work folder](../filesystem.md#work-folder), and ends with exit code `1`. Move the archive now if you want it: the next start of the server removes it, and so does the next backup after an hour.
- **With `-o`** the archive goes where you asked, with a warning and exit code `0`.

How to go back to a sound database: [A Damaged Database](../backup_restore/damaged_database.md#damaged-database).

??? note "⚠️ Warnings and errors — what the messages mean"

    **Warnings**: the archive is written all the same.

    - `The database failed its integrity check` (with `-o`; without it, see [A Damaged Database](#create-damaged)) or `The database has foreign-key violations`: the database is in the archive as it is; `backup inspect` shows the result of the check.
    - `Left out (<n>): links, special files, files or folders that could not be read, or files removed during the backup`, then the entries, at most 50: they are not in the archive. Links are never followed, even when a whole folder such as `custom-uploads/` is a link to another disk.
    - `The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`: a [secure archive](secure.md#backup-secure) without the key.

    **Not where you asked**: the archive is written, exit code `1`.

    - `⚠️ <reason>: the archive was written to <path> instead`, then the usual lines: `-o` could not receive the archive, which is in `backups/` as a loose file, outside the list of kept backups. Move it where you want it.
    - `❌ The archive could not be moved to --output`: `backups/` could not receive it either. It is in the [work folder](../filesystem.md#work-folder): move it out now, because the next start of the server removes it, and so does the next backup after an hour.

    **Errors**: no archive written, exit code `1`.

    - `❌ No data directory at <path>` or `❌ No database at <path>: nothing to back up`: the command uses the [data directory](../filesystem.md) LibreFolio is configured with; check `LIBREFOLIO_DATA_DIR`.
    - `❌ <path> already exists: choose another name or folder`, `❌ <path> is not a folder: choose another path` (a file stands where the path needs a folder) or `❌ cannot write into <folder>: choose another folder, or run the command as a user who can`: `-o` cannot receive the archive. The backup has not started.
    - `❌ <data dir>/backups is not a plain folder (a link, or a file): …`: make `backups/` a real folder again. `❌ The backup could not run in <data dir>/backups: <reason>`: the backup's folder cannot be made there, for example because the data directory is not writable.
    - A `❌` line naming a folder of the work folder: it breaks one of the rules of [`LIBREFOLIO_WORK_DIR`](../configuration/server.md#librefolio-work-dir) (a link, a file, another user's, readable by others).
    - `❌ Backup failed (backup_no_space): not enough free space`: not enough space at the start, or a disk or quota that filled up during the backup, even in the middle of a file. Free some space on the disk of the work folder, or, for a kept backup, on the disk of the data directory.
    - `❌ Backup failed: the database is damaged (backup_database_damaged)`: part of the database file cannot be read, so no copy of it can be made. Follow [A Damaged Database](../backup_restore/damaged_database.md#damaged-database).
    - `❌ Backup failed (backup_failed): the cause is in the log above`: any other error, for example a read error half-way through a file being copied into the archive.
    - Part of a file cannot be taken out of a zip, so that whole backup stops; a file that fails before the copy is left out with the warning above instead.

## 🗃️ Where the Backups Stay {: #backup-kept }

Command and app leave the finished backups in `backups/`, one folder each: `librefolio-backup-<date>-<time>-<origin>-<id>`, origin `cli` for the command and `ui` for the app.

`backups/.jobs/` holds the state of a backup in progress, of one that failed, and of a hosting panel's backup until the panel deletes it, about an hour after its end at most. Their files are in the [work folder](../filesystem.md#work-folder).

| What to do with them | Where |
| --- | --- |
| List, download, delete them | **Settings › Administration › Backup**, or **Files › Backups** (administrators only): [Backups Kept on the Server](../backup_restore/kept.md#kept-backups) |
| Delete the oldest by themselves, never the latest nor the latest sound one: total size and maximum age, both optional | [Automatic Clean-up](../backup_restore/kept.md#backup-cleanup). The command applies them after each backup, as the app does |
| Check or restore a kept archive from the command line | `backup inspect` or `backup restore`, with the path printed by `backup create` |

💽 A copy on the disk of your data is not a real backup: copy the archive to another disk, or use `--output`.

??? info "Data from an earlier version"

    A folder whose origin is `panel` holds a hosting panel's backup kept by an earlier version: the list shows it as **Hosting panel** ([On the Disk](../backup_restore/kept.md#on-disk)).
