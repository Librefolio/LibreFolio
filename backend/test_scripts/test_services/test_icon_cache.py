"""
PV-I2 · the icons the instance keeps and serves: the cache, the service that fetches and renews them, the test mode's icons and
the route (LibreFolio 1.5, Privacy; decision D15 for what the route answers when there is no icon).

Under test (new): ``services/icons/cache.py`` (``IconCache``, ``StoredIcon``, ``StoredFailure``), ``services/icons/service.py``
(``IconService``, ``PlaceholderIcons``, ``icon_source``, ``shutdown_icons``, ``browser_address``) and ``api/v1/icons.py``
(``GET /api/v1/icons/{token}``).

The cache:

- ICC-001: an icon is two files, ``<sha256 of the address>.img`` and ``.json``, read back by another ``IconCache``; a failure is
  one. The bytes are renamed into place before the data, nothing is written in place, and a write that fails leaves nothing.
- ICC-002: bytes that are not the ones stored, or data that cannot be read, are no copy, never an exception.
- ICC-003: how long each lasts: 7 days, 24 hours, 10 minutes for a name; a date too far ahead is due.
- ICC-004: ``keep_icon`` rewrites the data only.
- ICC-005: over 20 MB the least used goes, a failure counting 4 KB; the use is noted at most once an hour; the entry just
  written stays; what is not the cache's is left alone; temporary files older than an hour go; several
  threads may store at once.
- ICC-006: a folder that cannot be used: no exception, one log line, ``can_store()`` false for 10 minutes and then true.

The service:

- ICC-010: a fresh copy asks nothing; a hundred requests fetch once; a requester that leaves takes nobody's fetch with it.
- ICC-011: a copy of 8 days is answered at once and renewed afterwards: 304, new bytes, site down.
- ICC-012: a failure is remembered with its reason and its status.
- ICC-013: two renewals at a time, and a first fetch does not wait for them.
- ICC-014: an exception nobody foresaw is an unreachable site, with one log line and its traceback.
- ICC-015: a fetch carries nothing of the request that started it; ``close()`` leaves no task; the disk is off the loop.
- ICC-016: without a folder nothing goes out for 10 minutes, and the image in hand is still served.

The route, through the real middleware (``install_middleware``):

- ICC-020: the barriers: the middleware shows a request in flight, and keeps the headers a route sets.
- ICC-021: 200 and its headers; an SVG has our policy only; 401 without a session.
- ICC-022: the table of D15, one row per reason; the headers of the 302; the ``Location``; who gets a 302 and who a 404.
- ICC-023: a signature that does not hold is a 404 and never reaches the service.
- ICC-024: a renewal keeps nobody awake: no busy reason, the silence goes on.
- ICC-025: the test mode: generated icons, ``.invalid`` missing, no fetcher; outside it, the service on the instance's cache folder.
- ICC-026: out of the OpenAPI schema, registered on the real app.

How. Pure: a data directory and a cache folder under ``tmp_path``, a fake fetcher (``Site``), a clock moved by hand for the
lifetimes, and the virtual loop of ``_icon_lab.py``: ``_settle()`` returns when every task and thread that could go on has. The
modules are imported when a test runs, so the file collects before they exist.

Red until PV-I2: none of the modules exists. ICC-020 is green before it: it proves the harness.
"""

import asyncio
import errno
import hashlib
import inspect
import io
import json
import os
import socket
import threading
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Coroutine, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any

import httpx
import pytest
import structlog
from fastapi import FastAPI, Response
from fastapi.openapi.utils import get_openapi
from fastapi.routing import iter_route_contexts
from PIL import Image
from structlog.testing import capture_logs

from backend.app.api.v1.auth import get_current_user
from backend.app.config import get_data_dir
from backend.app.config.work_dir import CACHE_DIR_VARIABLE, WorkDirError, cache_dir
from backend.app.db.session import get_session_generator
from backend.app.services.platform.middleware import install_middleware
from backend.app.services.platform.sleep_wake import activity as activity_module
from backend.app.services.platform.sleep_wake.activity import Activity
from backend.test_scripts.test_services._icon_lab import IMAGES, LIMIT, PNG, PUBLIC, SVG, Names, Web, _module, own_instance, png, redirect, response, run_virtual

HOUR, DAY = 3600, 24 * 3600
ADDRESS = "https://site.example/a/icon.png"
OTHER = "https://other.example/icon.png"
ETAG, DATE = '"v1"', "Mon, 21 Dec 2026 10:00:00 GMT"
API_PREFIX = "/api/v1"
ROUTE_TEMPLATE = f"{API_PREFIX}/icons/{{token}}"
BLOCK = 4096


# =============================================================================
# THE LAB
# =============================================================================


class Clock:
    """The wall clock of the cache, moved by hand."""

    def __init__(self) -> None:
        self.now = float(int(time.time()))

    def __call__(self) -> float:
        return self.now


def fetched(body: bytes = PNG, media_type: str = "image/png", etag: str | None = None, last_modified: str | None = None) -> Any:
    return _module("fetch").FetchedIcon(body, media_type, etag, last_modified)


def failed(reason: str, status: int | None = None, **more: Any) -> Any:
    fetch = _module("fetch")
    return fetch.FetchFailed(fetch.IconFailure(reason), status, **more)


def is_icon(entry: Any) -> bool:
    return isinstance(entry, _module("cache").StoredIcon)


def is_failure(entry: Any) -> bool:
    return isinstance(entry, _module("cache").StoredFailure)


@dataclass(frozen=True)
class Call:
    address: str
    etag: str | None
    last_modified: str | None
    context: dict[str, Any]


class Site:
    """The fetcher: gives each address its answer (an icon by default; an exception is raised), once its gate, if any, opens."""

    def __init__(self) -> None:
        self.answers: dict[str, Any] = {}
        self.gates: dict[str, asyncio.Event] = {}
        self.calls: list[Call] = []
        self.cancelled: list[str] = []
        self.active: list[str] = []
        self.most_active = 0

    async def fetch(self, url: str, *, etag: str | None = None, last_modified: str | None = None) -> Any:
        self.calls.append(Call(url, etag, last_modified, dict(structlog.contextvars.get_contextvars())))
        self.active.append(url)
        self.most_active = max(self.most_active, len(self.active))
        try:
            await (self.gates[url].wait() if url in self.gates else asyncio.sleep(0))
        except asyncio.CancelledError:
            self.cancelled.append(url)
            raise
        finally:
            self.active.remove(url)
        answer = self.answers.get(url)
        if isinstance(answer, Exception):
            raise answer
        return fetched() if answer is None else answer

    def hold(self, *addresses: str) -> None:
        for address in addresses:
            self.gates[address] = asyncio.Event()

    def release(self) -> None:
        for gate in self.gates.values():
            gate.set()
        self.gates.clear()

    @property
    def asked(self) -> list[str]:
        return [call.address for call in self.calls]


