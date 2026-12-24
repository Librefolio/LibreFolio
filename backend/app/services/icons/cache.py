"""The instance's copies of icons, on disk, and the fetches that failed (lot PV-I2).

One folder, ``icons`` in the cache folder (``config/work_dir.py``), outside the data directory and its backups. An icon
is two files named after the sha256 of its address, so no address is readable there: ``.img`` holds the bytes, ``.json``
the type, the bytes' sha256, what the site gives to ask whether they changed, and when to ask again. A failure is a
``.json`` alone, with its reason. Each file is written aside and renamed; a copy whose bytes are not those of its
``.json`` (a stop between the two) is no copy.

The folder holds at most ``MAX_CACHE_BYTES``, failures included: beyond it, the entries used least recently go. The last
use is the time of the ``.json``, written at most once an hour.

Nothing here raises because of the disk. A folder that cannot be used is logged once and left alone for
``PAUSE_SECONDS``: without a memory every visit would be a fetch, so meanwhile ``can_store()`` tells the caller not to
fetch. Every method blocks: call them in a worker thread.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from backend.app.config.work_dir import WorkDirError
from backend.app.logging_config import get_logger
from backend.app.services.icons.fetch import FetchedIcon, FetchFailed, IconFailure
from backend.app.services.icons.image_type import image_type

logger = get_logger(__name__)

#: How long a copy is served before the site is asked whether it changed.
ICON_FRESH_SECONDS = 7 * 24 * 3600
#: How long a failure is remembered, and a copy served after a renewal that failed.
FAILURE_SECONDS = 24 * 3600
#: The same when the site's name did not resolve: it says something of the network here, not of the site, and a few names
#: that hang can delay the others.
UNRESOLVED_SECONDS = 10 * 60
MAX_CACHE_BYTES = 20 * 1024 * 1024
#: How long a folder that cannot be used is left alone.
PAUSE_SECONDS = 10 * 60

_USE_NOTED_EVERY_SECONDS = 3600
_LEFTOVER_SECONDS = 3600
#: A file takes whole blocks on the disk: a failure is a hundred bytes, and there can be many.
_BLOCK_BYTES = 4096
_TEMPORARY_PREFIX = ".icon-"
_ENTRY_FILE = re.compile(r"([0-9a-f]{64})\.(?:img|json)")


def _is_due(refetch_at: float, now: float, longest: float) -> bool:
    """Whether ``refetch_at`` has come. One further away than it can be was written with the clock ahead: it has too."""
    return not 0 < refetch_at - now <= longest


@dataclass(frozen=True)
class StoredIcon:
    """An icon the instance can serve."""

    body: bytes
    media_type: str
    etag: str | None = None
    last_modified: str | None = None
    refetch_at: float = 0.0

    def is_due(self, now: float) -> bool:
        return _is_due(self.refetch_at, now, ICON_FRESH_SECONDS)


@dataclass(frozen=True)
class StoredFailure:
    """Why the instance has no icon."""

    reason: IconFailure
    status: int | None = None
    refetch_at: float = 0.0

    def is_due(self, now: float) -> bool:
        return _is_due(self.refetch_at, now, FAILURE_SECONDS)


def failure_seconds(failed: FetchFailed) -> int:
    """How long to wait before asking again after ``failed``."""
    return UNRESOLVED_SECONDS if failed.name_unresolved else FAILURE_SECONDS


class IconCache:
    """The copies in the folder ``folder()`` gives, checked and created at each use; ``clock`` is the wall clock."""

    def __init__(self, folder: Callable[[], Path], *, clock: Callable[[], float] = time.time) -> None:
        self._folder = folder
        self.clock = clock
        self._pause_lock = threading.Lock()
        self._paused_until = 0.0

    def can_store(self) -> bool:
        """False while the folder is left alone after it could not be used."""
        return _is_due(self._paused_until, self.clock(), PAUSE_SECONDS)

    def read(self, address: str) -> StoredIcon | StoredFailure | None:
        """What is known of ``address``, due or not; None when nothing is."""
        try:
            data_file, image_file = self._files(address)
            entry = _entry(_json(data_file.read_bytes()), image_file)
            if isinstance(entry, StoredIcon):
                self._note_use(data_file)
        except FileNotFoundError:
            return None
        except (OSError, WorkDirError) as exc:
            self._pause(exc)
            return None
        return entry

    def store_icon(self, address: str, fetched: FetchedIcon) -> StoredIcon:
        """Keep ``fetched``, the bytes before the data that vouch for them."""
        stored = StoredIcon(fetched.body, fetched.media_type, fetched.etag, fetched.last_modified, self.clock() + ICON_FRESH_SECONDS)
        self._write(address, _icon_data(stored), stored.body)
        return stored

    def keep_icon(self, address: str, stored: StoredIcon, *, refetch_in: float) -> StoredIcon:
        """The same copy, to ask the site about again in ``refetch_in`` seconds."""
        kept = replace(stored, refetch_at=self.clock() + refetch_in)
        self._write(address, _icon_data(kept))
        return kept

    def store_failure(self, address: str, failed: FetchFailed) -> StoredFailure:
        failure = StoredFailure(failed.reason, failed.status, self.clock() + failure_seconds(failed))
        self._write(address, {"failure": failure.reason.value, "status": failure.status, "refetch_at": failure.refetch_at})
        return failure

    def _files(self, address: str) -> tuple[Path, Path]:
        """The data's file and the bytes'."""
        folder = self._folder()
        name = hashlib.sha256(address.encode("utf-8", "surrogatepass")).hexdigest()
        return folder / f"{name}.json", folder / f"{name}.img"

    def _note_use(self, data_file: Path) -> None:
        now = self.clock()
        if abs(now - data_file.stat().st_mtime) >= _USE_NOTED_EVERY_SECONDS:
            os.utime(data_file, (now, now))

    def _write(self, address: str, data: dict[str, Any], body: bytes | None = None) -> None:
        try:
            data_file, image_file = self._files(address)
            if body is not None:
                _write_atomic(image_file, body)
            _write_atomic(data_file, json.dumps(data).encode("utf-8"))
            _make_room(data_file.parent, keep=data_file.stem, now=self.clock())
        except (OSError, WorkDirError) as exc:
            self._pause(exc)

    def _pause(self, exc: Exception) -> None:
        with self._pause_lock:
            if not self.can_store():
                return
            self._paused_until = self.clock() + PAUSE_SECONDS
        logger.warning("The icons' cache folder cannot be used: icons without a copy are not fetched for a while", pause_seconds=PAUSE_SECONDS, exc_info=exc)


def _icon_data(stored: StoredIcon) -> dict[str, Any]:
    return {
        "type": stored.media_type,
        "sha256": hashlib.sha256(stored.body).hexdigest(),
        "etag": stored.etag,
        "last_modified": stored.last_modified,
        "refetch_at": stored.refetch_at,
    }


def _json(raw: bytes) -> dict[str, Any]:
    """The object ``raw`` holds; empty when it holds anything else, which is an entry of nothing."""
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _entry(data: dict[str, Any], image_file: Path) -> StoredIcon | StoredFailure | None:
    """The entry ``data`` describes; None when it does not hold together."""
    try:
        refetch_at = float(data["refetch_at"])
        if "failure" in data:
            return StoredFailure(IconFailure(data["failure"]), _of_type(data["status"], int), refetch_at)
        etag, last_modified = _of_type(data["etag"], str), _of_type(data["last_modified"], str)
        body = image_file.read_bytes()
        if hashlib.sha256(body).hexdigest() != data["sha256"] or image_type(body) != data["type"]:
            return None
        return StoredIcon(body, data["type"], etag, last_modified, refetch_at)
    except (KeyError, TypeError, ValueError, OverflowError):
        return None


def _of_type[Value](value: Any, kind: type[Value]) -> Value | None:
    if value is None or isinstance(value, kind):
        return value
    raise TypeError(f"{kind.__name__} expected")


def _write_atomic(target: Path, content: bytes) -> None:
    descriptor, temporary = tempfile.mkstemp(prefix=_TEMPORARY_PREFIX, dir=target.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
        os.replace(temporary, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temporary)
        raise


def _make_room(folder: Path, *, keep: str, now: float) -> None:
    """Remove the entries used least recently until the folder is within ``MAX_CACHE_BYTES``, never the entry ``keep``.

    Another thread may be writing or removing meanwhile: a file that is gone is no error, and an entry left without its
    bytes is no copy.
    """
    sizes: dict[str, int] = {}
    used: dict[str, float] = {}
    with os.scandir(folder) as files:
        for file in files:
            entry = _ENTRY_FILE.fullmatch(file.name)
            if entry is None and not file.name.startswith(_TEMPORARY_PREFIX):
                continue
            try:
                info = file.stat(follow_symlinks=False)
            except FileNotFoundError:
                continue
            if entry is None:
                if now - info.st_mtime > _LEFTOVER_SECONDS:
                    Path(file.path).unlink(missing_ok=True)
                continue
            name = entry.group(1)
            sizes[name] = sizes.get(name, 0) + -(-info.st_size // _BLOCK_BYTES) * _BLOCK_BYTES
            if name not in used or file.name.endswith(".json"):
                used[name] = info.st_mtime
    total = sum(sizes.values())
    for name in sorted(sizes, key=lambda entry_name: used[entry_name]):
        if total <= MAX_CACHE_BYTES:
            return
        if name != keep:
            # The data first: bytes alone are no copy
            (folder / f"{name}.json").unlink(missing_ok=True)
            (folder / f"{name}.img").unlink(missing_ok=True)
            total -= sizes[name]
