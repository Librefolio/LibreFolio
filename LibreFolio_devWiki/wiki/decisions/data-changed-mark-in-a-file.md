---
title: "When the data last changed is one instant in a file, moved after the commit"
category: decision
status: resolved
date: 2026-12-14
tags: [backup, hosting-panel, sqlalchemy, sqlite, release-1.5]
related:
  - entities/hosting-panel-routes
  - decisions/backups-kept-in-backups-folder
  - features/F-073
---

# Decision: the «data changed» mark

## Context

Whoever backs an instance up from outside wants to skip the copy when nothing changed since the last one. The instance has
to say when something **a backup would lose** last changed. The two mistakes do not weigh the same: a move too many costs
one backup, a missed move loses data.

## Decision

`data_changed.json`, in the data directory, holds one UTC instant. A copy is fresh when this instant is not later than the
`created_at` of its backup job. The hosting panel's status gives it as `data_changed_at` ([[entities/hosting-panel-routes]]).

- **Listeners on SQLAlchemy's `Session`** see the flushes and the insert, update and delete statements. The mark moves after
  the outermost commit: what a rolled-back transaction wrote never happened.
- **Every process that opens the database moves it at its start**, whatever it then does: a migration or a script may write
  without a session.
- **What the listeners cannot see is said by hand**: `note_change` for a statement, `mark_changed` for a file.
- **Tables and columns are classified by name**: prices and rates that a source gives again do not count, nor do sign-ins and
  sessions; a price typed by hand does. A test fails until a new table or column is classified.
- **A doubt always answers «changed».** If the file cannot be written it is removed, and no mark means «make a new copy».

## Options rejected

- **SQLite triggers**: they see everything, but the restore refuses a database that contains triggers.
- **The modification time of the database file**: excluded from the start; a file's date does not tell what was written.
- **`MAX(updated_at)` over the tables**: a deletion leaves no trace.

## Consequences

- The mark has a lock file of its own. The data directory itself already carries the serving lock, shared and for the life
  of the process: an exclusive lock on it would have blocked every write.
- Not seen: edits made by hand in the database, raw `sqlite3` writes while the server runs, and the files of the risk
  scenario catalogue.
- The file is no part of a backup and a restore does not replace it.

## Links

- Source: [[sources/instance-space-backup-and-panel-1-5]]
- Commits: `d2ef0974f`, `2269c95b4`, `f5397da90`, `05f2c4069`

## Source files

| Role | Path |
|------|------|
| The mark, its listeners and the classified tables | `backend/app/services/platform/data_mark.py` |
| Registered with the database session | `backend/app/db/session.py` |
| Given to the hosting panel | `backend/app/api/v1/panel.py` |
| Tests | `backend/test_scripts/test_services/test_data_mark.py`, `backend/test_scripts/test_services/test_data_mark_outside.py` |