class Disk:
    """Watches every rename of the process, and refuses those a test wants refused (a full disk)."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.renames: list[tuple[Path, Path]] = []
        self.full: Callable[[Path], bool] = lambda _target: False
        for name in ("replace", "rename"):
            monkeypatch.setattr(os, name, self._watched(getattr(os, name)))

    def _watched(self, real: Callable) -> Callable:
        def rename(source: Any, target: Any, **options: Any) -> None:
            if self.full(Path(target)):
                raise OSError(errno.ENOSPC, "No space left on device", str(target))
            self.renames.append((Path(source), Path(target)))
            real(source, target, **options)

        return rename


@dataclass
class Lab:
    folder: Path
    disk: Disk
    clock: Clock = field(default_factory=Clock)
    site: Site = field(default_factory=Site)
    #: Raised instead of giving the folder, when set.
    folder_error: Exception | None = None
    folder_threads: list[int] = field(default_factory=list)
    _parts: dict[str, Any] = field(default_factory=dict)

    def _folder(self) -> Path:
        self.folder_threads.append(threading.get_ident())
        if self.folder_error is not None:
            raise self.folder_error
        return self.folder

    def new_cache(self) -> Any:
        """An ``IconCache`` on the lab's folder: what a server just started has."""
        return _module("cache").IconCache(self._folder, clock=self.clock)

    @property
    def cache(self) -> Any:
        if "cache" not in self._parts:
            self._parts["cache"] = self.new_cache()
        return self._parts["cache"]

    @property
    def service(self) -> Any:
        if "service" not in self._parts:
            self._parts["service"] = _module("service").IconService(self.site, self.cache)
        return self._parts["service"]

    def file(self, address: str, suffix: str) -> Path:
        return self.folder / (hashlib.sha256(address.encode()).hexdigest() + suffix)

    def kept(self, address: str) -> tuple[bool, bool]:
        """Whether the bytes and the data of ``address`` are on disk."""
        return self.file(address, ".img").is_file(), self.file(address, ".json").is_file()

    def run(self, scenario: Coroutine[Any, Any, None]) -> None:
        async def closed() -> None:
            try:
                await scenario
            finally:
                self.site.release()
                if "service" in self._parts:
                    await self.service.close()

        run_virtual(closed())


