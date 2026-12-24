---
title: "Idle suspension failed with «connection»: a permission error hidden by the HTTP library"
category: problem
status: resolved
date: 2026-12-22
tags: [docker, entrypoint, unix-socket, httpx, exceptions, release-1.5]
related:
  - features/F-062
---

# Problem: a permission error hidden behind a connection error

## Symptom

With `LIBREFOLIO_IDLE_SUSPEND_MODE=fly` the server never suspended the machine it ran on. The log gave the reason
`connection`, as if the API did not answer.

## Root Cause

1. The Machines API of Fly.io is reached through the Unix socket `/.fly/api`, created `root:root 0755` at every boot.
   Connecting to a Unix socket takes **write** permission on it, and the image runs the server as an ordinary user.
2. The reason was lost on the way. `httpcore` raises its own error `from None`: the `PermissionError` stays in `__context__`
   but `__cause__` is empty and the traceback hides it, so a helper that follows only the visible causes does not find it.

## Solution

- `entrypoint.sh`, still root, gives the socket to the server's user before it drops its privileges, only with that mode on. It
  waits a few seconds for the socket, refuses a link or anything that is not a socket, and goes on if it fails.
- The suspender walks the whole chain (`__cause__`, then `__context__`) and answers `permission_denied`.

A container started as an ordinary user, or a server started without the entrypoint, still cannot do it: the log now says why.

## Prevention

When an outside library wraps an operating-system error, look for it in `__context__` too before naming a reason. A generic
reason in a log costs more than none: it sends the reader to the network.

## Impact

The option did nothing in the image. Commit `db6d36335`.

## Source files

| Role | Path |
|------|------|
| Gives the socket to the server's user | `entrypoint.sh` |
| Suspension and its reasons | `backend/app/services/platform/sleep_wake/suspend.py` |
| Who asks for it | `backend/app/services/platform/sleep_wake/idle_monitor.py` |
| Tests | `backend/test_scripts/test_services/test_sleep_wake_suspend.py`, `backend/test_scripts/test_utilities/test_entrypoint_fly_socket.py` |
| Developer guide | `mkdocs_src/docs/developer/architecture/overview/docker.md` |
