---
title: "Temporary work lives outside the data directory; SQLite's temporary files live inside it"
category: decision
status: resolved
date: 2026-12-22
tags: [storage, backup, restore, sqlite, docker, configuration, release-1.5]
related:
  - decisions/restore-in-place-with-safety-backup
  - decisions/storage-limit-enforced
  - problems/sqlite-tmpdir-read-at-import
  - features/F-073
---

# Decision: a work folder and a cache folder outside the data directory

## Context

A backup copies the database, then writes its archive; a restore uploads an archive and unpacks it. All of it was
written in the data directory, so a job of a few minutes could fill the disk that holds the customer's data, and its
leftovers after a crash counted as data.

## Decision

The data directory holds only what the instance cannot lose. Two folders are outside it:

| Folder | Variable | Default | Emptied |
|---|---|---|---|
| Work | `LIBREFOLIO_WORK_DIR` | `<temporary folder>/librefolio-<user id>/<instance id>` | its `jobs/` at every start, running jobs skipped |
| Cache | `LIBREFOLIO_CACHE_DIR` | `<temporary folder>/librefolio-cache-<user id>/<instance id>` | never |

- **What goes where.** In the work folder: a backup being built, an archive uploaded for a restore, its unpacked copy, a
  secure archive opened to be read. In the cache folder: the PDF viewer's fonts, which can be fetched again.
- **The instance id** is eight hexadecimal digits of the SHA-256 of the data directory's real path, so two instances on
  one machine never share a folder.
- **The folders are checked, not trusted.** A shared temporary folder is where another user can prepare a trap: each
  folder must be a real folder (no link), owned by the process's user, closed to everyone else (`0700`), and neither
  inside the data directory nor around it. Otherwise the server does not start, and names the variable to change.
- **SQLite's temporary files go the other way.** They hold rows of the database, so they stay in the data directory, in
  `.sqlite-tmp/`, emptied at every start, unless the operator set `SQLITE_TMPDIR`
  ([[problems/sqlite-tmpdir-read-at-import]]).

## Options rejected

- **A folder of its own in the image** (`/app/work`): the system's temporary folder is the same rule everywhere, Docker
  included, and the variable is there to move it. A test keeps the Dockerfile without any `VOLUME`, which would put the work
  folder on a disk that is never emptied.
- **Encrypting the files of the work folder**: whoever gets into a running machine reads the instance key too. The files are
  private and removed right after use.
- **Space reserved on the volume in advance**: the aim was that no operation needs it.

## Consequences

- A backup that is not kept takes no room on the data's disk. A finished one is moved with `move_durably`: a rename, or
  a copy, a sync and a rename.
- A restore's check lives in the work folder: recreating the container loses it. Restarting in place does not
  ([[decisions/restore-in-place-with-safety-backup]]).
- The space a job lacked is now of one of two disks, so it is recorded per disk (`space_needed.py`), judged again on the
  free space of the moment, and given to the hosting panel ([[entities/hosting-panel-routes]]).

## Links

- Source: [[sources/instance-space-backup-and-panel-1-5]]
- Commits: `f9af5a3d5`, `4920db53d`, `31f68f8d6`, `4a5270195`, `59ee271dd`

## Source files

| Role | Path |
|------|------|
| The two folders, their rules, SQLite's folder | `backend/app/config/work_dir.py` |
| Backups built there and moved | `backend/app/services/platform/instance_backup/jobs.py` |
| Restore checks | `backend/app/services/platform/instance_backup/staging.py` |
| Space a job lacked | `backend/app/services/platform/instance_backup/space_needed.py` |
| Tests | `backend/test_scripts/test_services/test_work_dir.py`, `backend/test_scripts/test_services/test_backup_space_needed.py` |
| Admin guide | `mkdocs_src/docs/admin/filesystem.en.md` |
| Developer guide | `mkdocs_src/docs/developer/architecture/database/data_directory.md` |
