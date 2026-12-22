"""
The icons' tests, their shared part (lots PV-I1 and PV-I2, Privacy): a virtual clock, fake sites, a fake resolver, tiny real
images. Used by ``test_icon_fetch.py``, ``test_icon_signing.py`` and ``test_icon_cache.py``; not a test file.

- ``run_virtual`` runs a coroutine on ``VirtualLoop``, whose clock jumps to the next timer when nothing is ready: a hang is an
  hour of virtual time, never a real wait, and a wait nobody can end is an error. A thread working for the loop
  (``asyncio.to_thread``) is waited for before the clock moves, so ``await asyncio.sleep(1)`` lets every ready task finish.
- ``own_instance`` gives a test a data directory and a cache folder of its own, and no configured instance key.
- ``Web`` is every site at once, under ``httpcore``; ``Names`` is the resolver; ``fetch`` runs one ``IconFetcher.fetch`` on them.
"""

import asyncio
import base64
import importlib
import itertools
import selectors
import ssl
import struct
import zlib
from collections.abc import Callable, Coroutine, Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

import httpcore
import pytest

from backend.app.config import get_data_dir

# =============================================================================
# THE CONTRACT, SPELLED OUT
# =============================================================================

PACKAGE = "backend.app.services.icons"
LIMIT = 512 * 1024
BUDGET = 5.0
HOST = "icons.example"
URL = f"https://{HOST}/a/b.png"
PUBLIC = "93.184.216.34"
PUBLIC_2 = "1.1.1.1"
PUBLIC_V6 = "2606:4700:4700::1111"


def _module(name: str) -> ModuleType:
    return importlib.import_module(f"{PACKAGE}.{name}")


# =============================================================================
# THE VIRTUAL CLOCK
# =============================================================================


class _JumpingSelector(selectors.DefaultSelector):
    """Instead of waiting for a timer, moves the loop's clock to it; waits for real only while a thread works for the loop."""

    loop: "VirtualLoop"

    def select(self, timeout: float | None = None) -> list:
        if timeout is not None and timeout <= 0:
            return super().select(0)
        if self.loop.threads:
            events = super().select(30)
            assert events, "a worker thread did not answer in 30 real seconds"
            return events
        if timeout is None:
            events = super().select(2)
            assert events, "deadlock: nothing is ready and no timer is set"
            return events
        self.loop.now += timeout
        return super().select(0)


