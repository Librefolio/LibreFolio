"""The check for a newer release of LibreFolio, made by the server (PV-U1).

The one request LibreFolio makes on its own towards its authors: the latest release, from GitHub's public API, at a
fixed address. It carries neither the version of the app nor anything about the instance. The answer is kept one hour; a
failure, and an explicit «Check now», ask again after one minute at most. Each worker keeps its own answer. In test mode
nothing is asked.

Whether to ask at all (the ``update_check_enabled`` setting, the caller's role, the profile) is the route's decision:
``api/v1/system/latest_release.py``.
"""

from __future__ import annotations

import asyncio
import re
import time
from collections.abc import Callable

import httpx

from backend.app.config import is_test_mode
from backend.app.logging_config import get_logger
from backend.app.schemas.system import LatestReleaseResponse

logger = get_logger(__name__)

LATEST_RELEASE_URL = "https://api.github.com/repos/Librefolio/LibreFolio/releases/latest"
RELEASE_TIMEOUT_SECONDS = 5.0
RELEASE_CACHE_SECONDS = 3600
RELEASE_RETRY_SECONDS = 60

# The User-Agent GitHub requires, without a version.
_HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "LibreFolio"}
_STABLE_TAG = re.compile(r"v?([0-9]+\.[0-9]+\.[0-9]+)")
# A page on the project's GitHub: no segment begins with a dot, and there is no %-escape, backslash or query.
_RELEASE_PAGE = re.compile(r"https://github\.com/Librefolio/(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/)*[A-Za-z0-9_-][A-Za-z0-9_.+-]*")

# The last answer and when it was read; the lock makes the calls that arrive together share one request.
_kept: tuple[float, LatestReleaseResponse] | None = None
_lock: asyncio.Lock | None = None


def reset_release_cache() -> None:
    """Forget the kept answer (tests)."""
    global _kept, _lock
    _kept = None
    _lock = None


async def latest_release(*, manual: bool = False, client: httpx.AsyncClient | None = None, clock: Callable[[], float] = time.monotonic) -> LatestReleaseResponse:
    """The latest stable release: ``released``, ``none`` or ``error``. ``manual`` is an explicit «Check now»."""
    global _kept, _lock
    if is_test_mode():
        return LatestReleaseResponse(status="none")
    if _lock is None:
        _lock = asyncio.Lock()
    async with _lock:
        if _kept is not None:
            read_at, answer = _kept
            keep_for = RELEASE_RETRY_SECONDS if manual or answer.status == "error" else RELEASE_CACHE_SECONDS
            if clock() - read_at < keep_for:
                return answer
        answer = await _ask(client)
        _kept = (clock(), answer)
        return answer


async def _ask(client: httpx.AsyncClient | None) -> LatestReleaseResponse:
    try:
        if client is not None:
            response = await client.get(LATEST_RELEASE_URL, headers=_HEADERS)
        else:
            async with httpx.AsyncClient(timeout=RELEASE_TIMEOUT_SECONDS, follow_redirects=False) as owned:
                response = await owned.get(LATEST_RELEASE_URL, headers=_HEADERS)
        if response.status_code == httpx.codes.NOT_FOUND:
            return LatestReleaseResponse(status="none")
        response.raise_for_status()  # a redirect raises too: the address is fixed
        return _read_release(response.json())
    except Exception as exc:  # isolation boundary: a GitHub out of reach or out of shape is an answer, not a failure of the app
        logger.warning("The latest release could not be read from GitHub", error_type=type(exc).__name__, exc_info=exc)
        return LatestReleaseResponse(status="error")


def _read_release(payload: object) -> LatestReleaseResponse:
    """A stable release with its page on the project's GitHub, or ``ValueError``."""
    if not isinstance(payload, dict):
        raise ValueError("the release is not an object")
    if payload.get("draft", False) is not False or payload.get("prerelease", False) is not False:
        raise ValueError("the release is a draft or a prerelease")
    tag, url, name = payload.get("tag_name"), payload.get("html_url"), payload.get("name")
    stable = _STABLE_TAG.fullmatch(tag) if isinstance(tag, str) else None
    if stable is None:
        raise ValueError("the release's tag is not a stable version")
    if not isinstance(url, str) or _RELEASE_PAGE.fullmatch(url) is None:
        raise ValueError("the release's page is not on the project's GitHub")
    return LatestReleaseResponse(status="released", version=stable.group(1), tag=tag, url=url, name="" if name is None else name)
