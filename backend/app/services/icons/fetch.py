"""Fetch one icon from the site that publishes it (lot PV-I1), giving nobody a way into the host's network.

``IconFetcher.fetch(url)`` answers the image's bytes, ``NotModified``, or a ``FetchFailed`` with a closed reason: a site
never makes it raise. What holds, whatever the address and whatever the site answers:

- the address passes ``guard.py``, and the connection goes to an IP checked there: the name is resolved once per request.
  The request keeps the real name, in ``Host`` and in the check of the certificate;
- redirects are followed by hand, at most ``MAX_REDIRECTS``, each through the same checks and on a connection of its own,
  without cookies;
- ``FETCH_TIMEOUT_SECONDS`` covers the name, the connection, the redirects and the body together: a site that sends one
  byte a second ends there too. Waiting for one of the ``MAX_PARALLEL_FETCHES`` places does not count;
- the body stops at ``MAX_ICON_BYTES``, counted while it is decompressed, never after;
- the type is read from the bytes (``image_type.py``), never from the site's ``Content-Type``.

``httpcore``, the library ``httpx`` connects with, is used directly: it lets the caller choose the address of the
connection without rewriting the URL, and it reads no proxy from the environment. The log gets the reason, the site's name
and the class of the error, never the address nor the error's text, which may hold it.
"""

from __future__ import annotations

import asyncio
import ssl
import zlib
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from typing import Any

import httpcore
import httpx

from backend.app.logging_config import get_logger
from backend.app.services.icons.guard import HTTPS_PORT, IconTarget, RefusedAddress, Resolver, parse_icon_url, public_addresses, resolve_host
from backend.app.services.icons.image_type import image_type

logger = get_logger(__name__)

#: The largest icon, once decompressed.
MAX_ICON_BYTES = 512 * 1024
#: The largest body on the wire: an image gzip cannot shrink grows by a few bytes, and a stream that never gives any output ends here.
_MAX_WIRE_BYTES = MAX_ICON_BYTES + 1024
#: The time of a whole fetch, redirects included.
FETCH_TIMEOUT_SECONDS = 5.0
MAX_REDIRECTS = 3
MAX_PARALLEL_FETCHES = 4
#: Says what asks, never who: no version, address or name of the instance.
USER_AGENT = "Mozilla/5.0 (compatible; LibreFolio)"

_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
#: A longer ``ETag`` or ``Last-Modified`` is neither kept nor sent.
_MAX_VALIDATOR_LENGTH = 256


class IconFailure(StrEnum):
    """Why an icon could not be fetched: the only reasons there are."""

    REFUSED_ADDRESS = "refused_address"
    UNREACHABLE = "unreachable"
    HTTP_STATUS = "http_status"
    TOO_LARGE = "too_large"
    NOT_AN_IMAGE = "not_an_image"


@dataclass(frozen=True)
class FetchedIcon:
    """An icon: its bytes, the type read from them, and what the site gives to ask later whether it changed."""

    body: bytes
    media_type: str
    etag: str | None = None
    last_modified: str | None = None


@dataclass(frozen=True)
class NotModified:
    """The site says the copy the caller has is still the current one."""


@dataclass(frozen=True)
class FetchFailed:
    """No icon: the reason, with the site's status when that is the reason.

    ``name_unresolved``: it ended while the site's name was being resolved, so the site itself was never asked.
    """

    reason: IconFailure
    status: int | None = None
    name_unresolved: bool = False


FetchResult = FetchedIcon | NotModified | FetchFailed


class _NoIcon(Exception):
    """Ends a fetch with a reason; carries no address."""

    def __init__(self, reason: IconFailure, status: int | None = None) -> None:
        super().__init__(reason.value)
        self.reason = reason
        self.status = status


