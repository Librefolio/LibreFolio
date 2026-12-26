---
title: "Finished backups stay on the server, in `backups/`, with a clean-up by size and age"
category: decision
status: resolved
date: 2026-11-05
tags: [backup, storage, files, settings, cli, release-1.5]
related: [entities/backup-router, decisions/api-routes-removed-without-deprecation, decisions/storage-limit-enforced, decisions/restore-waits-and-restores-from-kept-backup, decisions/restore-in-place-with-safety-backup, decisions/admin-notices-one-dot-per-occurrence, entities/hosting-panel-routes]
---

# Decision: backups stay in `backups/`

## Context
A backup used to be a file the user downloaded and the server forgot. Backups made from the command line, from the
app and by the nightly job lived in different places, nobody could see them together, and old ones were never
removed.

## Decision
- **One place.** Every finished backup, whatever made it (app, `dev.py backup create`, the nightly job), is kept in its
  own folder inside `backups/`. In Docker the folder, like `secrets/`, is readable only by LibreFolio's user.
- **One list.** The backups are shown in a `DataTable` (Settings › Backup and the Files › Backups tab) with origin,
  type, size and SHA-256, ready to download or delete. `dev.py backup create` without `--output` prints the SHA-256.
- **Clean-up by size and by age.** An administrator can set a maximum total size and a maximum age; the latest backup
  is always kept, and since 1.5 the latest sound one too (below).
- **A storage bar (FB-29).** The Files page shows administrators the space taken by the database, the uploaded files,
  the broker reports and the backups, against the disk or against a limit they can set
  (`LIBREFOLIO_STORAGE_LIMIT_MB` sets it from the environment). In wave 6 the limit was only shown; since 06/11/2026
  it is enforced — see [[decisions/storage-limit-enforced]]. The list gained a manual *Refresh* (backups made from the
  console) and a *Restore* per row (see [[decisions/restore-waits-and-restores-from-kept-backup]]).

## What 1.5 changed

- **Not every finished backup is kept.** One made for a hosting panel is temporary: it can be fetched for an hour, then it goes
  ([[entities/hosting-panel-routes]]).
- **A damaged database.** SQLite's integrity check runs on the copy. When it fails, the copy is made again, three times in all:
  a copy can be spoiled while the database is sound. If it still fails, the backup carries the warning
  `database_integrity` and is **not kept**, only downloadable for an hour. Kept, it would have become «the latest», and the
  clean-up would have removed the good ones. A restore's safety backup is the exception: it is kept, being the only way back.
- **The clean-up never removes** the latest backup, the latest sound one, nor the safety backup of a restore not settled.
- **Room for a new backup.** When a finished archive does not fit on the disk, the backups the rules would remove anyway go first,
  and only if that is enough. Without rules nothing is removed. Both rules are off on a self-hosted instance; the managed profile
  starts with 250 MB and 30 days.
- **The date of the last sound backup outlives the backup** (`backups/last-backup.json`), and the administrator is reminded after
  30 days without one: [[decisions/admin-notices-one-dot-per-occurrence]].
- **Not done, on purpose**: LibreFolio never repairs a damaged database, since a repair drops what it cannot read and the
  accounts would be wrong without a word. Nor does it make a backup by itself before a migration.

## Lessons
- **`core.ignorecase` hid a test file.** The repository had `core.ignorecase=true` (the value Git sets when a repository is created on a case-insensitive filesystem).
  A test file `backupList.test.ts` and a different file `BackupList.test.ts` were confused by Git, and `git status`
  did not show the difference: the file was registered in the runner but never committed, and one frontend category
  went red only in the consolidated run. See [[problems/core-ignorecase-hides-a-test-file]].

## Source files
| Role | Path |
|------|------|
| Backup API | `backend/app/api/v1/backup/` |
| Backup command line | `scripts/backup_cli.py` |
| Clean-up and room for a new backup | `backend/app/services/platform/instance_backup/retention.py` |
| Copy and integrity check | `backend/app/services/platform/instance_backup/archive.py` |
| Last sound backup | `backend/app/services/platform/instance_backup/last_backup.py` |
| Tests | `backend/test_scripts/test_services/test_backup_retention.py`, `backend/test_scripts/test_services/test_backup_jobs.py` |
| Admin guide | `mkdocs_src/docs/admin/backup_restore/kept.en.md`, `mkdocs_src/docs/admin/backup_restore/damaged_database.en.md` |
| Space limit | `backend/app/services/platform/storage_limit.py` |
| Backups table (Refresh, Restore per row) | `frontend/src/lib/features/backup/BackupList.svelte` |
