"""How an uploaded file reaches the disk (UP-1, release 1.5): in blocks, under a provisional name, renamed once whole.

The web server has already put a received file aside, on disk when it is larger than 1 MB; ``store_stream`` copies it into
its folder without ever holding it whole in memory. A reader finds the whole file or none; an error leaves nothing.

A provisional file is ``.<name of the file>.part``: an uploaded file is stored as ``<uuid><suffix>`` (``upload_names.py``),
so its name never starts with a dot, whatever suffix the client chose. Its writer holds an advisory lock on it, so the
clean-up of a start (``remove_abandoned_uploads``) tells a file another worker is receiving from one a killed run left.

A leaf module: it imports nothing of the app but the other file helpers.
"""

from __future__ import annotations

import contextlib
import os
import shutil
from pathlib import Path
from typing import BinaryIO

try:
    import fcntl
except ImportError:  # pragma: no cover - not POSIX
    fcntl = None  # type: ignore[assignment]

from backend.app.utils.runtime.durable_files import PART_SUFFIX, fsync_dir

#: The size of each read and write of the copy.
COPY_BLOCK_BYTES = 1024 * 1024

_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


def stream_size(source: BinaryIO) -> int:
    """The size of the open file ``source``, measured on the file itself, never the one the client declares; ``source`` is
    left at its beginning."""
    size = source.seek(0, os.SEEK_END)
    source.seek(0)
    return size


def is_provisional_upload(name: str) -> bool:
    """Whether ``name`` is the name of an upload being written (or left half written), which no uploaded file can have."""
    return name.startswith(".") and name.endswith(PART_SUFFIX)


def _lock(descriptor: int) -> None:
    """Hold the provisional file open as ``descriptor`` until it is closed. Nothing without ``fcntl``."""
    if fcntl is not None:
        fcntl.flock(descriptor, fcntl.LOCK_EX)


def _create_locked(partial: Path) -> int:
    """Create ``partial``, with the permissions of any written file, and lock it: its descriptor. A clean-up that took the
    file before the lock was there is seen (no name leads to it any more), and the file is made again."""
    while True:
        descriptor = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW, 0o666)
        try:
            _lock(descriptor)
            if os.fstat(descriptor).st_nlink > 0:
                return descriptor
        except BaseException:
            os.close(descriptor)
            partial.unlink(missing_ok=True)
            raise
        os.close(descriptor)


def store_stream(source: BinaryIO, target: Path) -> int:
    """Copy the open file ``source``, from its beginning, to the new file ``target``: the bytes written.

    In blocks of ``COPY_BLOCK_BYTES``, to a provisional file beside ``target`` (the rename needs the same disk), synced,
    renamed, its folder synced. Any error leaves neither ``target`` nor the provisional file, and reaches the caller.
    Blocking file I/O: an async caller runs it in a thread.
    """
    partial = target.with_name(f".{target.name}{PART_SUFFIX}")
    source.seek(0)
    descriptor = _create_locked(partial)
    # The lock belongs to the open file, not to one descriptor: this one keeps it until the file has its own name.
    held = os.dup(descriptor)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            shutil.copyfileobj(source, handle, COPY_BLOCK_BYTES)
            size = handle.tell()
            handle.flush()
            os.fsync(handle.fileno())
        if fcntl is None:  # pragma: no cover - Windows renames no open file
            os.close(held)
            held = -1
        os.replace(partial, target)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise
    finally:
        if held >= 0:
            os.close(held)
    fsync_dir(target.parent)
    return size


def remove_abandoned_uploads(root: Path) -> int:
    """Remove the provisional files below ``root`` that nobody is writing, left by a run killed outright: how many. One
    another worker is writing is locked and stays; a link is never followed nor removed. Without ``fcntl`` nobody can tell
    the two apart, and nothing is removed."""
    if fcntl is None:  # pragma: no cover - not POSIX
        return 0
    removed = 0
    for folder, _folders, names in os.walk(root, followlinks=False):
        for name in filter(is_provisional_upload, names):
            path = Path(folder) / name
            with contextlib.suppress(OSError):  # a link, a file being written, one that went meanwhile
                descriptor = os.open(path, os.O_RDONLY | _NOFOLLOW)
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    path.unlink()
                    removed += 1
                finally:
                    os.close(descriptor)
    return removed