class _CheckedAddresses(httpcore.AsyncNetworkBackend):
    """Connects to the addresses the guard checked, in order, whatever host it is asked for: no name is resolved here.

    Used as a context: the connection it opened is closed at the end, however the fetch ends. ``httpcore`` leaves it open
    when the fetch is cancelled during the TLS handshake, so a site that never ends one would keep a socket per fetch.
    """

    def __init__(self, network: httpcore.AsyncNetworkBackend, addresses: tuple[str, ...]) -> None:
        self._network = network
        self._addresses = addresses
        self._opened: list[httpcore.AsyncNetworkStream] = []

    async def __aenter__(self) -> _CheckedAddresses:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        for stream in self._opened:
            await stream.aclose()

    async def connect_tcp(self, host: str, port: int, timeout: float | None = None, local_address: str | None = None, socket_options: Iterable[Any] | None = None) -> httpcore.AsyncNetworkStream:
        failure: Exception | None = None
        for address in self._addresses:
            try:
                stream = await self._network.connect_tcp(address, port, timeout=timeout, local_address=local_address, socket_options=socket_options)
            except (httpcore.ConnectError, httpcore.ConnectTimeout, OSError) as exc:
                failure = exc
            else:
                self._opened.append(stream)
                return stream
        raise httpcore.ConnectError("no address of the site answers") from failure


@cache
def _public_authorities() -> ssl.SSLContext:
    """The usual certificate authorities, read once; no certificate of the environment."""
    return httpx.create_ssl_context(trust_env=False)


class IconFetcher:
    """Fetches icons, ``MAX_PARALLEL_FETCHES`` at a time. One per process, used from one event loop.

    ``resolve``, ``network`` and ``ssl_context`` stand for the system's resolver, its connections and the public
    certificate authorities; the checks are the same whatever they are.
    """

    def __init__(self, *, resolve: Resolver = resolve_host, network: httpcore.AsyncNetworkBackend | None = None, ssl_context: ssl.SSLContext | None = None) -> None:
        self._resolve = resolve
        self._network = network if network is not None else httpcore.AnyIOBackend()
        self._ssl_context = ssl_context
        self._places = asyncio.Semaphore(MAX_PARALLEL_FETCHES)

    async def fetch(self, url: str, *, etag: str | None = None, last_modified: str | None = None) -> FetchResult:
        """The icon at ``url``. With ``etag`` or ``last_modified`` of a copy, ``NotModified`` when the site says it still holds."""
        validators = _conditional_headers(etag, last_modified)
        site = _Site()
        async with self._places:
            try:
                async with asyncio.timeout(FETCH_TIMEOUT_SECONDS):
                    return await self._follow(url, validators, site)
            except _NoIcon as exc:
                return _failed(site, exc.reason, status=exc.status)
            except RefusedAddress:
                return _failed(site, IconFailure.REFUSED_ADDRESS)
            except (OSError, httpcore.NetworkError, httpcore.TimeoutException, httpcore.ProtocolError) as exc:
                # TimeoutError and the resolver's errors are OSError
                return _failed(site, IconFailure.UNREACHABLE, error=type(exc).__name__)

    async def _follow(self, url: str, validators: list[tuple[bytes, bytes]], site: _Site) -> FetchedIcon | NotModified:
        """Ask ``url``, then where it sends, checking every address; ``site`` names the last one whose address could be read."""
        redirects = 0
        while True:
            target = parse_icon_url(url)
            site.name = target.host
            answer = await self._ask(target, validators, site)
            if not isinstance(answer, _Redirect):
                return answer
            redirects += 1
            if redirects > MAX_REDIRECTS:
                raise _NoIcon(IconFailure.HTTP_STATUS, answer.status)
            url = answer.url

    async def _ask(self, target: IconTarget, validators: list[tuple[bytes, bytes]], site: _Site) -> FetchedIcon | NotModified | _Redirect:
        """One request, on a connection of its own to an address checked for this very name."""
        site.resolving = True
        addresses = await public_addresses(target.host, self._resolve)
        site.resolving = False
        url = httpcore.URL(scheme=b"https", host=target.host.encode("ascii"), port=HTTPS_PORT, target=target.path)
        host = f"[{target.host}]" if ":" in target.host else target.host
        headers = [
            (b"Host", host.encode("ascii")),
            (b"User-Agent", USER_AGENT.encode("ascii")),
            (b"Accept", b"image/svg+xml,image/png,image/webp,image/*;q=0.8"),
            (b"Accept-Encoding", b"gzip"),
            (b"Connection", b"close"),
            *validators,
        ]
        ssl_context = self._ssl_context if self._ssl_context is not None else await asyncio.to_thread(_public_authorities)
        async with (
            _CheckedAddresses(self._network, addresses) as network,
            httpcore.AsyncConnectionPool(ssl_context=ssl_context, network_backend=network) as connection,
            connection.stream("GET", url, headers=headers) as response,
        ):
            return await _read_answer(response, target, asked_if_changed=bool(validators))


