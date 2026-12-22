"""
PV-I1 · the instance fetches the icons of outside sites itself (LibreFolio 1.5, Privacy): the guard that refuses private
addresses and the downloader. An icon's address comes from users and plugins, so every address is hostile input.

Under test, package ``backend/app/services/icons/`` (new):

- ``guard.py``: ``parse_icon_url`` (https, port 443, no user info, 2048 characters at most), ``is_public_address``,
  ``public_addresses`` (one resolution, every address public or ``RefusedAddress``);
- ``image_type.py``: ``image_type(body)``, the type read from the bytes only;
- ``fetch.py``: ``IconFetcher.fetch``: connects to the checked address, TLS and ``Host`` with the real name, redirects by
  hand (3 at most, every check again), 512 KB after gunzip, 5 seconds in all outside the wait for one of 4 slots,
  validators, one warning per failure with the reason and the site's name only.

The tests, with what each covers:

- ICF-001: ``is_public_address``: one address per reserved family refused, public ones accepted.
- ICF-002: ``parse_icon_url``: refusals, accepted forms, the length limit; private literals refused by ``fetch`` before any
  resolution; an address that is not even a name is an outcome, never an exception.
- ICF-003: ``public_addresses`` and names resolving to a private address, to nothing, or not at all; the system resolver
  runs outside the thread pools the rest of the app uses.
- ICF-004: rebinding: one resolution, the connection goes to the checked address; the next address when one refuses.
- ICF-005: real TLS on loopback: right name, another name, unknown authority, proxy variables ignored.
- ICF-006: redirects: every check again at each hop, 3 at most, no cookie, no reuse of a resolution or a connection.
- ICF-007: size: the exact limit, one byte more, endless bodies, gzip bombs, encodings never asked for. Statuses.
- ICF-008: time, on a virtual clock: every way of being slow ends at 5 seconds; a cancellation from outside propagates.
  On real sockets, the budget shortened: a site stuck in the handshake or after the request is left, its connection closed.
- ICF-009: the fifth fetch waits for a slot, and the wait is not taken from its 5 seconds.
- ICF-010: types: each accepted one, the refused ones, the SVG table, linear time on many comments.
- ICF-011: 304 and the validators.
- ICF-012: logs: no path, no query, no exception text; one line per failure.
- ICF-013: the constants and the ``User-Agent``.
- ICF-014: no switch to reach loopback: the constructor's parameters, no environment variable in the package.

How. No network, no server, no database. Every test runs on ``VirtualLoop``, whose clock jumps to the next timer when nothing
is ready (but ICF-005, the real sockets of ICF-008 and the system resolver, each bounded at 20 real seconds), with an in-memory network backend: a hang is an hour of virtual time, never a real wait, and a wait
nobody can end is an error. The code must therefore measure time with the event loop's clock (``asyncio.timeout``). A fake
stream stops after 8 MB or 20 000 reads, so an endless site cannot make a wrong implementation spin. The modules are imported
when a test runs, so the file collects before they exist.
"""

import ast
import asyncio
import base64
import contextlib
import datetime
import gzip
import importlib
import inspect
import itertools
import logging
import re
import selectors
import socket
import ssl
import struct
import threading
import time
import tracemalloc
import zlib
from collections.abc import Callable, Coroutine, Iterable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

import httpcore
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from structlog.testing import capture_logs

from backend.app.config import PROJECT_ROOT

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
# ICF-001 · 002 · 003 · THE GUARD
# =============================================================================

REFUSED_ADDRESSES = """
    127.0.0.1 10.0.0.1 172.16.0.1 192.168.1.1 169.254.169.254 100.64.0.1 0.0.0.0 192.0.0.9 192.0.2.1 192.88.99.1 198.18.0.1 198.51.100.1 203.0.113.1
    224.0.0.1 240.0.0.1 255.255.255.255 168.63.129.16 ::1 :: ::7f00:1 ::ffff:127.0.0.1 ::ffff:8.8.8.8 ::ffff:0:7f00:1 64:ff9b::7f00:1 64:ff9b::808:808
    64:ff9b:1::1 2002:7f00:1:: 2001:0:4136:e378:8000:63bf:3fff:fdd2 2001:20::1 2001:db8::1 3fff::1 fc00::1 fd00:ec2::254 fe80::1 fe80::1%eth0 fec0::1
    ff0e::1 4000::1 5f00::1 icons.example
""".split()


@pytest.mark.parametrize("address", [*REFUSED_ADDRESSES, ""])
def test_an_address_that_is_not_public_is_refused(address: str) -> None:
    """ICF-001."""
    assert _module("guard").is_public_address(address) is False


@pytest.mark.parametrize("address", [PUBLIC, PUBLIC_2, PUBLIC_V6])
def test_a_public_address_is_accepted(address: str) -> None:
    """ICF-001."""
    assert _module("guard").is_public_address(address) is True


REFUSED_URLS = [
    *("http://a.com/x", "ftp://a.com/x", "a.com/x", "//a.com/x", "https:a.com", "https:/a.com", "https:\\\\evil.com/", "https://", "https:///x", "https://:443/x", "https://./x", ""),
    *("https://user@a.com/", "https://user:pw@a.com/", "https://:pw@a.com/", "https://a.com\\@b.com/", "https://a.com@b.com/"),
    *("https://a.com:80/", "https://a.com:8443/", "https://a.com:0/", "https://a.com:65979/", "https://a.com:x/"),
    *("https://exa%6dple.com/", "https://%31.1.1.1/", f"https://[{PUBLIC_V6}%25eth0]/", f"https://[{PUBLIC_V6}%eth0]/", "https://[bad/"),
    *("https://exa mple.com/", "https://a.com /", "ht\ttps://a.com/", "https://a\n.com/", "https://a.com/x\r\nHost: b.com", "https://a.com/\0", "https://a.com/\x7f"),
    # Numbers only a lenient parser reads as an address; the public ones show that the form itself is refused.
    *("https://127.1/", "https://2130706433/", "https://0x7f.1/", "https://0177.0.0.1/", "https://16843009/", "https://0x1.1.1.1/", "https://01.1.1.1/", "https://1.1.257/"),
]