class VirtualLoop(asyncio.SelectorEventLoop):
    """An event loop whose seconds cost nothing."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.threads = 0
        selector = _JumpingSelector()
        selector.loop = self
        super().__init__(selector)

    def time(self) -> float:
        return self.now

    def run_in_executor(self, executor: Any, func: Callable, *args: Any) -> asyncio.Future:
        future = super().run_in_executor(executor, func, *args)
        self.threads += 1
        future.add_done_callback(lambda _done: setattr(self, "threads", self.threads - 1))
        return future

    async def shutdown_default_executor(self, timeout: float | None = None) -> None:
        self.threads += 1
        try:
            await super().shutdown_default_executor(timeout)
        finally:
            self.threads -= 1


def run_virtual[T](coroutine: Coroutine[Any, Any, T]) -> T:
    with asyncio.Runner(loop_factory=VirtualLoop) as runner:
        return runner.run(coroutine)


# =============================================================================
# THE FAKE SITES
# =============================================================================

#: An hour: longer than anything the contract allows, and a timer, so the virtual clock can reach it.
HANG = 3600.0
STREAM_CEILING = 8 * 1024 * 1024
READ_CEILING = 20_000

#: One answer: the bytes of the response, a float being a pause in seconds. A function for the endless ones.
type Step = bytes | float
type Reply = Sequence[Step] | Callable[[], Iterable[Step]]


@dataclass(frozen=True)
class Request:
    address: str
    tls_name: str | None
    target: str
    headers: list[tuple[str, str]]

    def values(self, name: str) -> list[str]:
        return [value for key, value in self.headers if key == name]


async def _pause(seconds: float, timeout: float | None, error: type[Exception]) -> None:
    if timeout is not None and timeout < seconds:
        await asyncio.sleep(timeout)
        raise error("timed out")
    await asyncio.sleep(seconds)


class Web(httpcore.AsyncNetworkBackend):
    """Every site at once: the requests get the replies in order, the last one again and again."""

    def __init__(self, *replies: Reply, refuse: dict[str, Exception] | None = None, connect_delay: float = 0, tls_delay: float = 0, tls_error: Exception | None = None) -> None:
        self.replies, self.refuse = replies, refuse or {}
        self.connect_delay, self.tls_delay, self.tls_error = connect_delay, tls_delay, tls_error
        self.connects: list[tuple[str, int]] = []
        self.connect_times: list[float] = []
        self.requests: list[Request] = []
        self.served = 0
        self.reads = 0

    async def connect_tcp(self, host: str, port: int, timeout: float | None = None, local_address: str | None = None, socket_options: Any = None) -> httpcore.AsyncNetworkStream:
        self.connects.append((host, port))
        self.connect_times.append(asyncio.get_running_loop().time())
        await _pause(self.connect_delay, timeout, httpcore.ConnectTimeout)
        if host in self.refuse:
            raise self.refuse[host]
        return _Stream(self, host)

    def answer(self, request: Request) -> Iterator[Step]:
        self.requests.append(request)
        reply = self.replies[min(len(self.requests), len(self.replies)) - 1]
        return iter(reply() if callable(reply) else reply)


class _Stream(httpcore.AsyncNetworkStream):
    def __init__(self, web: Web, address: str) -> None:
        self.web, self.address = web, address
        self.tls_name: str | None = None
        self.incoming = b""
        self.outgoing = b""
        self.steps: Iterator[Step] = iter(())

    async def start_tls(self, ssl_context: ssl.SSLContext, server_hostname: str | None = None, timeout: float | None = None) -> httpcore.AsyncNetworkStream:
        await _pause(self.web.tls_delay, timeout, httpcore.ConnectTimeout)
        if self.web.tls_error:
            raise self.web.tls_error
        self.tls_name = server_hostname
        return self

    async def write(self, buffer: bytes, timeout: float | None = None) -> None:
        self.incoming += buffer
        while b"\r\n\r\n" in self.incoming:
            head, self.incoming = self.incoming.split(b"\r\n\r\n", 1)
            first, *lines = head.decode("latin-1").split("\r\n")
            headers = [(name.strip().lower(), value.strip()) for name, _, value in (line.partition(":") for line in lines)]
            self.steps = itertools.chain(self.steps, self.web.answer(Request(self.address, self.tls_name, first.split(" ")[1], headers)))

    async def read(self, max_bytes: int, timeout: float | None = None) -> bytes:
        self.web.reads += 1
        while not self.outgoing:
            step = next(self.steps, b"")
            if isinstance(step, float):
                await _pause(step, timeout, httpcore.ReadTimeout)
                continue
            if not step or self.web.served > STREAM_CEILING or self.web.reads > READ_CEILING:
                return b""
            self.outgoing = step
        chunk, self.outgoing = self.outgoing[:max_bytes], self.outgoing[max_bytes:]
        self.web.served += len(chunk)
        return chunk

    async def aclose(self) -> None:
        self.steps, self.outgoing = iter(()), b""

    def get_extra_info(self, info: str) -> Any:
        return None


class Names:
    """The resolver: the answers of a name in order, the last one again and again; ``PUBLIC`` for a name not listed."""

    def __init__(self, answers: dict[str, list[Sequence[str] | Exception]] | None = None, delay: float = 0) -> None:
        self.answers, self.delay = answers or {}, delay
        self.calls: list[str] = []

    async def __call__(self, host: str) -> Sequence[str]:
        self.calls.append(host)
        await asyncio.sleep(self.delay)
        answers = self.answers.get(host, [(PUBLIC,)])
        answer = answers[min(self.calls.count(host), len(answers)) - 1]
        if isinstance(answer, Exception):
            raise answer
        return answer


def response(status: int = 200, body: bytes = b"", *headers: tuple[str, str], length: bool = True) -> list[Step]:
    lines = [f"HTTP/1.1 {status} Whatever", *(f"{name}: {value}" for name, value in headers)]
    if length and status not in (204, 304):
        lines.append(f"Content-Length: {len(body)}")
    return ["\r\n".join([*lines, "", ""]).encode("latin-1") + body]


def redirect(location: str, status: int = 302, *headers: tuple[str, str]) -> list[Step]:
    return response(status, b"", ("Location", location), *headers)


@dataclass
class Run:
    result: Any
    seconds: float
    web: Web
    names: Names

    @property
    def failure(self) -> str:
        """The reason of the failure; anything else than a ``FetchFailed`` fails the test."""
        assert isinstance(self.result, _module("fetch").FetchFailed), f"not a failure: {self.result!r:.300}"
        return self.result.reason.value


def fetch(web: Web, names: Names | None = None, url: str = URL, **validators: str | None) -> Run:
    names = names or Names()

    async def scenario() -> Run:
        fetcher = _module("fetch").IconFetcher(resolve=names, network=web)
        start = asyncio.get_running_loop().time()
        result = await fetcher.fetch(url, **validators)
        return Run(result, asyncio.get_running_loop().time() - start, web, names)

    return run_virtual(scenario())


# =============================================================================
# THE IMAGES
# =============================================================================


def png(size: int | None = None) -> bytes:
    """A real 1x1 PNG, of exactly ``size`` bytes when given (the rest in a private chunk)."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    head = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\0\0"))
    end = chunk(b"IEND", b"")
    padding = b"" if size is None else chunk(b"prVt", bytes(size - len(head) - len(end) - 12))
    return head + padding + end


