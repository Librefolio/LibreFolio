"""A ZIP written while it is sent: the bytes leave as they are made, and nothing goes to the disk.

``zipfile`` writes on an output it cannot rewind (each entry's size follows its data), and ``take`` hands over what it
has written since the last call. Every entry of unknown size is opened with ``force_zip64``: without it, one over 2 GiB
would fail after gigabytes already sent.

The list of the entries (the central directory) is written last, by ``finish``. An archive left without it is no valid
ZIP: a download that broke never passes for a complete one.

Nothing here is asynchronous: compression and disk reads belong in a thread, which the caller chooses.
"""

from __future__ import annotations

import contextlib
import zipfile
import zlib
from datetime import datetime


class _Outbox:
    """The output ``zipfile`` writes on: no ``seek`` and no ``tell``, so it streams; ``take`` empties it."""

    def __init__(self) -> None:
        self._pieces: list[bytes] = []

    def write(self, data: bytes) -> int:
        self._pieces.append(bytes(data))
        return len(data)

    def flush(self) -> None:
        """``zipfile`` flushes its output; there is nothing to flush."""

    def take(self) -> bytes:
        data = b"".join(self._pieces)
        self._pieces.clear()
        return data


class ZipStream:
    """One ZIP being written, one entry at a time."""

    def __init__(self, stamp: datetime) -> None:
        self._outbox = _Outbox()
        self._archive = zipfile.ZipFile(self._outbox, mode="w", compression=zipfile.ZIP_DEFLATED, allowZip64=True)  # type: ignore[arg-type]
        self._date_time = stamp.timetuple()[:6]
        self._entry = None

    def open(self, path: str) -> None:
        """Start the entry ``path``; the previous one must be closed."""
        info = zipfile.ZipInfo(path, date_time=self._date_time)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        self._entry = self._archive.open(info, mode="w", force_zip64=True)

    def write(self, data: bytes) -> None:
        self._entry.write(data)

    def push(self) -> None:
        """Bring out what the compressor still holds, so that every byte written so far can be sent now.

        ``zipfile`` has no public way to do it; without it, a short text stays in the compressor until its entry is closed.
        """
        entry = self._entry
        data = entry._compressor.flush(zlib.Z_SYNC_FLUSH)  # noqa: SLF001 — see above
        entry._compress_size += len(data)  # noqa: SLF001 — the size written after the entry counts these bytes too
        entry._fileobj.write(data)  # noqa: SLF001 — as ``_ZipWriteFile.write`` does

    def close(self) -> None:
        """End the open entry."""
        self._entry.close()
        self._entry = None

    def take(self) -> bytes:
        """The bytes written since the last call."""
        return self._outbox.take()

    def finish(self) -> None:
        """Write the list of the entries: from here on it is a valid ZIP."""
        self._archive.close()

    def abandon(self) -> None:
        """Give the archive up without its list. ``ZipFile`` would write it by itself when it is collected."""
        if self._entry is not None:
            with contextlib.suppress(Exception):  # the archive is thrown away: nothing its last entry says matters
                self._entry.close()
            self._entry = None
        self._archive.fp = None
        self._outbox.take()