@pytest.mark.parametrize("url", REFUSED_URLS)
def test_an_address_out_of_the_accepted_form_is_refused(url: str) -> None:
    """ICF-002."""
    guard = _module("guard")
    assert issubclass(guard.RefusedAddress, ValueError)
    with pytest.raises(guard.RefusedAddress):
        guard.parse_icon_url(url)


@pytest.mark.parametrize(
    ("url", "host", "path"),
    [
        ("https://a.com/x.png?k=1&k=2", "a.com", b"/x.png?k=1&k=2"),
        ("https://a.com:443/x", "a.com", b"/x"),
        ("https://WWW.A.com./X", "www.a.com", b"/X"),
        ("https://bücher.example/é?q=ü", "xn--bcher-kva.example", b"/%c3%a9?q=%c3%bc"),
        ("https://a.com/a%2Fb", "a.com", b"/a%2Fb"),
        ("https://a.com/x#part", "a.com", b"/x"),
        (f"https://{PUBLIC}/x", PUBLIC, b"/x"),
        (f"https://[{PUBLIC_V6}]/x", PUBLIC_V6, b"/x"),
    ],
)
def test_an_accepted_address_gives_its_host_and_raw_path(url: str, host: str, path: bytes) -> None:
    """ICF-002: the case of a percent-encoding is free, everything else is exact."""
    target = _module("guard").parse_icon_url(url)
    assert target.host == host
    assert re.sub(rb"%..", lambda code: code[0].lower(), target.path) == re.sub(rb"%..", lambda code: code[0].lower(), path)
    assert isinstance(target.url, str)
    with pytest.raises(FrozenInstanceError):
        target.host = "b.com"


def test_an_address_may_hold_2048_characters_and_no_more() -> None:
    """ICF-002."""
    guard, start = _module("guard"), "https://a.com/"
    longest = start + "x" * (2048 - len(start))
    assert guard.parse_icon_url(longest).path == longest.removeprefix("https://a.com").encode()
    with pytest.raises(guard.RefusedAddress):
        guard.parse_icon_url(longest + "x")


@pytest.mark.parametrize("url", ["https://127.0.0.1/", "https://127.0.0.1./", "https://10.0.0.1/", "https://169.254.169.254/latest/meta-data/", "https://[::1]/", "https://[::ffff:8.8.8.8]/", "https://\uff11\uff12\uff17.0.0.1/", "http://icons.example/"])
def test_a_refused_address_is_an_outcome_without_a_resolution_or_a_connection(url: str) -> None:
    """ICF-002: the last literal is written in full-width digits, which a name's normalisation turns into 127.0.0.1."""
    run = fetch(Web(response(200, PNG)), url=url)
    assert (run.failure, run.web.connects, run.names.calls) == ("refused_address", [], [])


@pytest.mark.parametrize("url", ["https://a..example/", f"https://{'a' * 64}.example/", "https://xn--\udcff.example/", "https://[bad/", "https://\u2028/"])
def test_an_address_that_is_not_a_name_never_raises(url: str) -> None:
    """ICF-002."""
    run = fetch(Web(response(200, PNG)), url=url)
    assert run.failure
    assert not run.web.connects


def test_public_addresses_resolves_once_and_wants_every_address_public() -> None:
    """ICF-003."""
    guard = _module("guard")

    async def check(host: str, *answer: str) -> tuple[tuple[str, ...], list[str]]:
        names = Names({host: [answer]})
        return await guard.public_addresses(host, names), names.calls

    assert run_virtual(check("a.com", PUBLIC, PUBLIC_V6)) == ((PUBLIC, PUBLIC_V6), ["a.com"])
    assert run_virtual(check(PUBLIC)) == ((PUBLIC,), [])
    assert run_virtual(check(PUBLIC_V6)) == ((PUBLIC_V6,), [])
    for host, answer in (("a.com", (PUBLIC, "10.0.0.1")), ("a.com", ("::1", PUBLIC)), ("a.com", (PUBLIC, "not an address")), ("127.0.0.1", (PUBLIC,)), ("::1", (PUBLIC,))):
        with pytest.raises(guard.RefusedAddress):
            run_virtual(check(host, *answer))
    with pytest.raises(OSError):
        run_virtual(check("a.com"))


@pytest.mark.parametrize(("answer", "reason"), [((PUBLIC, "10.0.0.1"), "refused_address"), (("10.0.0.1", PUBLIC), "refused_address"), ((PUBLIC, PUBLIC_2, "::ffff:127.0.0.1"), "refused_address"), ((), "unreachable"), (socket.gaierror(-2, "Name or service not known"), "unreachable")])
def test_a_name_with_one_private_address_or_none_is_never_connected_to(answer: Any, reason: str) -> None:
    """ICF-003."""
    run = fetch(Web(response(200, PNG)), Names({HOST: [answer]}))
    assert (run.failure, run.web.connects) == (reason, [])


def test_the_system_resolver_runs_on_threads_of_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    """ICF-003: a name that hangs must not hold a thread of the rest of the app; each address comes once, in order."""
    asked: list[tuple[str, int, str]] = []

    def answer(host: str, port: int, *_args: Any, **_options: Any) -> list[tuple]:
        asked.append((host, port, threading.current_thread().name))
        return [(socket.AF_INET6, socket.SOCK_STREAM, 6, "", (PUBLIC_V6, port, 0, 0)), *[(socket.AF_INET, socket.SOCK_STREAM, 6, "", (PUBLIC, port))] * 2]

    async def scenario() -> Sequence[str]:
        asyncio.get_running_loop().set_default_executor(ThreadPoolExecutor(1, thread_name_prefix="loop-default"))
        return await asyncio.wait_for(_module("guard").resolve_host(HOST), 20)

    monkeypatch.setattr(socket, "getaddrinfo", answer)
    assert tuple(asyncio.run(scenario())) == (PUBLIC_V6, PUBLIC)
    [(host, port, thread)] = asked
    assert (host, port) == (HOST, 443)
    assert not thread.startswith(("loop-default", "AnyIO worker thread", threading.main_thread().name)), thread


