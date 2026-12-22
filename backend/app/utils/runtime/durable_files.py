"""Files that survive a power cut: a folder's entries synced, a small file replaced atomically.

The one implementation of each (D0-bis H2-1): the instance backup's state files and outcome ticket, its archives and
envelopes, and the instance key all call these; a finished archive moves from the work folder to the data directory with
``move_durably`` (CLD-3b), which copies when the two are on different disks. A leaf module: it imports nothing of the app.
"""

from __future__ import annotations

import contextlib
import errno
import os
import shutil
from pathlib import Path

#: The suffix of a file being written, renamed over its target once whole.
PART_SUFFIX = ".part"


def fsync_dir(folder: Path) -> None:
    """Make the renames inside ``folder`` durable: after a power cut a renamed file is found under its new name, not lost
    with the folder's entry. Nothing where the file system cannot sync a folder (Windows), nor for a folder that is not
    there."""
    with contextlib.suppress(OSError):
        fd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def write_private_atomic(target: Path, text: str) -> None:
    """Write ``text`` at ``target`` atomically and durably, readable by its owner only.

    Written as ``<target>.part`` (never through a link), set to ``0600`` even when a ``.part`` was left with other
    permissions, synced, renamed over ``target``, then its folder synced: a reader, or the next start after a power cut,
    finds the old file or the new one, never half of one. An ``OSError`` when it cannot be written.
    """
    partial = target.with_name(target.name + PART_SUFFIX)
    fd = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        os.fchmod(handle.fileno(), 0o600)
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(partial, target)
    fsync_dir(target.parent)


#: The size of each read and write of a copy between two disks.
_COPY_CHUNK = 1024 * 1024


def move_durably(source: Path, target: Path) -> None:
    """Move the file ``source`` to ``target`` so that, after a power cut, it is whole at ``target`` or still at ``source``.

    On one file system, a ``rename``. Across two (``EXDEV``: the work folder on the machine's disk, the data directory on
    a volume), a copy to ``<target>.part`` created readable by its owner only (never through a link, never over a file
    there), synced, renamed over ``target``, its folder synced, then ``source`` removed. A copy that fails (a full disk
    included) leaves no ``.part`` and ``source`` where it was; the ``OSError`` reaches the caller.
    """
    try:
        os.rename(source, target)
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
    else:
        fsync_dir(target.parent)
        return
    partial = target.with_name(target.name + PART_SUFFIX)
    fd = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "wb") as handle, source.open("rb") as origin:
            shutil.copyfileobj(origin, handle, _COPY_CHUNK)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(partial, target)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise
    fsync_dir(target.parent)
    source.unlink(missing_ok=True)
