"""Run ``dev.py`` as the owner of the data directory when it is started as root inside the container.

In the Docker image the app runs as an unprivileged user: ``entrypoint.sh`` chowns the data directory and execs the
server through ``gosu``. A command typed by hand in the container or on a Fly machine (``docker exec``,
``fly ssh console``, e.g. ``python dev.py user reset …``) starts as root and skips the entrypoint, so the files it
creates in the data directory (the SQLite database and its ``-wal``/``-shm`` files, backups, uploads) would end up
owned by root, and the app could no longer write them.

``drop_privileges_if_root()`` is dev.py's first statement, before any import that may open those files. It reads the
data directory from ``LIBREFOLIO_DATA_DIR`` (argparse has not run yet; in the image that variable always names the
production data directory) and, when the process is root, the directory is owned by a non-root uid and ``gosu`` is on
``PATH``, re-execs the same command through ``gosu <uid>:<gid>`` with the directory owner's ids, keeping the
environment. ``LIBREFOLIO_ALLOW_ROOT=1`` keeps root on purpose. ``dev.py backup`` is left alone: ``backup_cli`` reads
the secrets only root may read (``--password-file``, ``--instance-key-file``) first, then switches to the data
directory's owner by itself. In every other case (outside Docker, not root, a
root-owned or missing directory, no ``gosu``) it changes nothing and raises nothing.

Standard library only: it runs before dev.py puts the project on ``sys.path``.
"""

from __future__ import annotations

import os
import shutil
import stat
import sys

DATA_DIR_ENV = "LIBREFOLIO_DATA_DIR"
ALLOW_ROOT_ENV = "LIBREFOLIO_ALLOW_ROOT"
#: Set before the exec: the process gosu starts sees it and never tries again.
DROPPED_ENV = "LIBREFOLIO_PRIVILEGES_DROPPED"

_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})


def data_dir_owner(path: str) -> tuple[int, int] | None:
    """The ``(uid, gid)`` owning the directory at ``path``; ``None`` when it is missing, unreadable or not a directory."""
    try:
        info = os.stat(path)
    except OSError:
        return None
    if not stat.S_ISDIR(info.st_mode):
        return None
    return info.st_uid, info.st_gid


def drop_privileges_if_root() -> None:
    """Re-exec the current command through ``gosu`` as the data directory's owner when it runs as root.

    Returns only when nothing is to be done or the exec failed; on success the process is replaced.
    """
    if os.environ.get(DROPPED_ENV):
        return
    if sys.argv[1:2] == ["backup"]:
        return  # backup_cli reads root-only secrets first, then drops to the data dir owner itself
    if os.environ.get(ALLOW_ROOT_ENV, "").strip().lower() in _TRUE_VALUES:
        return
    geteuid = getattr(os, "geteuid", None)  # POSIX only
    if geteuid is None or geteuid() != 0:
        return
    data_dir = os.environ.get(DATA_DIR_ENV, "").strip()
    if not data_dir:
        return
    owner = data_dir_owner(data_dir)
    if owner is None or owner[0] == 0:
        return
    if shutil.which("gosu") is None:
        print(
            f"dev.py: running as root, files created in {data_dir} will be owned by root (gosu not found)",
            file=sys.stderr,
        )
        return
    uid, gid = owner
    os.environ[DROPPED_ENV] = "1"
    try:
        os.execvp("gosu", ["gosu", f"{uid}:{gid}", sys.executable, *sys.argv])
    except OSError as exc:
        # The exec never happened: go on as root rather than fail the command the user typed.
        os.environ.pop(DROPPED_ENV, None)
        print(f"dev.py: could not drop to {uid}:{gid} through gosu ({exc}), running as root", file=sys.stderr)