# =============================================================================
# ICF-004 · 005 · THE CHECKED ADDRESS IS THE ONE CONNECTED TO
# =============================================================================


def test_the_connection_goes_to_the_checked_address_with_the_real_name() -> None:
    """ICF-004: a name that answers 127.0.0.1 the second time is asked once."""
    run = fetch(Web(response(200, PNG)), Names({HOST: [(PUBLIC,), ("127.0.0.1",)]}))
    assert run.result.body == PNG
    assert run.names.calls == [HOST]
    assert run.web.connects == [(PUBLIC, 443)]
    [request] = run.web.requests
    assert (request.tls_name, request.values("host"), request.target) == (HOST, [HOST], "/a/b.png")


def test_an_ipv6_literal_is_connected_to_and_named_in_brackets() -> None:
    """ICF-004: and an address without a path asks for ``/``."""
    run = fetch(Web(response(200, PNG)), url=f"https://[{PUBLIC_V6}]")
    assert run.result.body == PNG
    assert (run.web.connects, run.names.calls) == ([(PUBLIC_V6, 443)], [])
    assert (run.web.requests[0].values("host"), run.web.requests[0].target) == ([f"[{PUBLIC_V6}]"], "/")


@pytest.mark.parametrize("error", [httpcore.ConnectError("refused"), httpcore.ConnectTimeout("late")])
def test_the_next_checked_address_is_used_when_one_does_not_connect(error: Exception) -> None:
    """ICF-004: without asking the name again; with none left the site is unreachable."""
    names = {HOST: [(PUBLIC, PUBLIC_2), ("127.0.0.1",)]}
    run = fetch(Web(response(200, PNG), refuse={PUBLIC: error}), Names(names))
    assert run.result.body == PNG
    assert (run.web.connects, run.names.calls) == ([(PUBLIC, 443), (PUBLIC_2, 443)], [HOST])
    assert run.web.requests[0].tls_name == HOST
    run = fetch(Web(response(200, PNG), refuse={PUBLIC: error, PUBLIC_2: error}), Names(names))
    assert (run.failure, [host for host, _port in run.web.connects], run.names.calls) == ("unreachable", [PUBLIC, PUBLIC_2], [HOST])


@dataclass(frozen=True)
class Authority:
    """A test authority and the server context of a certificate it signed for ``HOST``."""

    pem: str
    server: ssl.SSLContext