def ico(entries: int = 1, offset: int = 22) -> bytes:
    image = png()
    return struct.pack("<HHH", 0, 1, entries) + struct.pack("<BBBBHHII", 1, 1, 0, 0, 1, 32, len(image), offset) + image


PNG = png()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><path d="M0 0h1v1z"/></svg>'
IMAGES = {
    "image/png": PNG,
    "image/jpeg": base64.b64decode("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP" + "/" * 86 + "wAALCAABAAEBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAAA//EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8AN//Z"),
    "image/gif": base64.b64decode("R0lGODdhAQABAIEAAAAAAAAAAAAAAAAAACwAAAAAAQABAAAIBAABBAQAOw=="),
    "image/webp": base64.b64decode("UklGRhoAAABXRUJQVlA4TA4AAAAvAAAAAAcQEf0PRET/Aw=="),
    "image/x-icon": ico(),
    "image/svg+xml": SVG,
}


# =============================================================================
# AN INSTANCE OF ITS OWN (PV-I2)
# =============================================================================


def own_instance(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """An empty data directory of this test only, in test mode, with its cache folder beside it; the production one is under
    ``tmp_path`` too, so that a test may leave the test mode."""
    for name in ("LIBREFOLIO_INSTANCE_KEY", "LIBREFOLIO_INSTANCE_KEY_FILE", "LIBREFOLIO_FRAME_PROTECTION", "LIBREFOLIO_CSP_REPORT_ONLY", "LIBREFOLIO_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    folder = tmp_path / "data"
    folder.mkdir(mode=0o700)
    monkeypatch.setenv("LIBREFOLIO_CACHE_DIR", str(tmp_path / "cache-base"))
    monkeypatch.setenv("LIBREFOLIO_DATA_DIR", str(tmp_path / "production"))
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(folder))
    assert get_data_dir() == folder.resolve(), f"precondition: the data directory is this test's own, not {get_data_dir()}"
    return folder.resolve()
