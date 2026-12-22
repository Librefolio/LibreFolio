"""Which addresses the instance may fetch an icon from (lot PV-I1): the guard against SSRF.

An icon's address comes from a user or from an outside source, and the server fetches it from inside the network of who
hosts it. So nothing here trusts the address: it must be plain ``https`` on port 443, and **every** IP its name resolves
to must be a public one. The caller resolves once and connects to the addresses checked here (``fetch.py``), so a name
that changes its answer after the check (DNS rebinding) changes nothing.

``ipaddress.is_global`` alone is not the rule: it answers True for multicast, for an IPv4 inside a NAT64 address
(``64:ff9b::7f00:1`` is 127.0.0.1), for the old site-local range and for Azure's internal service. IPv6 is therefore
allowed only inside ``2000::/3``, the range handed out to the public, without the blocks that tunnel an IPv4.
"""

from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
import threading
from collections.abc import Awaitable, Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import httpx

#: The only port an icon is fetched from.
HTTPS_PORT = 443
#: No icon has a longer address: a longer one is refused before it is parsed.
MAX_URL_LENGTH = 2048

#: Gives the addresses of a name, as text; raises ``OSError`` when the name has none.
Resolver = Callable[[str], Awaitable[Sequence[str]]]

#: The IPv4 blocks ``is_global`` lets through, wholly or in part, that are nobody's public site.
_REFUSED_IPV4 = tuple(
    ipaddress.IPv4Network(block)
    for block in (
        "192.0.0.0/24",  # IETF protocol assignments: the metadata of Oracle's cloud is here
        "192.88.99.0/24",  # the old 6to4 relays
        "168.63.129.16/32",  # Azure's internal service (metadata, DNS): an address that looks public
    )
)
#: The IPv6 addresses given to the public. Outside: loopback, mapped and translated IPv4, NAT64, local ranges, multicast.
_PUBLIC_IPV6 = ipaddress.IPv6Network("2000::/3")
#: What is refused inside ``2000::/3``: protocol assignments (Teredo, which carries an IPv4, included), 6to4, documentation.
_REFUSED_IPV6 = tuple(ipaddress.IPv6Network(block) for block in ("2001::/23", "2001:db8::/32", "2002::/16", "3fff::/20"))

_DNS_NAME = re.compile(r"(?=.{1,253}\Z)[a-z0-9_-]{1,63}(?:\.[a-z0-9_-]{1,63})*")
#: A last label that makes a name a number for a system resolver (``127.1``, ``2130706433``, ``0x7f.1``).
_NUMERIC_LABEL = re.compile(r"[0-9]+|0x[0-9a-f]*")

#: A name that does not resolve holds its thread until the system gives up, and nothing can stop it: these threads are
#: the icons' own, so the rest of the app never waits behind them. Made at first use.
_resolver_threads: ThreadPoolExecutor | None = None
_RESOLVER_LOCK = threading.Lock()


class RefusedAddress(ValueError):
    """The instance does not fetch from this address. The message never holds the address."""


@dataclass(frozen=True)
class IconTarget:
    """An address that passed the checks on its text: the request is built from these parts, never from the text given.

    ``host`` is ASCII, lower case, without a trailing dot, an IPv6 address without its brackets; ``path`` holds the query
    too; ``url`` is the whole address, normalised, for a relative redirect.
    """

    host: str
    path: bytes
    url: str


def parse_icon_url(url: str) -> IconTarget:
    """The parts of ``url``, or ``RefusedAddress``: only ``https``, port 443, no user info, a well-formed host."""
    if len(url) > MAX_URL_LENGTH:
        raise RefusedAddress("the address is too long")
    try:
        parsed = httpx.URL(url)
        host = parsed.raw_host.decode("ascii").lower()
    except (httpx.InvalidURL, ValueError) as exc:
        raise RefusedAddress("the address cannot be read") from exc
    if parsed.scheme != "https":
        raise RefusedAddress("only https")
    if parsed.port not in (None, HTTPS_PORT):
        raise RefusedAddress("only port 443")
    if parsed.userinfo:
        raise RefusedAddress("no user info")
    host = host.removesuffix(".")
    if not _well_formed_host(host):
        raise RefusedAddress("not a host name")
    return IconTarget(host=host, path=parsed.raw_path, url=str(parsed.copy_with(fragment=None)))


def _well_formed_host(host: str) -> bool:
    """A DNS name, or an IP address in its usual form: never a number a system resolver would read as an address."""
    if _literal(host) is not None:
        return True
    return _DNS_NAME.fullmatch(host) is not None and _NUMERIC_LABEL.fullmatch(host.rpartition(".")[2]) is None


def _literal(text: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """``text`` as an IP address; None for anything else, an IPv6 address with a zone included."""
    if "%" in text:
        return None
    try:
        return ipaddress.ip_address(text)
    except ValueError:
        return None


def is_public_address(address: str) -> bool:
    """Whether ``address`` is an IP of the public internet; False for whatever is not an IP address."""
    ip = _literal(address)
    if ip is None or not ip.is_global or ip.is_multicast:
        return False
    if isinstance(ip, ipaddress.IPv4Address):
        return not any(ip in block for block in _REFUSED_IPV4)
    return ip in _PUBLIC_IPV6 and not any(ip in block for block in _REFUSED_IPV6)


async def public_addresses(host: str, resolve: Resolver) -> tuple[str, ...]:
    """The addresses of ``host``, asked once: ``RefusedAddress`` when a single one is not public, ``OSError`` when there is none."""
    addresses = (host,) if _literal(host) is not None else tuple(await resolve(host))
    if not addresses:
        raise OSError("the name has no address")
    if not all(is_public_address(address) for address in addresses):
        raise RefusedAddress("an address of the name is not public")
    return addresses


async def resolve_host(host: str) -> tuple[str, ...]:
    """The addresses the system gives ``host``, in its order, each once."""
    found = await asyncio.get_running_loop().run_in_executor(_resolver(), _system_addresses, host)
    return tuple(dict.fromkeys(found))


def _resolver() -> ThreadPoolExecutor:
    """The resolver's threads (after a shutdown, new ones)."""
    global _resolver_threads
    with _RESOLVER_LOCK:
        if _resolver_threads is None:
            _resolver_threads = ThreadPoolExecutor(max_workers=4, thread_name_prefix="icon-dns")
        return _resolver_threads


def shutdown_resolver() -> None:
    """Drop the names still queued and accept no other; never waits for the one being resolved."""
    global _resolver_threads
    with _RESOLVER_LOCK:
        threads, _resolver_threads = _resolver_threads, None
    if threads is not None:
        threads.shutdown(wait=False, cancel_futures=True)


def _system_addresses(host: str) -> list[str]:
    # AI_ADDRCONFIG: no IPv6 address on a machine that has no IPv6 to reach it with
    return [str(entry[4][0]) for entry in socket.getaddrinfo(host, HTTPS_PORT, type=socket.SOCK_STREAM, flags=socket.AI_ADDRCONFIG)]