@pytest.fixture(scope="module")
def authority(tmp_path_factory: pytest.TempPathFactory) -> Authority:
    now, day = datetime.datetime.now(datetime.UTC), datetime.timedelta(days=1)
    ca_key, leaf_key = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
    ca_name, leaf_name = (x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)]) for name in ("LibreFolio test authority", HOST))

    def builder(subject: x509.Name, key: ec.EllipticCurvePrivateKey) -> x509.CertificateBuilder:
        return x509.CertificateBuilder().subject_name(subject).issuer_name(ca_name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now - day).not_valid_after(now + day)

    usage = x509.KeyUsage(digital_signature=False, content_commitment=False, key_encipherment=False, data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True, encipher_only=False, decipher_only=False)
    ca = builder(ca_name, ca_key).add_extension(x509.BasicConstraints(True, None), True).add_extension(usage, True).add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), False).sign(ca_key, hashes.SHA256())
    leaf = builder(leaf_name, leaf_key).add_extension(x509.SubjectAlternativeName([x509.DNSName(HOST)]), False).add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), False).sign(ca_key, hashes.SHA256())
    pem = tmp_path_factory.mktemp("icon_tls") / "leaf.pem"
    pem.write_bytes(leaf.public_bytes(serialization.Encoding.PEM) + leaf_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(pem)
    return Authority(ca.public_bytes(serialization.Encoding.PEM).decode(), server)


class _Loopback(httpcore.AsyncNetworkBackend):
    """Records the address asked for and connects to the test's own server instead."""

    def __init__(self, port: int) -> None:
        self.port = port
        self.connects: list[tuple[str, int]] = []

    async def connect_tcp(self, host: str, port: int, timeout: float | None = None, local_address: str | None = None, socket_options: Any = None) -> httpcore.AsyncNetworkStream:
        self.connects.append((host, port))
        return await httpcore.AnyIOBackend().connect_tcp("127.0.0.1", self.port, timeout, local_address, socket_options)


def fetch_over_tls(authority: Authority, host: str, trusted: bool = True) -> tuple[Any, list[tuple[str, int]], int]:
    """The outcome, the addresses asked for, and how many requests the site read. Real sockets and clock, 20 seconds at most."""

    async def scenario() -> tuple[Any, list[tuple[str, int]], int]:
        heads: list[bytes] = []

        async def serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            with contextlib.suppress(OSError, EOFError):
                heads.append(await reader.readuntil(b"\r\n\r\n"))
                writer.write(response(200, PNG)[0])
                await writer.drain()
            writer.close()

        server = await asyncio.start_server(serve, "127.0.0.1", 0, ssl=authority.server)
        try:
            network = _Loopback(server.sockets[0].getsockname()[1])
            context = {"ssl_context": ssl.create_default_context(cadata=authority.pem)} if trusted else {}
            outcome = await _module("fetch").IconFetcher(resolve=Names(), network=network, **context).fetch(f"https://{host}/a.png")
            return outcome, network.connects, len(heads)
        finally:
            server.close()

    async def bounded() -> tuple[Any, list[tuple[str, int]], int]:
        return await asyncio.wait_for(scenario(), 20)

    return asyncio.run(bounded())


@pytest.mark.parametrize("proxied", [False, True], ids=["direct", "proxy-variables"])
def test_a_real_certificate_is_checked_against_the_name(authority: Authority, proxied: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICF-005: the connection asks for the address, the certificate answers for the name; no proxy ever counts."""
    for name in ("HTTPS_PROXY", "ALL_PROXY", "HTTP_PROXY", "NO_PROXY"):
        for variable in (name, name.lower()):
            monkeypatch.delenv(variable, raising=False)
            if proxied and name != "NO_PROXY":
                monkeypatch.setenv(variable, "http://127.0.0.1:9")
    outcome, connects, served = fetch_over_tls(authority, HOST)
    assert (getattr(outcome, "body", outcome), connects, served) == (PNG, [(PUBLIC, 443)], 1)


@pytest.mark.parametrize(("host", "trusted"), [("other.example", True), (HOST, False)], ids=["certificate-of-another-name", "unknown-authority"])
def test_a_certificate_that_does_not_hold_ends_the_fetch(authority: Authority, host: str, trusted: bool) -> None:
    """ICF-005: the site is reached and never gets a request."""
    outcome, connects, served = fetch_over_tls(authority, host, trusted)
    assert isinstance(outcome, _module("fetch").FetchFailed), outcome
    assert (outcome.reason.value, connects, served) == ("unreachable", [(PUBLIC, 443)], 0)


# =============================================================================
# ICF-006 · REDIRECTS
# =============================================================================


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_a_relative_redirect_is_followed_from_the_start(status: int) -> None:
    """ICF-006: the same name on the same address is resolved and connected to again, and gets no cookie."""
    run = fetch(Web(redirect("next.png?x=1", status, ("Set-Cookie", "id=1; Path=/")), response(200, PNG)))
    assert run.result.body == PNG
    assert [request.target for request in run.web.requests] == ["/a/b.png", "/a/next.png?x=1"]
    assert (run.names.calls, run.web.connects) == ([HOST] * 2, [(PUBLIC, 443)] * 2)
    assert run.web.requests[1].values("cookie") == []


def test_a_redirect_to_another_site_uses_its_name_and_address() -> None:
    """ICF-006."""
    run = fetch(Web(redirect("https://cdn.example/i.png"), response(200, PNG)), Names({"cdn.example": [(PUBLIC_2,)]}))
    assert run.result.body == PNG
    second = run.web.requests[1]
    assert (second.address, second.tls_name, second.values("host"), second.target) == (PUBLIC_2, "cdn.example", ["cdn.example"], "/i.png")


@pytest.mark.parametrize("location", ["https://inner.example/", "//inner.example/", "https://127.0.0.1/", "//127.0.0.1/x", "https://[::1]/", "http://icons.example/x", "https://icons.example:8443/", "https://user:pw@icons.example/", "https://[bad/", "file:///etc/passwd", "https://rebound.example/"])
def test_a_redirect_passes_every_check_again(location: str) -> None:
    """ICF-006."""
    names = Names({"inner.example": [("10.0.0.5",)], "rebound.example": [(PUBLIC, "::1")]})
    run = fetch(Web(redirect(location), response(200, PNG)), names)
    assert (run.failure, run.web.connects, len(run.web.requests)) == ("refused_address", [(PUBLIC, 443)], 1)


def test_a_name_that_turns_private_between_two_hops_is_refused() -> None:
    """ICF-006: the first hop's resolution is not kept."""
    run = fetch(Web(redirect("/next"), response(200, PNG)), Names({HOST: [(PUBLIC,), ("127.0.0.1",)]}))
    assert (run.failure, run.names.calls, run.web.connects) == ("refused_address", [HOST] * 2, [(PUBLIC, 443)])


def test_three_redirects_are_followed_and_the_fourth_is_an_error() -> None:
    """ICF-006: with the status of the fourth, whose target is never asked for."""
    hops = [redirect(f"/{status}", status) for status in (301, 302, 307, 308)]
    assert fetch(Web(*hops[:3], response(200, PNG))).result.body == PNG
    run = fetch(Web(*hops, response(200, PNG)))
    assert (run.failure, run.result.status, len(run.web.requests), len(run.web.connects)) == ("http_status", 308, 4, 4)


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_a_redirect_without_a_location_is_an_error(status: int) -> None:
    """ICF-006."""
    run = fetch(Web(response(status, PNG)))
    assert (run.failure, run.result.status, len(run.web.requests)) == ("http_status", status, 1)


# =============================================================================
# ICF-007 · STATUS, SIZE AND ENCODING
# =============================================================================


@pytest.mark.parametrize("status", [201, 203, 204, 206, 300, 304, 305, 403, 404, 500, 503])
def test_only_200_is_an_icon(status: int) -> None:
    """ICF-007: an image under another status, even with a ``Location``, is not the site's icon."""
    run = fetch(Web(response(status, b"" if status in (204, 304) else PNG, ("Location", "/next")), response(200, PNG)))
    assert (run.failure, run.result.status, len(run.web.requests)) == ("http_status", status, 1)


@pytest.mark.parametrize("answer", [[b"garbage\r\n\r\n"], [], [b"HTTP/1.1 200 OK\r\nContent-Length: 999\r\n\r\n" + PNG], [b"HTTP/1.1 200 OK\r\nContent-Length: x\r\n\r\n" + PNG], [b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\nzz\r\n"]])
def test_a_broken_answer_is_an_outcome(answer: list[Step]) -> None:
    """ICF-007."""
    assert fetch(Web(answer)).failure


@pytest.mark.parametrize("zipped", [False, True], ids=["plain", "gzip"])
@pytest.mark.parametrize("length", [True, False], ids=["declared", "undeclared"])
def test_the_limit_is_512_kilobytes_of_image(zipped: bool, length: bool) -> None:
    """ICF-007: counted after gunzip, whether or not the site declares a length."""

    def answer(body: bytes) -> list[Step]:
        return response(200, gzip.compress(body), ("Content-Encoding", "gzip"), length=length) if zipped else response(200, body, length=length)

    assert len(png(LIMIT)) == LIMIT
    assert fetch(Web(answer(png(LIMIT)))).result.body == png(LIMIT)
    assert fetch(Web(answer(png(LIMIT + 1)))).failure == "too_large"


def test_an_endless_body_is_left_at_the_limit() -> None:
    """ICF-007."""
    run = fetch(Web(lambda: itertools.chain(response(200, PNG, length=False), itertools.repeat(bytes(16 * 1024)))))
    assert run.failure == "too_large"
    assert run.web.served < 2 * LIMIT


def test_a_gzip_bomb_is_never_unpacked_in_memory() -> None:
    """ICF-007: 100 MB of zeros in about 100 KB."""
    packer = zlib.compressobj(9, zlib.DEFLATED, 31)
    bomb = packer.compress(PNG) + b"".join(packer.compress(bytes(1024 * 1024)) for _ in range(100)) + packer.flush()
    assert len(bomb) < LIMIT
    web = Web(response(200, bomb, ("Content-Encoding", "gzip")))
    _module("fetch")
    tracemalloc.start()
    try:
        run = fetch(web)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert run.failure == "too_large"
    assert peak < 8 * 1024 * 1024, f"{peak} bytes in memory"


GZIP_HEAD = b"\x1f\x8b\x08\x00\0\0\0\0\0\xff"
ENDLESS_GZIP = {"empty-blocks": (GZIP_HEAD, b"\0\0\0\xff\xff" * 3000), "empty-members": (b"", gzip.compress(b"") * 700), "endless-file-name": (b"\x1f\x8b\x08\x08\0\0\0\0\0\xff", b"a" * 15_000)}


@pytest.mark.parametrize("kind", list(ENDLESS_GZIP))
def test_an_endless_gzip_that_unpacks_to_nothing_ends(kind: str) -> None:
    """ICF-007: what is read is limited too, not only what comes out."""
    head, block = ENDLESS_GZIP[kind]
    run = fetch(Web(lambda: itertools.chain(response(200, head, ("Content-Encoding", "gzip"), length=False), itertools.repeat(block))))
    assert run.failure in {"too_large", "not_an_image"}
    assert run.web.served < 4 * LIMIT


@pytest.mark.parametrize(
    ("encoding", "body"),
    [("br", PNG), ("zstd", PNG), ("deflate", zlib.compress(PNG)), ("gzip, gzip", gzip.compress(gzip.compress(PNG))), ("gzip", gzip.compress(PNG)[:-4]), ("gzip", gzip.compress(PNG)[:30]), ("gzip", PNG)],
    ids=["br", "zstd", "deflate", "gzip-twice", "gzip-without-its-end", "half-a-gzip", "not-gzip"],
)
def test_an_encoding_that_does_not_open_is_not_an_image(encoding: str, body: bytes) -> None:
    """ICF-007."""
    assert fetch(Web(response(200, body, ("Content-Encoding", encoding)))).failure == "not_an_image"


def test_a_gzip_answer_is_opened_and_only_gzip_is_asked_for() -> None:
    """ICF-007."""
    run = fetch(Web(response(200, gzip.compress(SVG), ("Content-Encoding", "gzip"))))
    assert (run.result.body, run.result.media_type) == (SVG, "image/svg+xml")
    assert run.web.requests[0].values("accept-encoding") == ["gzip"]


# =============================================================================
# ICF-008 · 009 · TIME AND SLOTS
# =============================================================================


def _drip(*steps: Step) -> Iterator[Step]:
    """The bytes given, one per second, then zeros for ever."""
    for value in itertools.chain(b"".join(steps), itertools.repeat(0)):
        yield 1.0
        yield bytes([value])


SLOW_SITES: dict[str, Callable[[], tuple[Web, Names]]] = {
    "resolver-hangs": lambda: (Web(response(200, PNG)), Names(delay=HANG)),
    "connection-hangs": lambda: (Web(response(200, PNG), connect_delay=HANG), Names()),
    "tls-hangs": lambda: (Web(response(200, PNG), tls_delay=HANG), Names()),
    "never-answers": lambda: (Web([HANG]), Names()),
    "drips-its-headers": lambda: (Web(lambda: _drip(*response(200, PNG))), Names()),
    "drips-its-body": lambda: (Web(lambda: itertools.chain(response(200, PNG, length=False), _drip())), Names()),
    "four-hops-of-two-seconds": lambda: (Web(*([2.0, *redirect(f"/{hop}")] for hop in range(3)), [2.0, *response(200, PNG)]), Names()),
    "slow-name-connection-and-answer": lambda: (Web([2.0, *response(200, PNG)], connect_delay=2.0), Names(delay=2.0)),
}


@pytest.mark.parametrize("kind", list(SLOW_SITES))
def test_five_seconds_cover_the_whole_fetch(kind: str) -> None:
    """ICF-008: no step has five seconds of its own."""
    run = fetch(*SLOW_SITES[kind]())
    assert run.failure == "unreachable"
    assert run.seconds == pytest.approx(BUDGET, abs=1e-6)


@pytest.mark.parametrize("answers_tls", [False, True], ids=["handshake-never-answered", "request-never-answered"])
def test_a_site_stuck_on_a_real_socket_is_left_and_its_connection_closed(answers_tls: bool, authority: Authority, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICF-008: the same budget with real TCP and TLS, shortened to 0.3 seconds; the site sees the end of the connection."""
    module = _module("fetch")
    monkeypatch.setattr(module, "FETCH_TIMEOUT_SECONDS", 0.3)

    async def scenario() -> tuple[Any, float, bytes]:
        received, closed = bytearray(), asyncio.Event()

        async def serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            with contextlib.suppress(OSError):  # a reset is an end too
                while piece := await reader.read(65536):
                    received.extend(piece)
            closed.set()
            writer.close()

        server = await asyncio.start_server(serve, "127.0.0.1", 0, ssl=authority.server if answers_tls else None)
        try:
            network = _Loopback(server.sockets[0].getsockname()[1])
            fetcher = module.IconFetcher(resolve=Names(), network=network, ssl_context=ssl.create_default_context(cadata=authority.pem))
            start = time.monotonic()
            outcome = await fetcher.fetch(URL)
            seconds = time.monotonic() - start
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(closed.wait(), 5)
            assert closed.is_set(), f"{outcome} after {seconds:.2f} s, and 5 seconds later the connection is still open"
            return outcome, seconds, bytes(received)
        finally:
            server.close()

    async def bounded() -> tuple[Any, float, bytes]:
        return await asyncio.wait_for(scenario(), 20)

    outcome, seconds, received = asyncio.run(bounded())
    assert isinstance(outcome, module.FetchFailed), outcome
    assert outcome.reason.value == "unreachable"
    assert 0.25 < seconds < 2
    # Barrier: the site was stuck where the case says, a TLS record of type «handshake» or the whole request.
    assert received.startswith(b"GET /a/b.png " if answers_tls else b"\x16\x03"), received[:40]


def test_a_fetch_that_ends_just_in_time_is_an_icon() -> None:
    """ICF-008: the limit is five seconds, not less."""
    run = fetch(Web([1.6, *response(200, PNG)], connect_delay=1.6), Names(delay=1.6))
    assert run.result.body == PNG
    assert run.seconds == pytest.approx(4.8, abs=1e-6)


def test_a_cancellation_from_outside_propagates_and_frees_the_slots() -> None:
    """ICF-008: it is not a result, and the next fetch starts at once."""

    async def scenario() -> None:
        web = Web(*[[HANG]] * 4, response(200, PNG))
        fetcher = _module("fetch").IconFetcher(resolve=Names(), network=web)
        tasks = [asyncio.create_task(fetcher.fetch(URL)) for _ in range(4)]
        await asyncio.sleep(1)
        assert len(web.requests) == 4
        cancelled_at = asyncio.get_running_loop().time()
        for task in tasks:
            task.cancel()
        outcomes = await asyncio.gather(*tasks, return_exceptions=True)
        assert [type(outcome) for outcome in outcomes] == [asyncio.CancelledError] * 4
        assert (await fetcher.fetch(URL)).body == PNG
        assert asyncio.get_running_loop().time() == pytest.approx(cancelled_at, abs=1e-6)

    run_virtual(scenario())


def test_the_fifth_fetch_waits_for_a_slot_outside_its_five_seconds() -> None:
    """ICF-009: four fetches of 4 seconds, then the fifth, which ends well at 8."""

    async def scenario() -> None:
        web = Web([4.0, *response(200, PNG)])
        fetcher = _module("fetch").IconFetcher(resolve=Names(), network=web)
        start = asyncio.get_running_loop().time()
        outcomes = await asyncio.gather(*(fetcher.fetch(f"https://site{number}.example/i.png") for number in range(5)))
        assert [getattr(outcome, "body", outcome) for outcome in outcomes] == [PNG] * 5
        assert [moment - start for moment in web.connect_times] == pytest.approx([0, 0, 0, 0, 4], abs=1e-6)
        assert asyncio.get_running_loop().time() - start == pytest.approx(8, abs=1e-6)

    run_virtual(scenario())


# =============================================================================
# ICF-010 · THE TYPE
# =============================================================================

HTML = b"<!DOCTYPE html><html><body>not found</body></html>"


@pytest.mark.parametrize("media_type", list(IMAGES))
def test_each_type_is_read_from_the_bytes(media_type: str) -> None:
    """ICF-010: whatever the site declares."""
    body = IMAGES[media_type]
    assert _module("image_type").image_type(body) == media_type
    for headers in ((), (("Content-Type", "text/html"),)):
        run = fetch(Web(response(200, body, *headers)))
        assert (run.result.body, run.result.media_type) == (body, media_type)


@pytest.mark.parametrize("body", [HTML, b"", b"{}", b"%PDF-1.7", b"RIFF\x04\0\0\0WAVEfmt ", ico(entries=0), ico(offset=10_000)], ids=["html", "empty", "json", "pdf", "riff-sound", "ico-without-images", "ico-image-outside"])
def test_what_is_not_an_image_is_refused_whatever_it_declares(body: bytes) -> None:
    """ICF-010."""
    assert _module("image_type").image_type(body) is None
    assert fetch(Web(response(200, body, ("Content-Type", "image/png")))).failure == "not_an_image"


ACCEPTED_SVG = {
    "bare": SVG,
    "bom": b"\xef\xbb\xbf" + SVG,
    "declaration": b'<?xml version="1.0"?>\n' + SVG,
    "utf-8": b"<?xml version='1.0' encoding='utf-8' standalone='no'?>" + SVG,
    "UTF-8-after-bom": b'\xef\xbb\xbf<?xml version="1.0" encoding="UTF-8"?>' + SVG,
    "ascii": b'<?xml version="1.0" encoding="US-ASCII"?>' + SVG,
    "comments": b'<?xml version="1.0"?>\n<!-- made by <html> -->\n<!-- twice -->\n' + SVG,
    "non-ascii-text": "<svg><title>è 图</title></svg>".encode(),
}
REFUSED_SVG = {
    "doctype": b'<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">' + SVG,
    "doctype-lower-case": b'<?xml version="1.0"?><!doctype svg>' + SVG,
    "doctype-after": SVG + b"<!DocType svg>",
    "entity": b'<svg><!ENTITY x "y"></svg>',
    "entity-lower-case": b'<svg><!entity x "y"></svg>',
    "utf-16": SVG.decode().encode("utf-16"),
    "utf-16-le-without-bom": SVG.decode().encode("utf-16-le"),
    "utf-16-be-without-bom": SVG.decode().encode("utf-16-be"),
    "declared-latin-1": b'<?xml version="1.0" encoding="ISO-8859-1"?>' + SVG,
    "declared-utf-7": b"<?xml version='1.0' encoding='UTF-7'?>" + SVG,
    "declared-utf-16": b'<?xml version="1.0" encoding="UTF-16"?>' + SVG,
    "not-utf-8": b"<svg><title>\xe9</title></svg>",
    "html-root": b"<html>" + SVG + b"</html>",
    "longer-root-name": b"<svgx></svgx>",
    "html-after-comment": b"<!-- <svg> --><html></html>",
    "stylesheet": b'<?xml version="1.0"?><?xml-stylesheet href="x.css"?>' + SVG,
    "php": b"<?php echo 1 ?>" + SVG,
    "text-before": b"hello " + SVG,
    "open-comment": b"<!-- " + SVG,
}


@pytest.mark.parametrize("kind", list(ACCEPTED_SVG))
def test_a_plain_svg_is_accepted(kind: str) -> None:
    """ICF-010."""
    assert _module("image_type").image_type(ACCEPTED_SVG[kind]) == "image/svg+xml"


@pytest.mark.parametrize("kind", list(REFUSED_SVG))
def test_an_svg_that_could_be_read_two_ways_is_refused(kind: str) -> None:
    """ICF-010."""
    assert _module("image_type").image_type(REFUSED_SVG[kind]) is None


@pytest.mark.parametrize(("piece", "end", "expected"), [(b"<!---->", SVG, "image/svg+xml"), (b"<!---->", b"", None), (b"<!--", b"", None), (b"<!--->", b"", None), (b" ", b"", None)], ids=["svg-after", "nothing-after", "never-closed", "badly-closed", "spaces"])
def test_the_svg_check_takes_linear_time(piece: bytes, end: bytes, expected: str | None) -> None:
    """ICF-010: four times the body costs about four times the work, not sixteen; a quarter of a second is never too much."""
    image_type = _module("image_type").image_type

    def cost(size: int) -> float:
        body = piece * ((size - len(end)) // len(piece)) + end
        spent = []
        for _ in range(3):
            start = time.thread_time()
            assert image_type(body) == expected
            spent.append(time.thread_time() - start)
            assert spent[-1] < 5
        return min(spent)

    assert cost(LIMIT) < max(10 * cost(LIMIT // 4), 0.25)


# =============================================================================
# ICF-011 · VALIDATORS
# =============================================================================

ETAG, DATE = 'W/"abc"', "Mon, 21 Dec 2026 10:00:00 GMT"


@pytest.mark.parametrize(("validators", "sent"), [({"etag": ETAG}, ([ETAG], [])), ({"last_modified": DATE}, ([], [DATE])), ({"etag": ETAG, "last_modified": DATE}, ([ETAG], [DATE]))])
def test_a_304_after_a_validator_is_not_modified(validators: dict[str, str], sent: tuple[list[str], list[str]]) -> None:
    """ICF-011: the validators travel as they were received, and a 200 still gives the icon."""
    run = fetch(Web(response(304)), **validators)
    assert run.result == _module("fetch").NotModified()
    assert (run.web.requests[0].values("if-none-match"), run.web.requests[0].values("if-modified-since")) == sent
    assert fetch(Web(response(200, PNG)), **validators).result.body == PNG


def test_without_a_validator_none_is_sent() -> None:
    """ICF-011: a 304 is then an error (ICF-007)."""
    request = fetch(Web(response(200, PNG))).web.requests[0]
    assert request.values("if-none-match") + request.values("if-modified-since") == []


@pytest.mark.parametrize("name", ["etag", "last_modified"])
@pytest.mark.parametrize("value", ['"a"\r\nX-Evil: 1', '"a"\nX-Evil: 1', '"a"\r', "x" * 257], ids=["crlf", "lf", "cr", "257-characters"])
def test_a_validator_out_of_form_is_never_sent(name: str, value: str) -> None:
    """ICF-011: the request leaves without it, so a 304 is an error."""
    run = fetch(Web(response(304)), **{name: value})
    assert (run.failure, run.result.status) == ("http_status", 304)
    [request] = run.web.requests
    assert not {"if-none-match", "if-modified-since", "x-evil"} & {key for key, _value in request.headers}


def test_validators_are_returned_up_to_256_characters() -> None:
    """ICF-011: and so sent; bytes that are not ASCII on either side never raise."""
    icon = _module("fetch").FetchedIcon
    assert fetch(Web(response(200, PNG, ("ETag", ETAG), ("Last-Modified", DATE)))).result == icon(body=PNG, media_type="image/png", etag=ETAG, last_modified=DATE)
    assert fetch(Web(response(200, PNG))).result == icon(body=PNG, media_type="image/png", etag=None, last_modified=None)
    longest = "x" * 256
    assert fetch(Web(response(200, PNG, ("ETag", longest), ("Last-Modified", longest)))).result == icon(PNG, "image/png", longest, longest)
    assert fetch(Web(response(200, PNG, ("ETag", longest + "x"), ("Last-Modified", longest + "x")))).result == icon(PNG, "image/png", None, None)
    assert fetch(Web(response(304)), etag=longest).web.requests[0].values("if-none-match") == [longest]
    assert fetch(Web(response(200, PNG, ("ETag", '"\xe9"')))).result.body == PNG
    assert fetch(Web(response(200, PNG)), etag='"\u20ac"').result.body == PNG


# =============================================================================
# ICF-012 · THE LOGS
# =============================================================================

CANARY = "zqcanary77x"
CANARY_URL = f"https://{HOST}/{CANARY}/b.png?key={CANARY}"
NOISY = f"cannot reach /{CANARY}"
PRIVATE_NAMES = {"inner.example": [("10.0.0.5",)]}


@dataclass(frozen=True)
class Failure:
    reason: str
    web: Callable[[], Web]
    names: Callable[[], Names] = Names
    url: str = CANARY_URL
    hosts: tuple[str, ...] = (HOST,)


FAILURES = {
    "http-status": Failure("http_status", lambda: Web(response(404))),
    "not-an-image": Failure("not_an_image", lambda: Web(response(200, f"<html>{CANARY}</html>".encode()))),
    "too-large": Failure("too_large", lambda: Web(response(200, png(LIMIT + 1)))),
    "timeout": Failure("unreachable", lambda: Web([HANG])),
    "connection-error": Failure("unreachable", lambda: Web([], refuse={PUBLIC: httpcore.ConnectError(NOISY)})),
    "tls-error": Failure("unreachable", lambda: Web([], tls_error=httpcore.ConnectError(NOISY))),
    "broken-answer": Failure("unreachable", lambda: Web([f"{CANARY}\r\n\r\n".encode()])),
    "resolver-error": Failure("unreachable", lambda: Web([]), lambda: Names({HOST: [socket.gaierror(-2, NOISY)]})),
    "private-name": Failure("refused_address", lambda: Web([]), lambda: Names({HOST: [("10.0.0.5",)]})),
    "redirect-to-a-private-name": Failure("refused_address", lambda: Web(redirect(f"https://inner.example/{CANARY}?k={CANARY}")), lambda: Names(PRIVATE_NAMES), hosts=(HOST, "inner.example")),
    "redirect-to-http": Failure("refused_address", lambda: Web(redirect(f"http://{HOST}/{CANARY}"))),
    "too-many-redirects": Failure("http_status", lambda: Web(redirect(f"/{CANARY}?k={CANARY}"))),
    # The address itself does not parse: there may be no name to give.
    "refused-user-info": Failure("refused_address", lambda: Web([]), url=f"https://{CANARY}:{CANARY}@{HOST}/", hosts=("",)),
    "refused-http": Failure("refused_address", lambda: Web([]), url=f"http://{HOST}/{CANARY}", hosts=("",)),
}


@pytest.mark.parametrize("kind", list(FAILURES))
def test_a_failure_is_one_warning_with_the_reason_and_the_name_only(kind: str, caplog: pytest.LogCaptureFixture) -> None:
    """ICF-012: read as structlog events, then as the stdlib records of every logger."""
    case = FAILURES[kind]
    with capture_logs() as events:
        assert fetch(case.web(), case.names(), case.url).failure == case.reason
    assert CANARY not in repr(events)
    assert not any(event.get("exc_info") for event in events), "production would render the exception"
    [line] = [event for event in events if event["log_level"] not in ("trace", "debug", "info")]
    assert line["log_level"] == "warning"
    assert case.reason in repr(line)
    assert any(host in repr(line) for host in case.hosts)

    caplog.clear()
    caplog.set_level(logging.WARNING)
    caplog.set_level(logging.DEBUG, logger=PACKAGE)
    fetch(case.web(), case.names(), case.url)
    assert CANARY not in " ".join(record.getMessage() for record in caplog.records)
    assert not any(record.exc_info for record in caplog.records)
    [record] = [record for record in caplog.records if record.levelno >= logging.WARNING]
    assert record.name.startswith(PACKAGE)
    assert case.reason in record.getMessage()


def test_a_fetch_that_goes_well_warns_of_nothing_and_names_no_path(caplog: pytest.LogCaptureFixture) -> None:
    """ICF-012: at debug level too."""
    caplog.set_level(logging.WARNING)
    caplog.set_level(logging.DEBUG, logger=PACKAGE)
    for web in (lambda: Web(redirect(f"/{CANARY}"), response(200, PNG)), lambda: Web(response(304))):
        with capture_logs() as events:
            assert not isinstance(fetch(web(), url=CANARY_URL, etag=ETAG).result, _module("fetch").FetchFailed)
        fetch(web(), url=CANARY_URL, etag=ETAG)
        assert CANARY not in repr(events) + " ".join(record.getMessage() for record in caplog.records)
        assert not [event for event in events if event["log_level"] in ("warning", "error", "critical")]
        assert not [record for record in caplog.records if record.levelno >= logging.WARNING]


# =============================================================================
# ICF-013 · 014 · CONSTANTS, AND NO WAY AROUND THE GUARD
# =============================================================================


def test_the_limits_and_the_names_of_the_failures() -> None:
    """ICF-013."""
    module = _module("fetch")
    assert (module.MAX_ICON_BYTES, module.FETCH_TIMEOUT_SECONDS, module.MAX_REDIRECTS, module.MAX_PARALLEL_FETCHES) == (LIMIT, BUDGET, 3, 4)
    assert {failure.value for failure in module.IconFailure} == {"refused_address", "unreachable", "http_status", "too_large", "not_an_image"}
    assert module.FetchFailed(module.IconFailure("unreachable")).status is None


def test_the_user_agent_is_the_same_for_everyone() -> None:
    """ICF-013: it is sent at every hop, and tells neither who runs the instance nor its version."""
    agent = _module("fetch").USER_AGENT
    run = fetch(Web(redirect("/next"), response(200, PNG)))
    assert [request.values("user-agent") for request in run.web.requests] == [[agent]] * 2
    assert agent.strip()
    assert "@" not in agent
    assert set(re.findall(r"\d[\d.]*", agent)) <= {"5.0"}


def test_there_is_no_switch_to_reach_a_private_address() -> None:
    """ICF-014: the constructor takes the three contract parameters, and no module of the package reads the environment."""
    signature = inspect.signature(_module("fetch").IconFetcher)
    assert list(signature.parameters) == ["resolve", "network", "ssl_context"]
    assert {parameter.kind for parameter in signature.parameters.values()} == {inspect.Parameter.KEYWORD_ONLY}
    assert signature.parameters["resolve"].default is _module("guard").resolve_host

    sources = sorted((PROJECT_ROOT / Path(*PACKAGE.split("."))).glob("**/*.py"))
    assert {"guard.py", "image_type.py", "fetch.py"} <= {source.name for source in sources}
    for source in sources:
        names = {getattr(node, field) for node in ast.walk(ast.parse(source.read_text("utf-8"))) for field in ("id", "attr", "name") if isinstance(getattr(node, field, None), str)}
        assert not names & {"environ", "environb", "getenv", "getenvb"}, source.name
