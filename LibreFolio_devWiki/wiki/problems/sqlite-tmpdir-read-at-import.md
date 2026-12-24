---
title: "SQLITE_TMPDIR set at startup is too late: SQLite reads it at import"
category: problem
status: resolved
date: 2026-12-22
tags: [sqlite, startup, configuration, storage, release-1.5]
related:
  - decisions/work-folder-outside-the-data-directory
  - features/F-073
---

# Problem: `SQLITE_TMPDIR` set at startup is too late

## Symptom

SQLite's temporary files had to go in `.sqlite-tmp/` of the data directory. The plan was a startup step that set
`SQLITE_TMPDIR` before the first database was opened. Measured on a real process, the variable was right and the files
still went to the system's temporary folder.

## Root Cause

SQLite reads `SQLITE_TMPDIR` once, when the library is initialised, and in Python that happens at `import sqlite3`, not at
the first connection. When the startup steps run, the application's imports have loaded `sqlite3` long before.

## Solution

`backend/app/main.py` sets the variable in its first lines, before any import that reaches `sqlite3`. That call writes
nothing: the folder is created and emptied later, by the startup step `sqlite-tmp`. A value set by the operator is kept.

## Prevention

- The test checks the behaviour, not the variable: a child process imports the app as uvicorn does, forces a temporary
  file and reads its folder from `/proc/self/fd`. A test on `os.environ` would have been green with the defect.
- A setting a C library reads at initialisation must be set before the import, whatever the startup steps say.

## Impact

Found while the work folder was being built, before any release. The docstring of `work_dir.py` still says «when it opens
its first database»: the one of `main.py` is the right one.

## Source files

| Role | Path |
|------|------|
| The variable set before the imports | `backend/app/main.py` |
| The folder and its rules | `backend/app/config/work_dir.py` |
| The startup step | `backend/app/services/platform/app_lifespan.py` |
| Test | `backend/test_scripts/test_services/test_work_dir.py` |