@pytest.fixture
def lab(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Lab:
    own_instance(monkeypatch, tmp_path)
    folder = tmp_path / "icons"
    folder.mkdir(mode=0o700)
    return Lab(folder, Disk(monkeypatch))


async def _settle() -> None:
    """Everything that can go on without a gate or a later timer has gone on: the virtual clock moves only then."""
    await asyncio.sleep(1)


async def _promptly[T](awaitable: Awaitable[T]) -> T:
    """The answer, without waiting for a held fetch: a minute of virtual time is for ever."""
    return await asyncio.wait_for(awaitable, 60)


def _problems(events: list[Any]) -> list[Any]:
    return [event for event in events if event["log_level"] in ("warning", "error", "critical")]


# =============================================================================
# ICC-001 · 002 · 003 · 004 · ONE ENTRY OF THE CACHE
# =============================================================================


def test_an_icon_is_two_files_and_a_failure_one(lab: Lab) -> None:
    """ICC-001: named after the address, read back by another ``IconCache``."""
    assert lab.cache.clock is lab.clock
    assert lab.cache.read(ADDRESS) is None
    stored = lab.cache.store_icon(ADDRESS, fetched(SVG, "image/svg+xml", ETAG, DATE))
    lab.cache.store_failure(OTHER, failed("http_status", 403))
    assert (lab.kept(ADDRESS), lab.kept(OTHER)) == ((True, True), (False, True))
    assert len(list(lab.folder.iterdir())) == 3, "no other file"
    assert lab.file(ADDRESS, ".img").read_bytes() == SVG
    assert (stored.body, stored.media_type, stored.etag, stored.last_modified) == (SVG, "image/svg+xml", ETAG, DATE)
    assert lab.new_cache().read(ADDRESS) == stored
    failure = lab.new_cache().read(OTHER)
    assert is_failure(failure)
    assert (failure.reason, failure.status) == ("http_status", 403)


def test_the_bytes_are_renamed_into_place_before_the_data(lab: Lab) -> None:
    """ICC-001: from a temporary file of the same folder. A stop between the two leaves no copy, never half of one."""
    lab.cache.store_icon(ADDRESS, fetched())
    assert [target for _source, target in lab.disk.renames] == [lab.file(ADDRESS, ".img"), lab.file(ADDRESS, ".json")]
    assert all(source.parent == lab.folder and source != target for source, target in lab.disk.renames)
    lab.disk.full = lambda target: target.suffix == ".json"
    lab.cache.store_icon(ADDRESS, fetched(SVG, "image/svg+xml"))
    assert lab.file(ADDRESS, ".img").read_bytes() == SVG
    assert lab.new_cache().read(ADDRESS) is None


@pytest.mark.parametrize(("refused", "left"), [(".img", []), (".json", [".img"])])
def test_a_write_that_fails_leaves_no_temporary_file(lab: Lab, refused: str, left: list[str]) -> None:
    """ICC-001: the rename is refused, with the temporary file already written: a full disk must not fill up with them."""
    lab.disk.full = lambda target: target.suffix == refused
    lab.cache.store_icon(ADDRESS, fetched())
    assert not lab.cache.can_store(), "barrier: the write failed"
    assert sorted(path.name for path in lab.folder.iterdir()) == [lab.file(ADDRESS, suffix).name for suffix in left]


@pytest.mark.parametrize("damage", [lambda body: bytes([body[0] ^ 1]) + body[1:], lambda body: body[:-1], lambda body: body + b"\0", lambda _body: b"", None], ids=["one-bit", "cut", "longer", "empty", "missing"])
def test_bytes_that_are_not_the_ones_stored_are_no_copy(lab: Lab, damage: Callable[[bytes], bytes] | None) -> None:
    """ICC-002: and the next fetch puts the icon back."""
    lab.cache.store_icon(ADDRESS, fetched())
    path = lab.file(ADDRESS, ".img")
    if damage is None:
        path.unlink()
    else:
        path.write_bytes(damage(PNG))
    assert lab.new_cache().read(ADDRESS) is None
    lab.cache.store_icon(ADDRESS, fetched())
    assert lab.new_cache().read(ADDRESS).body == PNG


@pytest.mark.parametrize("text", [b"", b"{", b"[]", b"{}", b"null", b"7", b'"x"', b"\xff\xfe\0", "half"], ids=["empty", "open", "list", "no-keys", "null", "number", "text", "not-utf-8", "half"])
@pytest.mark.parametrize("kind", ["icon", "failure"])
def test_data_that_cannot_be_read_is_no_copy(lab: Lab, kind: str, text: bytes | str) -> None:
    """ICC-002."""
    _store(lab, kind)
    path = lab.file(ADDRESS, ".json")
    path.write_bytes(path.read_bytes()[: path.stat().st_size // 2] if isinstance(text, str) else text)
    assert lab.new_cache().read(ADDRESS) is None


def _store(lab: Lab, kind: str) -> Any:
    return lab.cache.store_icon(ADDRESS, fetched(etag=ETAG, last_modified=DATE)) if kind == "icon" else lab.cache.store_failure(ADDRESS, failed("http_status", 403))


@pytest.mark.parametrize("kind", ["icon", "failure"])
def test_data_of_another_type_is_no_copy(lab: Lab, kind: str) -> None:
    """ICC-002: each value of the file in turn becomes a list and an object; each number, one no clock ever gives. A value the
    code does not use may change nothing."""
    whole = _store(lab, kind)
    path = lab.file(ADDRESS, ".json")
    data = json.loads(path.read_bytes())
    assert isinstance(data, dict) and data
    for key, value in data.items():
        for foreign in (["x"], {"x": 1}):
            path.write_text(json.dumps({**data, key: foreign}))
            assert lab.new_cache().read(ADDRESS) in (None, whole), (key, foreign)
        if isinstance(value, int | float):
            for number in (float("nan"), float("inf"), 1e300, -1e300):
                path.write_text(json.dumps({**data, key: number}))
                read = lab.new_cache().read(ADDRESS)
                assert read in (None, whole) or read.is_due(lab.clock()), (key, number)


def test_how_long_each_entry_lasts(lab: Lab) -> None:
    """ICC-003: from the moment it is written. The limits are the contract's."""
    cache, service = _module("cache"), _module("service")
    assert (cache.ICON_FRESH_SECONDS, cache.FAILURE_SECONDS, cache.UNRESOLVED_SECONDS, cache.PAUSE_SECONDS) == (7 * DAY, DAY, 600, 600)
    assert cache.MAX_CACHE_BYTES in (20 * 1024 * 1024, 20_000_000)
    assert service.MAX_PARALLEL_RENEWALS == 2
    icon = lab.cache.store_icon(ADDRESS, fetched())
    kept = lab.cache.keep_icon(OTHER, lab.cache.store_icon(OTHER, fetched()), refetch_in=HOUR)
    failure = lab.cache.store_failure("https://a.example/", failed("too_large"))
    unresolved = lab.cache.store_failure("https://b.example/", failed("unreachable", name_unresolved=True))
    for entry, seconds in ((icon, 7 * DAY), (kept, HOUR), (failure, DAY), (unresolved, 600)):
        assert entry.refetch_at == pytest.approx(lab.clock() + seconds)
        assert not entry.is_due(lab.clock() + seconds - 1)
        assert entry.is_due(lab.clock() + seconds + 1)


@pytest.mark.parametrize("ahead", [2 * HOUR, 400 * DAY])
@pytest.mark.parametrize("kind", ["icon", "failure"])
def test_an_entry_written_by_a_clock_that_was_ahead_is_due(lab: Lab, kind: str, ahead: int) -> None:
    """ICC-003: otherwise a wrong date would keep it for years."""
    lab.clock.now += ahead
    _store(lab, kind)
    assert not lab.new_cache().read(ADDRESS).is_due(lab.clock())
    lab.clock.now -= ahead
    assert lab.new_cache().read(ADDRESS).is_due(lab.clock())


def test_keeping_a_copy_rewrites_its_data_only(lab: Lab) -> None:
    """ICC-004."""
    stored = lab.cache.store_icon(ADDRESS, fetched(etag=ETAG, last_modified=DATE))
    lab.disk.renames.clear()
    lab.clock.now += 8 * DAY
    kept = lab.cache.keep_icon(ADDRESS, stored, refetch_in=DAY)
    assert [target for _source, target in lab.disk.renames] == [lab.file(ADDRESS, ".json")]
    assert kept.refetch_at == pytest.approx(lab.clock() + DAY)
    assert (kept.body, kept.media_type, kept.etag, kept.last_modified) == (PNG, "image/png", ETAG, DATE)
    assert lab.new_cache().read(ADDRESS) == kept


# =============================================================================
# ICC-005 · THE LIMIT OF THE FOLDER
# =============================================================================


def _address(number: int) -> str:
    return f"https://site{number}.example/icon.png"


def _used_now(lab: Lab, address: str) -> None:
    """The date of its data file, which is its last use, on the lab's clock: the disk writes the real one."""
    os.utime(lab.file(address, ".json"), (lab.clock(),) * 2)


def _fill(lab: Lab) -> tuple[list[str], int]:
    """Icons of 512 KB, one a second, as many as fit; their addresses from the oldest, and the 4 KB blocks left free."""
    blocks, each = _module("cache").MAX_CACHE_BYTES // BLOCK, LIMIT // BLOCK + 1
    addresses = [_address(number) for number in range(blocks // each)]
    body = png(LIMIT)
    for address in addresses:
        lab.clock.now += 1
        lab.cache.store_icon(address, fetched(body))
        _used_now(lab, address)
    assert all(lab.kept(address) == (True, True) for address in addresses), "what fits is not thrown away"
    return addresses, blocks % each


def _gone(lab: Lab, addresses: list[str]) -> list[str]:
    """The addresses without a file left; one with half of its files fails the test."""
    kept = {address: lab.kept(address) for address in addresses}
    assert set(kept.values()) <= {(True, True), (False, False)}, "an entry goes whole"
    return [address for address in addresses if kept[address] == (False, False)]


@pytest.mark.parametrize("restarted", [False, True], ids=["same-process", "after-a-restart"])
def test_over_the_limit_the_least_used_goes(lab: Lab, restarted: bool) -> None:
    """ICC-005: the oldest one was read later, so the second goes."""
    addresses, _free = _fill(lab)
    cache = lab.new_cache() if restarted else lab.cache
    lab.clock.now += 2 * HOUR
    assert is_icon(cache.read(addresses[0]))
    cache.store_icon(ADDRESS, fetched(png(LIMIT)))
    assert _gone(lab, addresses) == [addresses[1]]
    assert lab.kept(ADDRESS) == (True, True)


def test_a_failure_counts_as_one_block_of_the_disk(lab: Lab) -> None:
    """ICC-005: a few hundred bytes each, they would never reach the limit; on disk they do."""
    addresses, free = _fill(lab)
    assert free > 0
    for number in range(free):
        lab.clock.now += 1
        lab.cache.store_failure(f"https://gone{number}.example/", failed("http_status", 404))
        _used_now(lab, f"https://gone{number}.example/")
    assert _gone(lab, addresses) == []
    lab.clock.now += 1
    lab.cache.store_failure(OTHER, failed("http_status", 404))
    assert _gone(lab, addresses) == [addresses[0]]


def test_the_entry_just_written_stays_even_when_its_clock_is_the_oldest(lab: Lab) -> None:
    """ICC-005: the clock was a month ahead, and went back."""
    lab.clock.now += 30 * DAY
    addresses, _free = _fill(lab)
    lab.clock.now -= 30 * DAY
    lab.cache.store_icon(ADDRESS, fetched(png(LIMIT)))
    assert lab.kept(ADDRESS) == (True, True)
    assert _gone(lab, addresses) == [addresses[0]]


def test_the_use_is_noted_at_most_once_an_hour(lab: Lab) -> None:
    """ICC-005: in the date of the data file, by the cache's own clock."""
    noted = []
    lab.cache.store_icon(ADDRESS, fetched())
    start = lab.clock()
    for minutes in (0, 50, 70, 110, 140):
        lab.clock.now = start + minutes * 60
        assert is_icon(lab.cache.read(ADDRESS))
        noted.append(round((lab.file(ADDRESS, ".json").stat().st_mtime - start) / 60))
    assert noted == [0, 0, 70, 70, 140]


def test_what_is_not_the_cache_s_is_left_alone(lab: Lab) -> None:
    """ICC-005: whatever its age; and it is no copy of anything."""
    names = ["notes.txt", ".hidden", "short.img", "short.json", "a" * 64 + ".txt", "z" * 64 + ".img", "folder/inside.json"]
    for name in names:
        path = lab.folder / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"not ours")
        os.utime(path, (1, 1))
    addresses, _free = _fill(lab)
    lab.cache.store_icon(ADDRESS, fetched(png(LIMIT)))
    assert _gone(lab, addresses), "barrier: the limit was applied"
    assert [name for name in names if not (lab.folder / name).is_file()] == []


def test_temporary_files_older_than_an_hour_are_removed(lab: Lab) -> None:
    """ICC-005: what a stop left behind, under the names the cache itself gave; a younger one may still be written to."""
    lab.cache.store_icon(ADDRESS, fetched())
    (old, _), (young, _) = lab.disk.renames
    assert old.name != young.name and not old.exists() and not young.exists()
    for path, age in ((old, 2 * HOUR), (young, 600)):
        path.write_bytes(b"half an icon")
        os.utime(path, (lab.clock() - age,) * 2)
    lab.cache.store_icon(OTHER, fetched())
    assert (old.exists(), young.exists()) == (False, True)
    assert is_icon(lab.cache.read(ADDRESS))


def test_threads_that_store_together_leave_a_working_folder_within_the_limit(lab: Lab, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICC-005: the service stores from several threads, and the limit is always near. While one looks through the folder a
    temporary file of another becomes an icon, or an entry goes: a file no longer there is not a disk to give up on."""
    workers, entry = 8, 3 * BLOCK
    limit = 4 * entry
    monkeypatch.setattr(_module("cache"), "MAX_CACHE_BYTES", limit)
    body = png(BLOCK + 1)

    def store(worker: int) -> None:
        for number in range(60):
            lab.cache.store_icon(f"https://site{worker}.example/{number}.png", fetched(body))

    def on_disk() -> int:
        return sum(-(-path.stat().st_size // BLOCK) * BLOCK for path in lab.folder.iterdir())

    with capture_logs() as events, ThreadPoolExecutor(max_workers=workers) as threads:
        list(threads.map(store, range(workers)))
    assert _problems(events) == []
    assert lab.cache.can_store()
    assert entry <= on_disk() <= limit + workers * entry
    lab.cache.store_icon(ADDRESS, fetched(body))
    assert on_disk() <= limit
    assert is_icon(lab.new_cache().read(ADDRESS))


# =============================================================================
# ICC-006 · A FOLDER THAT CANNOT BE USED
# =============================================================================


def _break(lab: Lab, how: str) -> None:
    if how == "refused-folder":
        lab.folder_error = WorkDirError(lab.folder, CACHE_DIR_VARIABLE, "can be read by other users")
    elif how == "folder-error":
        lab.folder_error = PermissionError(errno.EACCES, "Permission denied", str(lab.folder))
    elif how == "not-a-folder":
        lab.folder = lab.folder.parent / "a-file" / "icons"
        lab.folder.parent.write_bytes(b"")
    else:
        lab.disk.full = lambda _target: True


@pytest.mark.parametrize("how", ["refused-folder", "folder-error", "not-a-folder", "full-disk"])
def test_a_folder_that_cannot_be_used_is_one_log_line_and_a_pause(lab: Lab, how: str) -> None:
    """ICC-006: whoever stores still gets what it stored; ten minutes later the folder is tried again."""
    assert lab.cache.can_store()
    healthy = lab.folder
    _break(lab, how)
    with capture_logs() as events:
        for _ in range(3):
            assert lab.cache.read(ADDRESS) is None
            stored = lab.cache.store_icon(ADDRESS, fetched(etag=ETAG))
            assert (stored.body, stored.etag, stored.refetch_at) == (PNG, ETAG, pytest.approx(lab.clock() + 7 * DAY))
            assert lab.cache.keep_icon(ADDRESS, stored, refetch_in=DAY).body == PNG
            assert lab.cache.store_failure(OTHER, failed("http_status", 500)).status == 500
            assert not lab.cache.can_store()
            lab.clock.now += 60
    assert len(_problems(events)) == 1, events
    assert "site.example" not in repr(events) and "other.example" not in repr(events)

    lab.folder, lab.folder_error, lab.disk.full = healthy, None, lambda _target: False
    lab.clock.now += 600 - 3 * 60 - 1
    assert not lab.cache.can_store()
    lab.clock.now += 2
    assert lab.cache.can_store()
    lab.cache.store_icon(ADDRESS, fetched())
    assert is_icon(lab.new_cache().read(ADDRESS))


# =============================================================================
# ICC-010 · 011 · 012 · FETCHING, RENEWING, REMEMBERING
# =============================================================================


def test_an_icon_is_fetched_once_and_then_read(lab: Lab) -> None:
    """ICC-010: up to seven days, by this process and by the next."""

    async def scenario() -> None:
        first = await _promptly(lab.service.icon(ADDRESS))
        assert is_icon(first) and first.body == PNG
        assert lab.site.calls == [Call(ADDRESS, None, None, {})]
        lab.clock.now += 7 * DAY - 60
        assert (await _promptly(lab.service.icon(ADDRESS))).body == PNG
        assert (await _promptly(_module("service").IconService(lab.site, lab.new_cache()).icon(ADDRESS))).body == PNG
        await _settle()
        assert len(lab.site.calls) == 1

    lab.run(scenario())


def test_a_hundred_requests_together_fetch_once(lab: Lab) -> None:
    """ICC-010: and another address has a fetch of its own."""

    async def scenario() -> None:
        lab.site.hold(ADDRESS)
        waiting = [asyncio.create_task(lab.service.icon(ADDRESS)) for _ in range(100)]
        await _settle()
        assert (await _promptly(lab.service.icon(OTHER))).body == PNG
        lab.site.release()
        assert {entry.body for entry in await _promptly(asyncio.gather(*waiting))} == {PNG}
        assert lab.site.asked == [ADDRESS, OTHER]

    lab.run(scenario())


def test_a_requester_that_leaves_does_not_stop_the_fetch(lab: Lab) -> None:
    """ICC-010: not for the one still waiting, nor, with nobody left, for the next."""

    async def scenario() -> None:
        lab.site.hold(ADDRESS, OTHER)
        first, second, alone = (asyncio.create_task(lab.service.icon(address)) for address in (ADDRESS, ADDRESS, OTHER))
        await _settle()
        first.cancel()
        alone.cancel()
        await _settle()
        assert first.cancelled() and alone.cancelled() and not second.done()
        lab.site.release()
        assert (await _promptly(second)).body == PNG
        await _settle()
        assert (await _promptly(lab.service.icon(OTHER))).body == PNG
        assert (sorted(lab.site.asked), lab.site.cancelled) == (sorted([ADDRESS, OTHER]), [])

    lab.run(scenario())


def test_a_copy_stored_meanwhile_is_not_fetched_again(lab: Lab, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICC-010: a request looks for the copy just before another one's fetch stores it: its own task looks again."""
    lab.cache.store_icon(ADDRESS, fetched())
    real, looks = lab.cache.read, []

    def read(address: str) -> Any:
        looks.append(address)
        return None if len(looks) == 1 else real(address)

    monkeypatch.setattr(lab.cache, "read", read)

    async def scenario() -> None:
        assert (await _promptly(lab.service.icon(ADDRESS))).body == PNG
        assert looks, "barrier: the first look found nothing"
        assert lab.site.calls == []

    lab.run(scenario())


def _not_modified() -> Any:
    return _module("fetch").NotModified()


@pytest.mark.parametrize("kind", ["not-modified", "new-bytes", "same-bytes"])
def test_a_copy_of_eight_days_is_answered_at_once_and_renewed_afterwards(lab: Lab, kind: str) -> None:
    """ICC-011: asking with the copy's validators; the renewed one holds for seven days more."""
    answer, body = {"not-modified": (_not_modified(), PNG), "new-bytes": (fetched(SVG, "image/svg+xml", '"v2"'), SVG), "same-bytes": (fetched(), PNG)}[kind]

    async def scenario() -> None:
        lab.site.answers[ADDRESS] = fetched(etag=ETAG, last_modified=DATE)
        await _promptly(lab.service.icon(ADDRESS))
        lab.clock.now += 8 * DAY
        lab.site.answers[ADDRESS] = answer
        lab.site.hold(ADDRESS)
        for _ in range(3):
            assert (await _promptly(lab.service.icon(ADDRESS))).body == PNG
            await _settle()
        assert lab.site.calls[1:] == [Call(ADDRESS, ETAG, DATE, {})]
        lab.site.release()
        await _settle()
        renewed = await _promptly(lab.service.icon(ADDRESS))
        assert renewed.body == body
        assert renewed.refetch_at == pytest.approx(lab.clock() + 7 * DAY)
        assert renewed.etag == {"not-modified": ETAG, "new-bytes": '"v2"', "same-bytes": None}[kind]
        lab.clock.now += 7 * DAY - 60
        await _promptly(lab.service.icon(ADDRESS))
        await _settle()
        assert len(lab.site.calls) == 2

    lab.run(scenario())


FAILED_FETCHES: dict[str, tuple[Callable[[], Any], int]] = {
    "site-down": (lambda: failed("unreachable"), DAY),
    "icon-gone": (lambda: failed("http_status", 404), DAY),
    "not-an-image": (lambda: failed("not_an_image"), DAY),
    "name-unresolved": (lambda: failed("unreachable", name_unresolved=True), 600),
    "unforeseen": (lambda: RuntimeError("a defect"), DAY),
}


@pytest.mark.parametrize("kind", list(FAILED_FETCHES))
def test_an_old_copy_outlives_a_renewal_that_failed(lab: Lab, kind: str) -> None:
    """ICC-011: and the site is not asked again before its time; a day for all but a name that does not resolve."""
    answer, seconds = FAILED_FETCHES[kind]

    async def scenario() -> None:
        lab.site.answers[ADDRESS] = fetched(etag=ETAG)
        await _promptly(lab.service.icon(ADDRESS))
        lab.clock.now += 8 * DAY
        lab.site.answers[ADDRESS] = answer()
        for elapsed, calls in ((0, 2), (seconds - 60, 2), (120, 3)):
            lab.clock.now += elapsed
            for _ in range(2):
                entry = await _promptly(lab.service.icon(ADDRESS))
                assert is_icon(entry) and entry.body == PNG
                await _settle()
            assert len(lab.site.calls) == calls, f"{elapsed} seconds later"
        assert lab.site.calls[-1].etag == ETAG

    lab.run(scenario())


@pytest.mark.parametrize("kind", list(FAILED_FETCHES))
def test_a_failure_is_remembered_with_its_reason(lab: Lab, kind: str) -> None:
    """ICC-012: also by the next process; then the site is asked again, and its icon served."""
    answer, seconds = FAILED_FETCHES[kind]
    expected = {"icon-gone": ("http_status", 404), "not-an-image": ("not_an_image", None)}.get(kind, ("unreachable", None))

    async def scenario() -> None:
        lab.site.answers[ADDRESS] = answer()
        restarted = _module("service").IconService(lab.site, lab.new_cache())
        for service, elapsed in ((lab.service, 0), (lab.service, seconds - 60), (restarted, 0)):
            lab.clock.now += elapsed
            entry = await _promptly(service.icon(ADDRESS))
            assert is_failure(entry)
            assert (entry.reason, entry.status) == expected
            await _settle()
        assert len(lab.site.calls) == 1
        lab.clock.now += 120
        del lab.site.answers[ADDRESS]
        await _promptly(lab.service.icon(ADDRESS))
        await _settle()
        assert is_icon(await _promptly(lab.service.icon(ADDRESS)))
        assert len(lab.site.calls) == 2

    lab.run(scenario())


# =============================================================================
# ICC-013 · 014 · 015 · 016 · THE SERVICE'S TASKS
# =============================================================================


def test_two_renewals_at_a_time_and_a_first_fetch_does_not_wait_for_them(lab: Lab) -> None:
    """ICC-013: the other two places of the fetcher stay for icons nobody has yet."""
    old = [_address(number) for number in range(5)]

    async def scenario() -> None:
        for address in old:
            await _promptly(lab.service.icon(address))
        lab.clock.now += 8 * DAY
        lab.site.most_active = 0
        lab.site.hold(*old)
        for address in old:
            assert is_icon(await _promptly(lab.service.icon(address)))
        await _settle()
        assert len(lab.site.active) == 2
        assert is_icon(await _promptly(lab.service.icon(ADDRESS)))
        assert len(set(lab.site.active) & set(old)) == 2 and lab.site.most_active == 3
        lab.site.release()
        await _settle()
        assert sorted(lab.site.asked) == sorted([*old, *old, ADDRESS]), "each one renewed, once"

    lab.run(scenario())


@pytest.mark.parametrize("has_copy", [False, True], ids=["no-copy", "old-copy"])
def test_an_unforeseen_exception_is_one_log_line_with_its_traceback(lab: Lab, has_copy: bool) -> None:
    """ICC-014: what is answered then, and for how long, is ICC-011 and ICC-012. Two requests waiting together get it both."""

    async def scenario() -> None:
        if has_copy:
            await _promptly(lab.service.icon(ADDRESS))
            lab.clock.now += 8 * DAY
        lab.site.answers[ADDRESS] = RuntimeError("a defect")
        with capture_logs() as events:
            entries = await _promptly(asyncio.gather(lab.service.icon(ADDRESS), lab.service.icon(ADDRESS)))
            await _settle()
        assert [is_icon(entry) for entry in entries] == [has_copy] * 2
        [line] = _problems(events)
        assert line.get("exc_info"), line
        assert "/a/icon.png" not in repr({key: value for key, value in line.items() if key != "exc_info"})

    lab.run(scenario())


def test_a_fetch_carries_nothing_of_the_request_that_started_it(lab: Lab) -> None:
    """ICC-015: its log lines would name a request that is over."""

    async def scenario() -> None:
        with capture_logs(processors=[structlog.contextvars.merge_contextvars]) as events, structlog.contextvars.bound_contextvars(request_id="r1"):
            structlog.get_logger("barrier").info("a line of the request")
            assert events[0]["request_id"] == "r1", "barrier: the lines of a request carry its id"
            await _promptly(lab.service.icon(ADDRESS))
            lab.clock.now += 8 * DAY
            lab.site.answers[ADDRESS] = RuntimeError("a defect")
            await _promptly(lab.service.icon(ADDRESS))
            await _settle()
        assert [call.context for call in lab.site.calls] == [{}, {}]
        [line] = _problems(events)
        assert "request_id" not in line

    lab.run(scenario())


def test_closing_ends_every_task(lab: Lab) -> None:
    """ICC-015: a first fetch, a renewal, and renewals waiting for their turn; closing twice is harmless."""
    old = [_address(number) for number in range(4)]

    async def scenario() -> None:
        for address in old:
            await _promptly(lab.service.icon(address))
        lab.clock.now += 8 * DAY
        lab.site.hold(ADDRESS, *old)
        before = asyncio.all_tasks()
        for address in old:
            await _promptly(lab.service.icon(address))
        waiting = asyncio.create_task(lab.service.icon(ADDRESS))
        await _settle()
        held = sorted(lab.site.active)
        assert len(held) == 3 and ADDRESS in held, "barrier: a first fetch and two renewals, while two more wait"
        await _promptly(lab.service.close())
        assert (lab.site.active, sorted(lab.site.cancelled)) == ([], held)
        await asyncio.wait([waiting], timeout=60)
        assert asyncio.all_tasks() - before == set(), "a task outlived close()"
        await _promptly(lab.service.close())

    lab.run(scenario())


def test_the_disk_is_never_used_on_the_event_loop(lab: Lab) -> None:
    """ICC-015: reading, storing and renewing."""

    async def scenario() -> None:
        for _ in range(2):
            await _promptly(lab.service.icon(ADDRESS))
            await _settle()
            lab.clock.now += 8 * DAY
        assert len(lab.site.calls) == 2
        assert lab.folder_threads
        assert threading.get_ident() not in lab.folder_threads

    lab.run(scenario())


@pytest.mark.parametrize("how", ["refused-folder", "folder-error", "not-a-folder"])
def test_without_a_folder_nothing_goes_out_for_ten_minutes(lab: Lab, how: str) -> None:
    """ICC-016: every visit would be a fetch, with nowhere to remember it. One log line."""
    healthy = lab.folder

    async def scenario() -> None:
        _break(lab, how)
        with capture_logs() as events:
            for address in (ADDRESS, OTHER, ADDRESS):
                entry = await _promptly(lab.service.icon(address))
                assert is_failure(entry) and entry.reason == "unreachable"
                lab.clock.now += 60
        assert (lab.site.calls, len(_problems(events))) == ([], 1)
        lab.folder, lab.folder_error = healthy, None
        lab.clock.now += 600 - 3 * 60 - 1
        assert is_failure(await _promptly(lab.service.icon(ADDRESS)))
        assert lab.site.calls == []
        lab.clock.now += 2
        assert is_icon(await _promptly(lab.service.icon(ADDRESS)))
        assert lab.site.asked == [ADDRESS]

    lab.run(scenario())


def test_the_fetch_that_finds_the_disk_full_still_serves_its_image(lab: Lab) -> None:
    """ICC-016: the only one to go out in ten minutes."""

    async def scenario() -> None:
        lab.disk.full = lambda _target: True
        with capture_logs() as events:
            entry = await _promptly(lab.service.icon(ADDRESS))
            assert is_icon(entry) and entry.body == PNG
            for address in (ADDRESS, OTHER):
                assert is_failure(await _promptly(lab.service.icon(address)))
            await _settle()
        assert (lab.site.asked, len(_problems(events))) == ([ADDRESS], 1)
        lab.clock.now += 601
        assert is_icon(await _promptly(lab.service.icon(OTHER)))
        assert lab.site.asked == [ADDRESS, OTHER]

    lab.run(scenario())


def test_an_old_copy_is_served_while_the_disk_is_full(lab: Lab) -> None:
    """ICC-016: its renewal cannot be stored, and is not tried at every visit."""

    async def scenario() -> None:
        await _promptly(lab.service.icon(ADDRESS))
        lab.clock.now += 8 * DAY
        lab.disk.full = lambda _target: True
        for _ in range(4):
            entry = await _promptly(lab.service.icon(ADDRESS))
            assert is_icon(entry) and entry.body == PNG
            await _settle()
            lab.clock.now += 60
        assert len(lab.site.calls) == 2

    lab.run(scenario())


# =============================================================================
# ICC-020 · THE BARRIERS OF THE ROUTE'S TESTS
# =============================================================================

SVG_POLICY = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
IMAGE = {"Sec-Fetch-Dest": "image"}


@dataclass
class Instance:
    """The app a test asks: the real middleware, a private record of the activity on the lab's clock."""

    app: FastAPI
    activity: Activity

    async def get(self, path: str, headers: dict[str, str] | None = None) -> httpx.Response:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://icons.test") as client:
            return await _promptly(client.get(path, headers=IMAGE if headers is None else headers))


@pytest.fixture
def bare(lab: Lab, monkeypatch: pytest.MonkeyPatch) -> Instance:
    """The app without the icons' route."""
    app = FastAPI()
    install_middleware(app)
    record = Activity(clock=lab.clock)
    monkeypatch.setattr(activity_module, "ACTIVITY", record)
    return Instance(app, record)


async def _signed_in() -> object:
    return object()


@pytest.fixture
def instance(bare: Instance, lab: Lab) -> Iterator[Instance]:
    """The icons' route with a signed-in user, on the lab's service."""
    signing = _module("signing")
    signing.signing_key.cache_clear()

    async def source() -> Any:
        return lab.service

    bare.app.include_router(_route_module().router, prefix=API_PREFIX)
    bare.app.dependency_overrides[get_current_user] = _signed_in
    bare.app.dependency_overrides[_module("service").icon_source] = source
    yield bare
    signing.signing_key.cache_clear()


def _route_module() -> ModuleType:
    import backend.app.api.v1.icons as route  # noqa: PLC0415 — new in PV-I2: this file must be collected before it exists

    return route


def _path(address: str) -> str:
    served = _module("signing").served_icon_url(address)
    assert served is not None and served.startswith(f"{API_PREFIX}/icons/")
    return served


def _words(answer: httpx.Response, name: str) -> set[str]:
    return {word.strip().lower() for word in answer.headers.get(name, "").split(",") if word.strip()}


@pytest.mark.parametrize("framed", [False, True], ids=["default", "frame-protection"])
def test_the_middleware_shows_a_held_request_and_keeps_a_route_s_headers(bare: Instance, lab: Lab, framed: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICC-020: green before PV-I2. Without these, the tests of the silence and of the headers would pass for nothing."""
    monkeypatch.setenv("LIBREFOLIO_FRAME_PROTECTION", "1" if framed else "0")
    gate = asyncio.Event()

    @bare.app.get(f"{API_PREFIX}/held")
    async def held() -> dict[str, bool]:
        await gate.wait()
        return {"ok": True}

    @bare.app.get(f"{API_PREFIX}/own-headers")
    async def own_headers() -> Response:
        return Response(SVG, media_type="image/svg+xml", headers={"Content-Security-Policy": SVG_POLICY, "Referrer-Policy": "no-referrer"})

    async def scenario() -> None:
        lab.clock.now += 100
        assert (bare.activity.busy_reasons(), bare.activity.idle_seconds()) == ((), 100)
        request = asyncio.create_task(bare.get(f"{API_PREFIX}/held"))
        await _settle()
        assert (bare.activity.busy_reasons(), bare.activity.idle_seconds()) == (("requests",), 0)
        gate.set()
        plain = await request
        assert plain.headers.get_list("referrer-policy") == ["strict-origin-when-cross-origin"]
        assert plain.headers.get("x-frame-options") == ("SAMEORIGIN" if framed else None)
        own = await bare.get(f"{API_PREFIX}/own-headers")
        assert own.headers.get_list("content-security-policy") == [SVG_POLICY]
        assert own.headers.get_list("referrer-policy") == ["no-referrer"]

    lab.run(scenario())


# =============================================================================
# ICC-021 · AN ICON
# =============================================================================


@pytest.mark.parametrize("headers", [IMAGE, {"Sec-Fetch-Dest": "document", "Accept": "text/html"}, {}], ids=["image", "navigation", "neither"])
@pytest.mark.parametrize("media_type", ["image/png", "image/x-icon", "image/svg+xml"])
def test_an_icon_is_served_with_its_type_and_its_headers(instance: Instance, lab: Lab, media_type: str, headers: dict[str, str]) -> None:
    """ICC-021: whoever asks; the browser keeps it a day, a shared cache never."""

    async def scenario() -> None:
        lab.site.answers[ADDRESS] = fetched(IMAGES[media_type], media_type)
        answer = await instance.get(_path(ADDRESS), headers)
        assert (answer.status_code, answer.content) == (200, IMAGES[media_type])
        assert answer.headers.get_list("content-type") == [media_type]
        assert _words(answer, "cache-control") == {"private", "max-age=86400"}
        assert answer.headers.get_list("x-content-type-options") == ["nosniff"]

    lab.run(scenario())


@pytest.mark.parametrize("framed", [False, True], ids=["default", "frame-protection"])
def test_an_svg_has_one_policy_and_it_is_ours(instance: Instance, lab: Lab, framed: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICC-021: opened on its own page it runs no script and loads nothing."""
    monkeypatch.setenv("LIBREFOLIO_FRAME_PROTECTION", "1" if framed else "0")

    async def scenario() -> None:
        lab.site.answers[ADDRESS] = fetched(SVG, "image/svg+xml")
        answer = await instance.get(_path(ADDRESS))
        assert answer.status_code == 200
        assert answer.headers.get("x-frame-options") == ("SAMEORIGIN" if framed else None), "barrier: the switch took"
        assert answer.headers.get_list("content-security-policy") == [SVG_POLICY]

    lab.run(scenario())


async def _no_session() -> AsyncIterator[None]:
    yield None


def test_without_a_session_the_answer_is_401_and_nothing_is_fetched(instance: Instance, lab: Lab) -> None:
    """ICC-021: whether the signature holds or not."""
    del instance.app.dependency_overrides[get_current_user]
    instance.app.dependency_overrides[get_session_generator] = _no_session

    async def scenario() -> None:
        for path in (_path(ADDRESS), _path(ADDRESS) + "x"):
            answer = await instance.get(path)
            assert (answer.status_code, answer.headers.get("location")) == (401, None)
        await _settle()
        assert lab.site.calls == []

    lab.run(scenario())


# =============================================================================
# ICC-022 · D15: NO ICON
# =============================================================================


def _assert_missing(answer: httpx.Response) -> None:
    """The 404 of the fallback. It varies as the 302 does: a browser that got it for a navigation must ask again for an image."""
    assert (answer.status_code, answer.headers.get("location")) == (404, None)
    assert _words(answer, "cache-control") == {"private", "max-age=3600"}
    assert {"sec-fetch-dest", "accept"} <= _words(answer, "vary")


def _assert_sent_to(answer: httpx.Response, address: str) -> None:
    assert answer.status_code == 302
    assert answer.headers.get_list("location") == [address]
    assert answer.headers.get_list("referrer-policy") == ["no-referrer"]
    assert _words(answer, "cache-control") == {"private", "max-age=3600"}
    assert {"sec-fetch-dest", "accept"} <= _words(answer, "vary")


#: The address, why it could not be fetched, and whether the browser is sent there.
D15_ROWS = [
    (ADDRESS, "http_status", 404, False),
    (ADDRESS, "http_status", 410, False),
    *((ADDRESS, "http_status", status, True) for status in (302, 401, 403, 429, 500, 503)),
    (ADDRESS, "too_large", None, True),
    (ADDRESS, "not_an_image", None, True),
    (ADDRESS, "unreachable", None, True),
    ("http://site.example/icon.png", "refused_address", None, True),
    ("http://nas.home:8080/icon.png", "refused_address", None, True),
    ("https://192.168.1.10/icon.png", "refused_address", None, True),
    *((address, "refused_address", None, False) for address in ("https://user:pw@site.example/x", "https://user@site.example/x", "ftp://site.example/x", "javascript:alert(1)", "not an address", "https://", "//site.example/x", "/\\site.example/x", "/\t/site.example/x")),
]


@pytest.mark.parametrize(("address", "reason", "status", "sent"), D15_ROWS)
def test_what_a_missing_icon_answers(instance: Instance, lab: Lab, address: str, reason: str, status: int | None, sent: bool) -> None:
    """ICC-022: the table of D15; and a second round the same, without asking the site."""

    async def scenario() -> None:
        lab.site.answers[address] = failed(reason, status)
        for _ in range(2):
            answer = await instance.get(_path(address))
            if sent:
                _assert_sent_to(answer, address)
            else:
                _assert_missing(answer)
            await _settle()
        # An address no browser gets either may be refused before the service is asked.
        assert lab.site.asked == [address] or (not sent and reason == "refused_address" and lab.site.asked == [])

    lab.run(scenario())


@pytest.mark.parametrize(
    ("headers", "sent"),
    [
        ({"Sec-Fetch-Dest": "image"}, True),
        ({"Sec-Fetch-Dest": "image", "Accept": "text/html"}, True),
        *(({"Sec-Fetch-Dest": destination, "Accept": "image/png"}, False) for destination in ("document", "empty", "iframe", "script", "")),
        ({"Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8"}, False),
        ({"Accept": "image/png, Text/HTML"}, False),
        ({"Accept": "image/avif,image/webp,image/*,*/*;q=0.8"}, True),
        ({"Accept": "*/*"}, True),
    ],
)
def test_only_an_image_is_sent_to_the_original(instance: Instance, lab: Lab, headers: dict[str, str], sent: bool) -> None:
    """ICC-022: a signed address sent as a link must not lead away from the instance."""

    async def scenario() -> None:
        lab.site.answers[ADDRESS] = failed("unreachable")
        answer = await instance.get(_path(ADDRESS), headers)
        if sent:
            _assert_sent_to(answer, ADDRESS)
        else:
            _assert_missing(answer)

    lab.run(scenario())


def _lower_codes(text: str) -> str:
    """``text`` with the case of its percent codes put aside."""
    return "%".join(part[:2].lower() + part[2:] if index else part for index, part in enumerate(text.split("%")))


ORIGINALS = [
    (ADDRESS, ADDRESS),
    ("http://nas.home:8080/a?b=1&c=2", "http://nas.home:8080/a?b=1&c=2"),
    ("https://bücher.example/caffè/图.png?q=à", "https://xn--bcher-kva.example/caff%c3%a8/%e5%9b%be.png?q=%c3%a0"),
    ("https://site.example/a%2Fb", "https://site.example/a%2fb"),
    ("https://site.example/a b", "https://site.example/a%20b"),
    *((address, None) for address in ("https://user:pw@site.example/x", "https://user@site.example/x", "ftp://site.example/x", "data:image/png,x", "javascript:alert(1)", "", "x", "https://", "https:///x", "//site.example/x")),
    # A stored text with a control character: refused whole, never cleaned up.
    *((address, None) for address in ("https://site.example/x\r\nSet-Cookie: a=1", "https://site.example/x\nX: 1", "https://site.example/\tx", "https://si\nte.example/x", "ht\ttps://site.example/x", "https://site.example/\0")),
    ("https://a.example/\ud800", None),  # half a surrogate pair: no UTF-8 text, so no address
]


@pytest.mark.parametrize(("address", "location"), ORIGINALS)
def test_the_browser_gets_an_ascii_address_or_none(instance: Instance, lab: Lab, address: str, location: str | None) -> None:
    """ICC-022: ``browser_address``, and the ``Location`` made with it."""
    given = _module("service").browser_address(address)
    assert (given if given is None else _lower_codes(given)) == location

    async def scenario() -> None:
        lab.site.answers[address] = failed("refused_address")
        answer = await instance.get(_path(address))
        assert "set-cookie" not in answer.headers and "x" not in answer.headers
        if location is None:
            _assert_missing(answer)
        else:
            _assert_sent_to(answer, given)

    if address and not address.startswith("data:"):  # those two are never signed: no route to ask
        lab.run(scenario())
    else:
        assert _module("signing").served_icon_url(address) == address


def test_an_old_copy_is_never_a_redirect(instance: Instance, lab: Lab) -> None:
    """ICC-022: its renewal failed, at once and the day after."""

    async def scenario() -> None:
        await instance.get(_path(ADDRESS))
        lab.site.answers[ADDRESS] = failed("http_status", 403)
        lab.clock.now += 8 * DAY
        for _ in range(3):
            answer = await instance.get(_path(ADDRESS))
            assert (answer.status_code, answer.content) == (200, PNG)
            await _settle()
            lab.clock.now += DAY + 60
        assert len(lab.site.calls) == 4

    lab.run(scenario())


def test_the_route_the_service_and_the_real_fetcher_fit_together(instance: Instance, lab: Lab) -> None:
    """ICC-022: the fake ``Site`` of the other tests answers as ``IconFetcher`` does. A redirect, a home address, plain http."""
    web = Web(redirect("/moved"), response(200, SVG))
    names = Names({"nas.example": [("192.168.1.10",)]})
    service = _module("service").IconService(_module("fetch").IconFetcher(resolve=names, network=web), lab.cache)

    async def source() -> Any:
        return service

    instance.app.dependency_overrides[_module("service").icon_source] = source

    async def scenario() -> None:
        icon = await instance.get(_path(ADDRESS))
        assert (icon.status_code, icon.headers["content-type"], icon.content) == (200, "image/svg+xml", SVG)
        for address in ("https://nas.example/x", "http://site.example/x"):
            _assert_sent_to(await instance.get(_path(address)), address)
        _assert_missing(await instance.get(_path("https://user:pw@site.example/x")))
        assert web.connects == [(PUBLIC, 443)] * 2
        await service.close()

    lab.run(scenario())


# =============================================================================
# ICC-023 · THE SIGNATURE
# =============================================================================


def test_a_signature_that_does_not_hold_never_reaches_the_service(instance: Instance, lab: Lab, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICC-023: altered, of another address, of another key, none; for an image as for a navigation."""
    asked: list[str] = []

    class Spy:
        async def icon(self, address: str) -> Any:
            asked.append(address)
            return lab.cache.store_icon(address, fetched())

    async def source() -> Spy:
        return Spy()

    instance.app.dependency_overrides[_module("service").icon_source] = source
    signing = _module("signing")
    monkeypatch.setenv("LIBREFOLIO_INSTANCE_KEY", "another-instance-key-of-40-characters-00")
    signing.signing_key.cache_clear()
    foreign = _path(ADDRESS)
    monkeypatch.delenv("LIBREFOLIO_INSTANCE_KEY")
    signing.signing_key.cache_clear()
    good = _path(ADDRESS)
    (encoded, _, signature), (_, _, of_other) = good.partition("."), _path(OTHER).partition(".")
    altered = ("A" if signature[0] != "A" else "B") + signature[1:]
    bad = [foreign, f"{encoded}.{altered}", f"{encoded}.{of_other}", f"{encoded}.", encoded, f"{API_PREFIX}/icons/", f"{API_PREFIX}/icons/.", f"{API_PREFIX}/icons/garbage", f"{API_PREFIX}/icons/%C3%A8.%00"]

    async def scenario() -> None:
        assert (await instance.get(good)).status_code == 200
        assert asked == [ADDRESS], "barrier: the spy is what the route asks"
        for path in bad:
            for headers in (IMAGE, {}):
                answer = await instance.get(path, headers)
                assert (answer.status_code, answer.headers.get("location")) == (404, None), path
        assert asked == [ADDRESS]

    lab.run(scenario())


# =============================================================================
# ICC-024 · A RENEWAL KEEPS NOBODY AWAKE
# =============================================================================


def test_a_renewal_is_not_work_in_progress(instance: Instance, lab: Lab) -> None:
    """ICC-024: a machine that sleeps when nobody uses it must not wait for a site. The first fetch does count: someone waits."""
    activity = instance.activity

    async def scenario() -> None:
        lab.site.hold(ADDRESS)
        first = asyncio.create_task(instance.get(_path(ADDRESS)))
        await _settle()
        assert (lab.site.active, activity.busy_reasons()) == ([ADDRESS], ("requests",))
        lab.site.release()
        assert (await first).status_code == 200

        lab.clock.now += 8 * DAY
        lab.site.hold(ADDRESS)
        assert (await instance.get(_path(ADDRESS))).status_code == 200
        await _settle()
        assert lab.site.active == [ADDRESS], "barrier: the renewal is held open"
        assert (activity.busy_reasons(), activity.in_flight, activity.idle_seconds()) == ((), 0, 0)
        lab.clock.now += 100
        assert activity.idle_seconds() == 100
        lab.site.release()
        await _settle()
        assert lab.site.active == []
        lab.clock.now += 50
        assert (activity.busy_reasons(), activity.idle_seconds()) == ((), 150)

    lab.run(scenario())


# =============================================================================
# ICC-025 · THE TEST MODE, AND THE REAL ONE
# =============================================================================


def _no_fetcher(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Any use of the real fetcher is noted and fails."""
    used: list[str] = []

    def forbidden(*_args: Any, **_options: Any) -> Any:
        used.append("used")
        raise AssertionError("the test mode reached the fetcher")

    for name in ("__init__", "fetch"):
        monkeypatch.setattr(_module("fetch").IconFetcher, name, forbidden)
    return used


def _colour(body: bytes) -> Any:
    with Image.open(io.BytesIO(body)) as image:
        rgb = image.convert("RGB")
        return rgb.getpixel((rgb.width // 2, rgb.height // 2))


def test_the_test_mode_draws_its_icons(lab: Lab, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICC-025: no fetcher is even made. A colour per address, the same at every call."""
    used = _no_fetcher(monkeypatch)
    service = _module("service")

    async def scenario() -> None:
        source = await service.icon_source()
        assert isinstance(source, service.PlaceholderIcons)
        icons = {address: await _promptly(source.icon(address)) for address in (ADDRESS, OTHER, "http://third.example/x")}
        assert all(is_icon(icon) and icon.media_type == "image/png" and _module("image_type").image_type(icon.body) == "image/png" for icon in icons.values())
        assert len({_colour(icon.body) for icon in icons.values()}) == 3
        assert (await _promptly(service.PlaceholderIcons().icon(ADDRESS))).body == icons[ADDRESS].body
        for address in ("https://logo.invalid/x.png", "http://a.logo.INVALID:8080/", "https://user:pw@site.example/x", "ftp://site.example/x", "not an address", "//site.example/x"):
            entry = await _promptly(source.icon(address))
            assert is_failure(entry), address
            assert (entry.reason, entry.status) == ("http_status", 404), address
        assert is_icon(await _promptly(source.icon("https://invalid.example/invalid"))), "only a name that ends in .invalid"
        await service.shutdown_icons()

    lab.run(scenario())
    assert used == []


def test_in_test_mode_the_route_never_sends_away(instance: Instance, lab: Lab, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICC-025: with the real ``icon_source``."""
    used = _no_fetcher(monkeypatch)
    del instance.app.dependency_overrides[_module("service").icon_source]

    async def scenario() -> None:
        icon = await instance.get(_path(ADDRESS))
        assert (icon.status_code, icon.headers["content-type"]) == (200, "image/png")
        for headers in (IMAGE, {}, {"Accept": "text/html"}):
            _assert_missing(await instance.get(_path("https://logo.invalid/x.png"), headers))

    lab.run(scenario())
    assert used == []


def test_outside_the_test_mode_the_service_keeps_its_copies_in_the_cache_folder(lab: Lab, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """ICC-025: one service per process, in the instance's cache folder, outside its data. The shutdown ends its tasks and the
    resolver's threads, and is harmless when nothing was used."""
    service, guard = _module("service"), _module("guard")
    held = asyncio.Event()
    threads: list[threading.Thread] = []

    async def fake_fetch(_self: Any, url: str, *, etag: str | None = None, last_modified: str | None = None) -> Any:
        if url == OTHER:
            await held.wait()
        return fetched()

    def answer(_host: str, port: int, *_args: Any, **_options: Any) -> list[tuple]:
        threads.append(threading.current_thread())
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (PUBLIC, port))]

    monkeypatch.setattr(_module("fetch").IconFetcher, "fetch", fake_fetch)
    monkeypatch.setattr(socket, "getaddrinfo", answer)
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "0")
    data = get_data_dir()
    assert data.is_relative_to(tmp_path.resolve()), f"precondition: never the real data directory: {data}"

    async def scenario() -> None:
        await service.shutdown_icons()
        before = asyncio.all_tasks()
        source = await service.icon_source()
        assert isinstance(source, service.IconService)
        assert await service.icon_source() is source
        assert is_icon(await _promptly(source.icon(ADDRESS)))
        assert (cache_dir(data) / "icons" / lab.file(ADDRESS, ".img").name).read_bytes() == PNG
        await guard.resolve_host("site.example")
        waiting = asyncio.create_task(source.icon(OTHER))
        await _settle()
        result = service.shutdown_icons()
        assert inspect.isawaitable(result)
        await _promptly(result)
        await asyncio.wait([waiting], timeout=60)
        assert asyncio.all_tasks() - before == set()
        await service.shutdown_icons()

    lab.run(scenario())
    [thread] = threads
    thread.join(10)
    assert not thread.is_alive(), "a thread of the resolver outlived the shutdown"


# =============================================================================
# ICC-026 · THE REAL APP
# =============================================================================


def test_the_route_is_registered_and_out_of_the_openapi_schema() -> None:
    """ICC-026: nobody calls it by hand, so the generated client does not grow."""
    assert [(route.path, route.methods, route.include_in_schema) for route in _route_module().router.routes] == [("/icons/{token}", {"GET"}, False)]
    import backend.app.main as app_main  # noqa: PLC0415 — the real app is built when this test runs

    # An included router is a lazy object in app.routes: its full path is on the route FastAPI builds for it.
    served = {getattr(getattr(context, "starlette_route", None), "path", None) or context.path for context in iter_route_contexts(app_main.app.routes)}
    assert ROUTE_TEMPLATE in served, "api/v1/router.py does not include the icons' router"
    paths = get_openapi(title="real", version="0", routes=app_main.app.routes)["paths"]
    assert any(path.startswith(f"{API_PREFIX}/") for path in paths), "barrier: the schema lists the API"
    assert not [path for path in paths if path.startswith(f"{API_PREFIX}/icons")]
