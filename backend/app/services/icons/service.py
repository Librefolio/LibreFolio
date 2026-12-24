"""An icon of another site from the instance's copy, fetched or renewed when it must be (lot PV-I2).

``IconService.icon(address)`` answers a copy at once, however old. A copy to renew is renewed **afterwards**, in a task of
its own that nobody waits for: not a background task of the response nor ``busy(…)``, which the sleep monitor counts as
work in progress and would keep a machine awake for an icon. Without a copy the request waits for the fetch. There is one
task per address, whoever asks: a browser that leaves does not cancel the fetch the others wait for.

In test mode there is no network: ``PlaceholderIcons`` draws the icon (``icon_source``).
"""

from __future__ import annotations

import asyncio
import contextvars
import hashlib
import io
from typing import Protocol

import httpx
from PIL import Image

from backend.app.config import get_data_dir, is_test_mode
from backend.app.config.work_dir import ensure_cache_subdir
from backend.app.logging_config import get_logger
from backend.app.services.icons.cache import ICON_FRESH_SECONDS, IconCache, StoredFailure, StoredIcon, failure_seconds
from backend.app.services.icons.fetch import MAX_PARALLEL_FETCHES, FetchedIcon, FetchFailed, FetchResult, IconFailure, IconFetcher
from backend.app.services.icons.guard import shutdown_resolver

logger = get_logger(__name__)

#: The renewals at the same time: they leave places of the fetcher to the icons a page waits for.
MAX_PARALLEL_RENEWALS = MAX_PARALLEL_FETCHES // 2
_CACHE_FOLDER = "icons"
_PLACEHOLDER_SIZE = (32, 32)


class IconSource(Protocol):
    """Where the route takes an icon from."""

    async def icon(self, address: str) -> StoredIcon | StoredFailure:
        """The icon at ``address``, or why there is none; never raises for the site, the network or the disk."""


class IconService:
    """The instance's icons. One per process, used from one event loop."""

    def __init__(self, fetcher: IconFetcher, cache: IconCache) -> None:
        self._fetcher = fetcher
        self._cache = cache
        self._refreshes: dict[str, asyncio.Task[StoredIcon | StoredFailure]] = {}
        self._renewal_places = asyncio.Semaphore(MAX_PARALLEL_RENEWALS)

    async def icon(self, address: str) -> StoredIcon | StoredFailure:
        stored = await asyncio.to_thread(self._cache.read, address)
        if stored is not None and not stored.is_due(self._cache.clock()):
            return stored
        if isinstance(stored, StoredIcon):
            self._refresh(address, renewal=True)
            return stored
        return await asyncio.shield(self._refresh(address, renewal=False))

    async def close(self) -> None:
        """Cancel the fetches in progress: the next visit asks again."""
        refreshes = list(self._refreshes.values())
        for refresh in refreshes:
            refresh.cancel()
        await asyncio.gather(*refreshes, return_exceptions=True)

    def _refresh(self, address: str, *, renewal: bool) -> asyncio.Task[StoredIcon | StoredFailure]:
        """The task that asks for ``address``: the one in progress, or a new one."""
        refresh = self._refreshes.get(address)
        if refresh is None:
            work = self._renew(address) if renewal else self._fetch(address)
            # An empty context: its log lines must not carry the id of a request that ended before them
            refresh = asyncio.create_task(work, name="icon-refresh", context=contextvars.Context())
            self._refreshes[address] = refresh
            refresh.add_done_callback(lambda _: self._refreshes.pop(address, None))
        return refresh

    async def _renew(self, address: str) -> StoredIcon | StoredFailure:
        async with self._renewal_places:
            return await self._fetch(address)

    async def _fetch(self, address: str) -> StoredIcon | StoredFailure:
        # Read again: a task that ended between the caller's reading and this one has already asked
        stored = await asyncio.to_thread(self._cache.read, address)
        if stored is not None and not stored.is_due(self._cache.clock()):
            return stored
        copy = stored if isinstance(stored, StoredIcon) else None
        if not self._cache.can_store():
            return copy or StoredFailure(IconFailure.UNREACHABLE)
        answer = await self._ask(address, copy)
        return await asyncio.to_thread(self._keep, address, copy, answer)

    async def _ask(self, address: str, copy: StoredIcon | None) -> FetchResult:
        try:
            return await self._fetcher.fetch(address, etag=copy.etag if copy else None, last_modified=copy.last_modified if copy else None)
        except Exception as exc:
            # The fetcher answers every failure of a site: this is a defect, and it must not break the page nor be met at each visit
            logger.error("An icon's fetch failed unexpectedly", exc_info=exc)
            return FetchFailed(IconFailure.UNREACHABLE)

    def _keep(self, address: str, copy: StoredIcon | None, answer: FetchResult) -> StoredIcon | StoredFailure:
        """What ``answer`` leaves in the cache: a failure never takes the place of a copy."""
        if isinstance(answer, FetchedIcon):
            return self._cache.store_icon(address, answer)
        if copy is None:
            return self._cache.store_failure(address, answer if isinstance(answer, FetchFailed) else FetchFailed(IconFailure.HTTP_STATUS, 304))
        return self._cache.keep_icon(address, copy, refetch_in=failure_seconds(answer) if isinstance(answer, FetchFailed) else ICON_FRESH_SECONDS)


class PlaceholderIcons:
    """The icons of test mode: no network, no disk. A plain square whose colour depends on the address; none for a name
    ending in ``.invalid``, nor for an address no browser would be sent to."""

    async def icon(self, address: str) -> StoredIcon | StoredFailure:
        if browser_address(address) is None or httpx.URL(address).host.rstrip(".").endswith(".invalid"):
            return StoredFailure(IconFailure.HTTP_STATUS, 404)
        red, green, blue = hashlib.sha256(address.encode("utf-8")).digest()[:3]
        image = io.BytesIO()
        Image.new("RGB", _PLACEHOLDER_SIZE, (red, green, blue)).save(image, "PNG")
        return StoredIcon(image.getvalue(), "image/png")


def browser_address(address: str) -> str | None:
    """``address`` as a browser may be sent to it, rebuilt from its parts, in ASCII; None when it is not ``http(s)``, names
    no site or carries credentials."""
    try:
        url = httpx.URL(address)
        text = str(url)
    except (httpx.InvalidURL, ValueError):
        return None
    if url.scheme not in ("http", "https") or not url.host or url.userinfo or not (text.isascii() and text.isprintable()):
        return None
    return text


_PLACEHOLDERS = PlaceholderIcons()
_service: IconService | None = None


async def icon_source() -> IconSource:
    """The process's icons, made at first use. ``async`` so that it always runs in the event loop's thread, once at a time."""
    global _service
    if is_test_mode():
        return _PLACEHOLDERS
    if _service is None:
        _service = IconService(IconFetcher(), IconCache(lambda: ensure_cache_subdir(get_data_dir(), _CACHE_FOLDER)))
    return _service


async def shutdown_icons() -> None:
    """The ``icons`` shutdown step: cancels the fetches and closes the resolver's threads, without waiting for a name."""
    global _service
    service, _service = _service, None
    if service is not None:
        await service.close()
    shutdown_resolver()
