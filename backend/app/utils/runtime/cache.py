"""
Centralized caching utilities using theine (high-performance Rust-backed cache).

Provides TTL-based caching with automatic expiration via hierarchical timer wheel.
All caches are thread-safe by default (including free-threaded Python support).

theine API used by callers:
    cache.set(key, value)            # set with the cache's default TTL
    value, ok = cache.get(key)       # get returns (value, exists) tuple
    cache.delete(key)                # remove a key
    cache.clear()                    # remove all entries
    len(cache)                       # current entry count

Why theine (vs cachetools):
- Rust core with W-TinyLFU eviction policy (adaptive LRU/LFU)
- Per-item TTL set on write; expired items removed by timer wheel (no scanning)
- Thread-safe by default; free-threaded Python 3.13.6+ supported
- No need to re-set items to refresh TTL — timer wheel handles expiry efficiently

A TTL counts the time the computer spends asleep too. theine measures it on the monotonic clock, which stops while a
computer or a virtual machine is suspended: alone, it would serve last night's price in the morning. So each entry also
carries the wall-clock instant it expires at, and whichever clock gets there first ends it: a wall clock set back never
makes an entry last longer than its TTL awake.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import structlog
from theine import Cache

logger = structlog.get_logger(__name__)

#: The wall clock of the entries' expiry; read at each call, so a test moves it.
_wall_clock: Callable[[], float] = time.time


class NamedCache:
    """
    Thin wrapper around theine.Cache that binds a default TTL and tracks metadata.

    Callers use theine's native API:
        cache.set(key, value)            # uses default TTL
        value, ok = cache.get(key)       # returns (value, True) or (None, False)
        cache.delete(key)
        cache.clear()
        len(cache)
    """

    def __init__(self, name: str, maxsize: int, ttl: int):
        self.name = name
        self._maxsize = maxsize
        self._ttl_seconds = ttl
        self._default_ttl = timedelta(seconds=ttl)
        self._cache = Cache(maxsize)

    # -- theine native API pass-through with default TTL --

    def get(self, key: Any) -> tuple[Any, bool]:
        """Get value by key. Returns (value, True) if found, (None, False) otherwise.

        An entry past its wall-clock expiry is not found. It is left where it is: deleting it here could drop a value
        another thread has just set; the next ``set`` or theine's own TTL replaces it.
        """
        entry, found = self._cache.get(key)
        if not found or _wall_clock() >= entry[0]:
            return None, False
        return entry[1], True

    def set(self, key: Any, value: Any, *, ttl: timedelta | None = None) -> None:
        """Set value with TTL (defaults to cache-level TTL)."""
        lifetime = ttl or self._default_ttl
        self._cache.set(key, (_wall_clock() + lifetime.total_seconds(), value), ttl=lifetime)

    def delete(self, key: Any) -> None:
        """Remove a key from the cache."""
        self._cache.delete(key)

    def clear(self) -> None:
        """Remove all entries.

        theine's own ``clear()`` empties the entry map but leaves the W-TinyLFU
        admission filter loaded with the frequencies of the keys it just dropped.
        Once the cache has reached ``maxsize`` at least once, every subsequent
        ``set()`` is refused admission against those ghosts and the cache stops
        storing anything at all — permanently, and without raising. Measured on
        theine 2.0.0: 19 entries before a clear recover, 20 do not.

        Rebuilding the instance is therefore the only sound way to empty it. The
        old one is closed so its timer-wheel thread does not leak.
        """
        old = self._cache
        self._cache = Cache(self._maxsize)
        try:
            old.close()
        except Exception:  # a cache that cannot be closed must not break a clear
            logger.debug("Cache close failed during clear", exc_info=True)

    def close(self) -> None:
        """Stop the timer wheel thread (call on shutdown)."""
        self._cache.close()

    def __len__(self) -> int:
        return len(self._cache)

    # -- metadata for stats/admin --

    @property
    def maxsize(self) -> int:
        return self._maxsize

    @property
    def ttl(self) -> float:
        return float(self._ttl_seconds)


# ============================================================================
# Global registry
# ============================================================================

_cache_registry: dict[str, NamedCache] = {}


def get_ttl_cache(name: str, maxsize: int = 1000, ttl: int = 3600) -> NamedCache:
    """
    Get or create a named TTL cache.

    Args:
        name: Unique identifier for the cache (e.g., 'yfinance_search')
        maxsize: Maximum number of entries (W-TinyLFU eviction when full)
        ttl: Default time-to-live in seconds

    Returns:
        NamedCache instance (theine.Cache with bound default TTL)

    Example::

        cache = get_ttl_cache('my_cache', maxsize=500, ttl=1800)
        cache.set('key', 'value')
        value, ok = cache.get('key')
        if ok:
            print(value)
    """
    if name not in _cache_registry:
        logger.debug("Creating new TTL cache", cache_name=name, maxsize=maxsize, ttl_seconds=ttl)
        _cache_registry[name] = NamedCache(name=name, maxsize=maxsize, ttl=ttl)
    return _cache_registry[name]


def clear_cache(name: str) -> bool:
    """Clear a named cache. Returns True if found, False otherwise."""
    if name in _cache_registry:
        _cache_registry[name].clear()
        logger.debug("Cache cleared", cache_name=name)
        return True
    return False


def clear_all_caches() -> int:
    """Clear all registered caches. Returns count cleared."""
    count = len(_cache_registry)
    for cache in _cache_registry.values():
        cache.clear()
    logger.info("All caches cleared", cache_count=count)
    return count


def close_all_caches() -> int:
    """
    Close all registered caches (stop timer wheel threads) and clear the registry.

    Call this during application shutdown for a clean exit.
    Each theine.Cache runs a background timer wheel thread; closing stops it.

    Returns:
        Number of caches closed.
    """
    count = len(_cache_registry)
    for name, cache in list(_cache_registry.items()):
        try:
            cache.close()
            logger.debug("Cache closed", cache_name=name)
        except Exception as e:
            logger.warning("Failed to close cache", cache_name=name, error=str(e))
    _cache_registry.clear()
    if count:
        logger.debug("All caches closed on shutdown", cache_count=count)
    return count


def get_cache_stats(name: str) -> dict[str, Any] | None:
    """Get statistics for a named cache, or None if not found."""
    if name not in _cache_registry:
        return None
    c = _cache_registry[name]
    return {"name": c.name, "current_size": len(c), "maxsize": c.maxsize, "ttl": c.ttl}


def list_caches() -> list[dict[str, Any]]:
    """List all registered caches with their stats."""
    return [s for name in _cache_registry if (s := get_cache_stats(name)) is not None]