@dataclass
class _Site:
    """Where a fetch is. ``name`` is the site's, for the log: the one being asked, or the one whose redirect cannot be
    read; None before the first. ``resolving`` while its name is."""

    name: str | None = None
    resolving: bool = False


@dataclass(frozen=True)
class _Redirect:
    """The site sends elsewhere: an address not checked yet."""

    status: int
    url: str


async def _read_answer(response: httpcore.Response, target: IconTarget, *, asked_if_changed: bool) -> FetchedIcon | NotModified | _Redirect:
    status = response.status
    if status in _REDIRECT_STATUSES:
        return _Redirect(status, _location(response, target))
    if status == 304 and asked_if_changed:
        return NotModified()
    if status != 200:
        raise _NoIcon(IconFailure.HTTP_STATUS, status)
    body = await _read_body(response)
    media_type = image_type(body)
    if media_type is None:
        raise _NoIcon(IconFailure.NOT_AN_IMAGE)
    return FetchedIcon(body, media_type, etag=_validator(_header(response, b"etag")), last_modified=_validator(_header(response, b"last-modified")))


def _location(response: httpcore.Response, target: IconTarget) -> str:
    """Where a redirect sends, made absolute; not checked."""
    location = _header(response, b"location")
    if not location:
        raise _NoIcon(IconFailure.HTTP_STATUS, response.status)
    try:
        return str(httpx.URL(target.url).join(location))
    except (httpx.InvalidURL, ValueError) as exc:
        raise RefusedAddress("the redirect's address cannot be read") from exc


async def _read_body(response: httpcore.Response) -> bytes:
    """The body, decompressed as it arrives and never beyond ``MAX_ICON_BYTES``."""
    encoding = (_header(response, b"content-encoding") or "identity").strip().lower()
    if encoding not in ("identity", "gzip"):
        raise _NoIcon(IconFailure.NOT_AN_IMAGE)
    gunzip = zlib.decompressobj(zlib.MAX_WBITS | 16) if encoding == "gzip" else None
    body = bytearray()
    received = 0
    async for chunk in response.aiter_stream():
        received += len(chunk)
        if received > _MAX_WIRE_BYTES:
            raise _NoIcon(IconFailure.TOO_LARGE)
        body += chunk if gunzip is None else _gunzipped(gunzip, chunk, MAX_ICON_BYTES + 1 - len(body))
        if len(body) > MAX_ICON_BYTES:
            raise _NoIcon(IconFailure.TOO_LARGE)
    if gunzip is not None and not gunzip.eof:
        raise _NoIcon(IconFailure.NOT_AN_IMAGE)
    return bytes(body)


def _gunzipped(gunzip: Any, chunk: bytes, room: int) -> bytes:
    """At most ``room`` bytes of what ``chunk`` decompresses to: one more than an icon may have is enough to refuse it."""
    try:
        return gunzip.decompress(chunk, room)
    except zlib.error as exc:
        raise _NoIcon(IconFailure.NOT_AN_IMAGE) from exc


def _header(response: httpcore.Response, name: bytes) -> str | None:
    """The values of the header ``name``, joined; None without it. Bytes that are not UTF-8 are read as Latin-1."""
    values = [value for key, value in response.headers if key.lower() == name]
    if not values:
        return None
    joined = b", ".join(values)
    try:
        return joined.decode("utf-8")
    except UnicodeDecodeError:
        return joined.decode("latin-1")


def _validator(value: str | None) -> str | None:
    """``value`` when it can go back into a request's header as it is; None otherwise."""
    if not value or len(value) > _MAX_VALIDATOR_LENGTH or not (value.isascii() and value.isprintable()):
        return None
    return value


def _conditional_headers(etag: str | None, last_modified: str | None) -> list[tuple[bytes, bytes]]:
    pairs = ((b"If-None-Match", _validator(etag)), (b"If-Modified-Since", _validator(last_modified)))
    return [(name, value.encode("ascii")) for name, value in pairs if value is not None]


def _failed(site: _Site, reason: IconFailure, *, status: int | None = None, error: str | None = None) -> FetchFailed:
    """The failure, logged once. No traceback: the text of a network error may hold the address."""
    logger.warning("An icon could not be fetched", site=site.name, reason=reason.value, status=status, error=error)
    return FetchFailed(reason, status, name_unresolved=reason == IconFailure.UNREACHABLE and site.resolving)
