---
title: "A restore replaces the data in place, with a safety backup as its way back"
category: decision
status: resolved
date: 2026-12-22
tags: [backup, restore, storage, startup, launcher, release-1.5]
related:
  - decisions/restore-waits-and-restores-from-kept-backup
  - decisions/work-folder-outside-the-data-directory
  - decisions/storage-limit-enforced
  - decisions/backups-kept-in-backups-folder
  - problems/uvicorn-supervisor-drops-sigusr1
  - concepts/instance-states-that-refuse-requests
  - features/F-073
---

# Decision: a restore replaces the data in place

## Context

Until 1.4 a restore renamed the live folders into `.restore/previous/`, renamed the restored ones into their place, and
kept `previous/` until the first start on the new data had completed. The way back was a rename, very fast, but the
disk of the data held the old data and the restored data at once. On a small volume a restore could need twice the
space of the data, exactly when space was missing.

## Options considered

- **Keep the swap by rename.** Fast, but its peak is the whole old data plus the whole new data.
- **Hard links to the files that did not change.** Rejected: to know that a file is the same it must be read whole, and the
  database is never the same.
- **Space reserved on the volume for a restore.** Rejected: no operation should need it.
- **Replace behind a safety backup (chosen).** The way back is an ordinary compressed backup of the data of now. The
  peak is that archive plus what grows, and the checked copy waits outside the data directory
  ([[decisions/work-folder-outside-the-data-directory]]).

## Decision

A confirmed restore is applied by the next start, before anything serves:

```mermaid
flowchart TD
    A[Restore confirmed] --> B{A start within 24 hours?}
    B -- no --> X[rolled_back, stage_expired: data untouched]
    B -- yes --> C[Safety backup of the data of now, read back entry by entry]
    C -- no room --> W[The restore waits: no_space]
    C --> D[Folder by folder: live one removed, checked copy put in its place]
    D --> E{First start completes?}
    E -- yes --> F[Committed: safety backup deleted]
    E -- no, or interrupted --> G[Next start puts the data back from the safety backup]
    G --> H[rolled_back: safety backup deleted once the data is back]
```

- **The safety backup is an ordinary kept backup**, origin `pre-restore`, without a password: the disk holds the same
  data in clear already. Nothing is removed until every entry of it has been compared with its manifest. A file that a
  backup would not carry (a link, a stray file in `sqlite/`) stops the restore, because it could not be put back.
- **It is skipped only when there is nothing to protect**: no database, or an instance waiting for its first restore
  with no account yet.
- **One journal** (`.restore/restore.json`, `mode: "replace"`) is written before the first folder goes. A run that died
  half way is never continued: the next start begins again from the safety backup.
- **A folder is renamed when the checked copy is on the same file system**, otherwise copied into `.restore/incoming/`,
  synced and then renamed. Two bind mounts of one disk count as two file systems (`EXDEV`), so the copy path is not rare.
- **A confirmation is good for 24 hours** (`CONFIRMATION_LIFETIME`). Applied later, a restore would replace what was
  written since, on a decision nobody remembers: a container recreated days after, an instance unblocked weeks after.
- **A restore that cannot run waits, and says why**: `backup_running`, `other_data_directory`, `server_running`,
  `instance_blocked`, `no_space`.
- **The server restarts itself in place.** The image and `dev.py server` run uvicorn through a launcher, which replaces
  its own process (`os.execv`) when a restore asks for it. The container is not restarted, so the work folder and the
  checked copy in it survive. With uvicorn workers the request takes another road:
  [[problems/uvicorn-supervisor-drops-sigusr1]].

### A restore left half way by 1.3 or 1.4

This version does not know how to undo the old renames, and a start on such a directory would migrate a database that is
not whole. The launcher finds it before anything is touched, says to start once the version used before, and exits with
**78** (`EX_CONFIG`), a status used for nothing else. The developer chose to stop rather than to carry the old way back
forward. A stop that outlasts its budget exits with **75** (it was 1), so a supervisor can tell «start me again» from
«do not».

## Consequences

- The disk is judged at the restore's peak, not on what it leaves: [[decisions/storage-limit-enforced]].
- The former data is no longer kept after a successful restore. Whoever wants it makes a backup before confirming.
- Recreating the container between the confirmation and the start loses the checked copy (`stage_missing`): the data
  stays as it is, and the archive is checked again.
- `backup restore` on the command line only confirms: the administrator restarts the server.
- Measured on 850 MB of synthetic random data: the run in which the disk holds neither set whole lasts about 0.05 s when
  the copy is renamed, about 0.94 s when it is copied from another file system.

Decided, not built yet: the command line restarts the server at once after a confirmation.
Decided, not built yet: old backups are removed to make room for the safety backup (today the restore waits, `no_space`).

## Links

- Source: [[sources/instance-space-backup-and-panel-1-5]]
- Commits: `c87ef09aa`, `ee00e8b84`, `46fb40588`, `210432cf2`, `e84eeb07b`, `4242f4a65`, `95b44f753`

## Source files

| Role | Path |
|------|------|
| Safety backup, critical run, way back | `backend/app/services/platform/instance_backup/replace.py` |
| State machine of the restore, wait and rollback reasons | `backend/app/services/platform/instance_backup/apply.py` |
| A restore of 1.3 or 1.4 left half way | `backend/app/services/platform/instance_backup/earlier_restore.py` |
| Restart in place | `backend/app/launcher.py`, `backend/app/services/platform/instance_backup/restart.py` |
| Exit status of a slow stop | `backend/app/services/platform/shutdown_budget.py` |
| Command line | `scripts/backup_cli.py` |
| Tests | `backend/test_scripts/test_services/test_backup_replace.py`, `backend/test_scripts/test_services/test_backup_apply.py`, `backend/test_scripts/test_services/test_backup_earlier_restore.py`, `backend/test_scripts/test_services/test_backup_confirmation_expiry.py`, `backend/test_scripts/test_services/test_launcher.py` |
| Admin guide | `mkdocs_src/docs/admin/backup_restore/next_start.en.md` |
| Developer guide | `mkdocs_src/docs/developer/architecture/security/backup-restore-apply.md` |
