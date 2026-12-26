"""One process at a time creates, migrates or deletes a database: the lock beside it.

The server's start (``services/platform/database_bootstrap.py``), the ``dev.py db`` commands that change the schema and
the test runner take it. Standard library only, so that ``dev.py`` can import it without the app.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Callable, Iterator
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - not POSIX
    fcntl = None  # type: ignore[assignment]


class MigrationLockBusy(Exception):
    """Another process creates or migrates the database, and the caller asked not to wait."""


@contextlib.contextmanager
def migration_lock(db_path: Path, *, wait: bool = True, on_wait: Callable[[Path], None] | None = None) -> Iterator[int | None]:
    """Hold an exclusive lock on ``<db file name>.migrate.lock``, beside the database, until the block ends.

    Take it before reading the database: who waited then reads what the other left. With ``wait`` false a taken lock raises
    ``MigrationLockBusy``; otherwise ``on_wait`` hears of the wait, once, with the lock's path. The database's folder must
    exist. The file stays on disk: deleting it while another process waits on it would let a third lock a new file at
    once. Opened with ``O_NOFOLLOW`` and created ``0o600``, as the post-migration lock (Z-28): a symbolic link in its place
    raises ``OSError`` before anything runs. Without ``fcntl`` (not POSIX) nobody is serialised.

    Yields the descriptor, for the Alembic process to inherit (``pass_fds``): a caller killed outright leaves that process
    migrating, and the next one must wait for it, not work on the database under it. No other child gets it (Python opens
    descriptors close-on-exec). ``None`` without ``fcntl``. Never start under the lock a process that takes it itself.
    """
    if fcntl is None:  # pragma: no cover - not POSIX
        yield None
        return
    lock_path = db_path.with_name(f"{db_path.name}.migrate.lock")
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if not wait:
                raise MigrationLockBusy(str(lock_path)) from None
            if on_wait is not None:
                on_wait(lock_path)
            fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            yield fd
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)
