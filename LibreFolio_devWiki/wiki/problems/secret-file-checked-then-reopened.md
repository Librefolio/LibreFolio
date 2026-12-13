---
title: "Backup CLI secret files: checked by path, then opened again — a swap between the two could feed another file (H-47, TOCTOU)"
category: problem
status: resolved
date: 2026-11-10
tags: [backend, security, backup, cli, secrets, toctou, symlink, release-1.4, lane-58]
related:
  - features/F-073
  - entities/backup-router
  - decisions/restore-waits-and-restores-from-kept-backup
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Problem: a secret file checked on its path and read through a second open

## Symptom

`./dev.py backup` accepts `--password-file` and `--instance-key-file`. Since B-38 (1.3) the CLI refused a file that is
not a regular one (a FIFO would hang the command; a folder or a device is not a secret) and, when started as root, a
path that reaches the file through a link inside the data directory — that directory is owned by LibreFolio's user, who
could point a link at a file only root may read. The checks were made on the **path** (`_secret_path()`,
`_link_inside()`), and the file was then **opened again** to read it.

Nothing was reported in the field; the residual was recorded in the security page as a known gap and in the backlog
as H-47 (design of 17/10/2026).

## Root Cause

A time-of-check / time-of-use gap: between the `stat`/`islink` checks and the `open`, a writer of the data directory
could swap the checked file or a component of its path for a link. The second open follows whatever is there at that
moment.

## Solution

`read_secret_file(path, label, *, regular_only=False, no_links_under=None)` in `backend/app/config/__init__.py`
(`114deb4a8`); the backup CLI reads through it (`_read_secret`, `cc44a8221`):

- With either option, **one open** (`O_RDONLY | O_NONBLOCK`, so a FIFO never waits for a writer), and every check made on
  that descriptor (`fstat` for `regular_only`), then the read from the same descriptor.
- `no_links_under=<data dir>`: the path below that root is walked one component at a time, each opened with
  `O_NOFOLLOW` relative to the descriptor of the one before (`dir_fd`, `_descend_without_links`). A link anywhere below
  the root, even a dangling one, is refused before its target is opened. The root itself, and paths outside it, are
  opened as they are, links followed: a Kubernetes secret volume is made of links.
- Without `dir_fd` support (Windows) the fallback is an `islink` walk plus one open.
- Both options are off by default, as the startup readers and the Docker secrets need; messages are unchanged.

## Prevention

- Check what you read **through the descriptor you read from**: `open` once, `fstat` the descriptor, read it. A check on
  a path, followed by another `open`, is a race whenever someone else can write the directory.
- To refuse links under a directory, walk it with `O_NOFOLLOW` and `dir_fd`; `os.path.islink` on each component is only
  a fallback.

## Impact

Hardening; user-visible as one CHANGELOG line (1.4, «Docker, backups and documentation», Fixed). Tests: eleven new cases
in the configuration secrets tests, red before; the backup CLI, instance key and secure backup suites passed unchanged.

## Source files

| Role | Path |
|------|------|
| `read_secret_file`, `_open_secret`, `_descend_without_links` | `backend/app/config/__init__.py` |
| The backup CLI's `_read_secret` | `scripts/backup_cli.py` |
| Secret file tests | `backend/test_scripts/test_services/test_config_secrets.py` |
| Developer security pages | `mkdocs_src/docs/developer/architecture/security/secrets.md`, `mkdocs_src/docs/developer/architecture/security/secure-backups.md` |
