---
title: "Administrator notices are dots that go off once seen, one occurrence at a time"
category: decision
status: resolved
date: 2026-12-23
tags: [settings, notices, backup, scheduler, storage, migrations, release-1.5]
related:
  - decisions/backups-kept-in-backups-folder
  - decisions/storage-limit-enforced
  - decisions/restore-in-place-with-safety-backup
  - features/F-073
---

# Decision: administrator notices

## Context

The Security tab already put a dot on Settings when a check wanted attention. Other things an administrator should know
(a scheduler job that keeps failing, a restore that was rolled back, a space limit almost reached, no backup for a month)
were visible only to whoever opened the right page. A dot that never goes off is soon ignored, and one that goes off for
good hides the next failure.

## Decision

`GET /security/checks` also carries `notices`. A notice has no text: which one it is, the tab, the section and the row it
belongs to, how serious it is, and its **event**, the name of this occurrence.

| Notice | On when | Its event |
|---|---|---|
| `scheduler.current_price`, `scheduler.history_sync`, `scheduler.profile_read` | the job raised 3 times in a row | the last run that ended well |
| `storage.near_limit` | the data takes more than 90 % of the limit | none: forgotten once back under, so the next time is on again |
| `backup.restore_rolled_back` | a restore was rolled back | that restore |
| `backup.stale` | more than 30 days since the last sound backup | the date it counts from and how many periods of 30 days went by |

- **Opening the place that shows it turns it off** (`POST /security/notices/seen`) for that administrator, on every device:
  the events an account saw are kept in `users.seen_admin_notices`. The next occurrence has another event, so it is on.
- **Each source is on its own**: one that cannot be read gives no notice, and the others stay.

### The backup reminder

It says once every 30 days that no sound backup was made. The date is in `backups/last-backup.json` and outlives the
archives: a backup downloaded and not kept, one of the command line and one of the hosting panel all count. A damaged one
and a restore's safety backup do not. On an instance without one, the count begins at the first start that looks. A date
that cannot be read is not «never backed up»: there is then no reminder.

## A trap met on the way

`users.seen_admin_notices` is a column of the table that the `User` model does **not** map. `./dev.py user set-email`, the
remedy the upgrade to 1.3 names when two accounts share an address, loads accounts through the model on a database that is
not migrated yet: a mapped column it does not have would break the way out of the failed upgrade. Any column added to `users`
after 1.3 stays out of the mapper the same way, and a test of migration 005 guards it (`dd96f2391`).

## Links

- Source: [[sources/instance-space-backup-and-panel-1-5]]
- Commits: `2d35ed2b3`, `6a84cb7d4`, `496cd105d`, `dd96f2391`, `74c28dfa4`, `c0a5bb4bf`

## Source files

| Role | Path |
|------|------|
| Notices and what an account saw | `backend/app/services/platform/admin_notices.py` |
| The 30-day reminder | `backend/app/services/platform/backup_reminder.py` |
| The date of the last sound backup | `backend/app/services/platform/instance_backup/last_backup.py` |
| Routes and schemas | `backend/app/api/v1/security.py`, `backend/app/schemas/security.py` |
| The column | `backend/alembic/versions/007_release_1_5_0_schema.py`, `backend/app/db/models/users.py` |
| Frontend | `frontend/src/lib/features/settings/security/securityChecks.svelte.ts`, `frontend/src/lib/features/backup/BackupReminderLine.svelte` |
| Tests | `backend/test_scripts/test_services/test_admin_notices.py`, `backend/test_scripts/test_api/test_security_checks_api.py`, `backend/test_scripts/test_services/test_backup_last_backup.py`, `backend/test_scripts/test_db/test_migration_007_seen_admin_notices.py` |
| Admin guide | `mkdocs_src/docs/admin/settings/security_tab.en.md` |
