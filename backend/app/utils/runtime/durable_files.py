"""Files that survive a power cut: a folder's entries synced, a small file replaced atomically.

The one implementation of each (D0-bis H2-1): the instance backup's state files and outcome ticket, its archives and
envelopes, and the instance key all call these. A leaf module: it imports nothing of the app.
"""

from __future__ import annotations

import contextlib
import os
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
