---
title: "Release 1.5 — space of an instance, restore in place, attempt limits, notices, hosting panel (themes 30 and 14)"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/30_spazioIstanze/
tags: [backup, restore, storage, security, hosting-panel, notices, release-1.5]
related:
  - decisions/restore-in-place-with-safety-backup
  - decisions/work-folder-outside-the-data-directory
  - decisions/data-changed-mark-in-a-file
  - decisions/attempt-limits-by-the-date-in-one-file
  - decisions/admin-notices-one-dot-per-occurrence
  - entities/hosting-panel-routes
  - entities/instance-key
  - concepts/instance-states-that-refuse-requests
  - features/F-073
---

# Source: the space of an instance, its backups and its limits in 1.5

## Summary

Two themes of release 1.5 (in preparation), on the code of 24/12/2026. The first started from a small disk that a backup or a
restore could fill, and went on to everything that keeps the data safe: where temporary work goes, how a restore replaces the
data, which backups are kept, what an administrator is told. The second gave a hosting panel what it needs to back an instance
up without asking anything of its users. Of the hosting panel this wiki files only what LibreFolio's own code does.

## Key Takeaways

- **The disk has a reserve** of 64 MiB, with a limit or without one — [[decisions/storage-limit-enforced]].
- **Temporary work left the data directory** — [[decisions/work-folder-outside-the-data-directory]],
  [[problems/sqlite-tmpdir-read-at-import]].
- **A restore replaces the data in place behind a safety backup**, and a confirmation lasts 24 hours —
  [[decisions/restore-in-place-with-safety-backup]], [[problems/uvicorn-supervisor-drops-sigusr1]].
- **The latest sound backup is never cleaned up, and a damaged one is not kept** —
  [[decisions/backups-kept-in-backups-folder]].
- **The instance says when its data last changed** — [[decisions/data-changed-mark-in-a-file]],
  [[entities/hosting-panel-routes]].
- **Attempt limits are real time and shared by every process** — [[decisions/attempt-limits-by-the-date-in-one-file]].
- **Clocks stop while a machine sleeps** — [[problems/ttl-stopped-while-the-machine-slept]].
- **An option that never worked, and the reason its log hid** —
  [[problems/permission-denied-hidden-behind-connection-error]].
- **Notices that go off once seen**, and a reminder after a month without a backup —
  [[decisions/admin-notices-one-dot-per-occurrence]].
- **Uploads are copied in blocks** instead of read whole in memory — [[features/F-011]].

## The plan against the code

| In the papers | In the code |
|---|---|
| Disk reserve of 256 MB or 5 % of the disk | a fixed 64 MiB: the first refuses well below the limit on a small volume, the second far too early on a large one |
| The clean-up makes room for every kind of backup | not for a restore's safety backup: the restore waits |
| After a restore, when the email fails, the owner's link is in the log | never in the log; `./dev.py user owner-link` sends a new one |
| Attempts sent together: left for later | fixed (`191d02552`) |

Decided, not built yet: a restore confirmed on the command line restarts the server at once; old backups are removed to make
room for a restore.

## Wiki pages updated

[[decisions/storage-limit-enforced]], [[decisions/restore-waits-and-restores-from-kept-backup]],
[[decisions/backups-kept-in-backups-folder]], [[entities/backup-router]], [[entities/api-router]], [[features/F-073]],
[[features/F-011]], [[features/F-061]], [[features/F-062]], [[domains/email]], [[domains/auth]], [[domains/infrastructure]]

## Source files

| Role | Path |
|------|------|
| Backup and restore | `backend/app/services/platform/instance_backup/` |
| Space limit and reserve | `backend/app/services/platform/storage_limit.py` |
| Hosting panel | `backend/app/services/platform/hosting_panel/` |
| Admin guide | `mkdocs_src/docs/admin/backup_restore/index.en.md` |
