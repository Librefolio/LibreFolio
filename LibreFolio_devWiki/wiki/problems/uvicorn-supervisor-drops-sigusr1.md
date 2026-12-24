---
title: "With uvicorn workers a restart request was dropped"
category: problem
status: resolved
date: 2026-12-22
tags: [uvicorn, signals, launcher, restore, docker, release-1.5]
related:
  - decisions/restore-in-place-with-safety-backup
  - features/F-073
---

# Problem: with uvicorn workers a restart request was dropped

## Symptom

A restore restarts the server in place: the application sends SIGUSR1 to the launcher, which stops uvicorn and replaces its
own process. With one process it worked. With `--workers` or `--reload` nothing happened: the server went on, and the
restore went on waiting. Once the signal was replaced, the second start failed because the port was taken.

## Root Cause

Two separate facts:

1. With `--workers` and `--reload` uvicorn runs its supervisor in the launcher's process, and the supervisor installs its
   own signal handlers, SIGUSR1 included. The signal arrives and is dropped.
2. The supervisor opens the listening socket itself and makes it inheritable, to pass it to its workers. `os.execv` keeps
   inheritable descriptors open, so the new process image still held the old socket on the port.

## Solution

- A worker does not signal: it creates a request file whose name the launcher gave it (`LIBREFOLIO_RESTART_REQUEST`) and
  stops the supervisor with SIGTERM. When uvicorn returns, the launcher finds the file, removes it and starts again.
- Before `execv` the launcher closes the inheritable sockets opened since it started. A descriptor it was started with
  (`--fd`) stays.

## Prevention

A launcher that shares its process with another program owns no signal while that program runs. Test every way of running
the server, not only the image's one.

## Impact

Found before the release. One limit remains, accepted: with workers, a stop that arrives during a restart's shutdown
starts the server again, and the container's supervisor has to stop it once more.

## Source files

| Role | Path |
|------|------|
| Launcher | `backend/app/launcher.py` |
| How a restart is asked | `backend/app/services/platform/instance_backup/restart.py` |
| The variables | `backend/app/config/platform.py` |
| Tests | `backend/test_scripts/test_services/test_launcher.py` |
| Developer guide | `mkdocs_src/docs/developer/architecture/overview/startup.md` |
