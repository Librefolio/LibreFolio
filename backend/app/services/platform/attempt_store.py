"""The limits on attempts that outlive the process: counted by the date, in one small file, for every server process.

Owner: workstream H (platform). The developer's rule (23/12/2026): a wait is real time, and nobody tries again before the
clock says it is over, also when the server was off meanwhile. ``StoredWindowLimiter`` is a ``SlidingWindowLimiter``
whose hits live in ``DATA_DIR/attempt_limits.sqlite3``: a restart forgets nothing, and N worker processes share one count.
The rule itself (when a hit leaves the window, how long a refused key waits) is ``rate_window``'s, not repeated here.

**The file.** A small SQLite file of its own, like the hosting panel's ``panel_tickets.sqlite3``: no table in the release's
database, in no backup, and a restore does not touch it. One row per limiter and key: the dates of the hits still in the
window. The key is an HMAC under a key derived from the instance key, with the limiter's name in it: never an email or an
address, not even a plain hash, since every IPv4 address can be tried. A row goes when its last hit leaves the window.
WAL with ``synchronous=NORMAL``: no wait for the disk at each attempt; a power cut may lose the last hits, not the file.

**One decision, one transaction.** ``peek`` and ``hit`` are each atomic. A decision that asks several limiters, or looks
and then counts, runs inside ``one_decision(work)``: one transaction for all of it, so no other process or thread counts
in between. The calls block (a lock, the disk): async code runs a whole decision with ``asyncio.to_thread``, never one
call at a time.

**When the file cannot be used** (a full disk, a read-only folder, another thing in its place) nobody is locked out and
the limits do not vanish: the counts go on in the memory of the process, as they did before this file, with one warning
in the log, and the file is tried again every ``RETRY_SECONDS``. What was refused in memory stays refused when the file is
back. A damaged file holds nothing worth keeping: it is removed and created again, under a lock.

**The date set back.** As in ``rate_window``, a hit dated in the future takes the date of the first call that finds it,
and the correction is written, on a refusal too: a refused key gets nothing but refusals.
"""

from __future__ import annotations

import contextlib
import hashlib
import hmac
import json
import os
import sqlite3
import threading
import time
from collections.abc import Callable, Hashable, Iterator
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - not POSIX
    fcntl = None  # type: ignore[assignment]

from backend.app.config import SecretFileError, get_data_dir
from backend.app.logging_config import get_logger
from backend.app.services.platform.instance_key import InstanceKeyError, derive_key
from backend.app.utils.runtime.durable_files import ensure_private_file
from backend.app.utils.runtime.rate_window import RateDecision, SlidingWindowLimiter, decide, left_the_window, pulled_back

logger = get_logger(__name__)

ATTEMPTS_FILE = "attempt_limits.sqlite3"
_LOCK_FILE = ".attempt_limits.lock"
_KEY_PURPOSE = "attempts.key.v1"
_KEY_BYTES = 16
#: How long a writer waits for another process before the file counts as unusable.
_BUSY_TIMEOUT_SECONDS = 2.0
#: How long the counts stay in memory before a file that could not be used is tried again.
RETRY_SECONDS = 60.0
#: One eviction makes room for this share of ``max_keys``, so a spray of new keys does not sort the rows at each one.
_EVICTION_SHARE = 100
_DAMAGED = frozenset({sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB})
#: What makes the file unusable: the counts go on in memory.
_UNUSABLE = (sqlite3.Error, OSError, InstanceKeyError, SecretFileError)

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS attempt (limiter TEXT NOT NULL, key BLOB NOT NULL, hits TEXT NOT NULL, newest REAL NOT NULL, expires REAL NOT NULL, PRIMARY KEY (limiter, key)) WITHOUT ROWID",
    "CREATE INDEX IF NOT EXISTS attempt_expires ON attempt (expires)",
    "CREATE TABLE IF NOT EXISTS opened (id INTEGER PRIMARY KEY CHECK (id = 1), at REAL NOT NULL)",
)


def attempts_path() -> Path:
    """The file of the counted attempts, in the data directory of the moment."""
    return get_data_dir() / ATTEMPTS_FILE


@contextlib.contextmanager
def _locked(folder: Path) -> Iterator[None]:
    """The processes of one data directory take turns to open the file."""
    if fcntl is None:  # pragma: no cover - not POSIX
        yield
        return
    fd = os.open(folder / _LOCK_FILE, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _damaged(exc: BaseException) -> bool:
    # The low byte is the primary code: SQLITE_CORRUPT_INDEX and the like are damage too
    return isinstance(exc, sqlite3.DatabaseError) and (getattr(exc, "sqlite_errorcode", None) or 0) & 0xFF in _DAMAGED


class AttemptStore:
    """The file of the counted attempts and this process's one connection to it. Thread-safe: one decision at a time.

    ``path`` gives the file at each call; None keeps every count in memory (the test processes, whose tests must not find
    each other's counts).
    """

    def __init__(self, path: Callable[[], Path] | None = attempts_path, *, retry_clock: Callable[[], float] = time.monotonic) -> None:
        self._path = path
        self._retry_clock = retry_clock
        self._lock = threading.RLock()
        self._connection: sqlite3.Connection | None = None
        self._opened: Path | None = None
        self._secret = b""
        self._deciding = False
        self._retry_at: float | None = None  # set while the counts are in memory because the file cannot be used

    @property
    def secret(self) -> bytes:
        """The key of the rows' keys, read when the file was opened."""
        return self._secret

    def run[T](self, work: Callable[[sqlite3.Connection | None], T]) -> T:
        """``work`` in one transaction, with the connection to the file, or None when the counts are in memory.

        Inside another ``run`` of the same thread it joins that transaction. When the file fails halfway, everything is
        rolled back and ``work`` runs again in memory: it must do nothing but ask and count.
        """
        with self._lock:
            if self._deciding:
                return work(self._connection)
            self._deciding = True
            try:
                try:
                    connection = self._usable()
                    if connection is not None:
                        return self._in_transaction(connection, work)
                except _UNUSABLE as exc:
                    self._set_aside(exc)
                return work(None)
            finally:
                self._deciding = False

    def close(self) -> None:
        """Close the connection; the next call opens it again."""
        with self._lock:
            if self._connection is not None:
                with contextlib.suppress(sqlite3.Error):
                    self._connection.close()
            self._connection = self._opened = None

    @staticmethod
    def _in_transaction[T](connection: sqlite3.Connection, work: Callable[[sqlite3.Connection | None], T]) -> T:
        connection.execute("BEGIN IMMEDIATE")
        try:
            result = work(connection)
            connection.execute("COMMIT")
        except BaseException:
            if connection.in_transaction:
                with contextlib.suppress(sqlite3.Error):
                    connection.execute("ROLLBACK")
            raise
        return result

    def _usable(self) -> sqlite3.Connection | None:
        """The connection to the file of the moment, opened when needed; None while the counts stay in memory. Lock held."""
        if self._path is None or (self._retry_at is not None and self._retry_clock() < self._retry_at):
            return None
        path = self._path()
        if self._connection is not None and self._opened != path:
            self.close()
        if self._connection is None:
            self._secret = derive_key(_KEY_PURPOSE)
            self._connection, self._opened = self._open(path), path
            if self._retry_at is not None:
                self._retry_at = None
                logger.info("The file of the counted attempts can be used again")
        return self._connection

    def _open(self, path: Path) -> sqlite3.Connection:
        """Open the file, one process at a time: two that turn a new file to WAL together get «database is locked» at
        once, whatever the timeout, and none may remove the file another just made. A damaged one is replaced."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with _locked(path.parent):
            try:
                return self._connect(path)
            except sqlite3.DatabaseError as exc:
                if not _damaged(exc):
                    raise
                logger.warning("The file of the counted attempts is damaged: replaced by an empty one", exc_info=exc)
            for suffix in ("-wal", "-shm", ""):
                path.with_name(path.name + suffix).unlink(missing_ok=True)
            return self._connect(path)

    @staticmethod
    def _connect(path: Path) -> sqlite3.Connection:
        """Open the file, check it, and write to it: one that can be read but not written would count nothing."""
        ensure_private_file(path)
        connection = sqlite3.connect(path, timeout=_BUSY_TIMEOUT_SECONDS, isolation_level=None, check_same_thread=False)
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=NORMAL")
            verdict = connection.execute("PRAGMA quick_check(1)").fetchone()[0]
            if verdict != "ok":
                damage = sqlite3.DatabaseError("the file fails its check")
                damage.sqlite_errorcode = sqlite3.SQLITE_CORRUPT
                raise damage
            for statement in _SCHEMA:
                connection.execute(statement)
            now = time.time()
            connection.execute("INSERT OR REPLACE INTO opened (id, at) VALUES (1, ?)", (now,))
            connection.execute("DELETE FROM attempt WHERE expires <= ?", (now,))
        except BaseException:
            connection.close()
            raise
        return connection

    def _set_aside(self, exc: BaseException) -> None:
        """The counts go on in memory until the next try; one warning, not one per attempt. Lock held."""
        self.close()
        if self._retry_at is None:
            logger.warning("The file of the counted attempts cannot be used: the limits are counted in the memory of this process", error=type(exc).__name__, exc_info=exc)
        self._retry_at = self._retry_clock() + RETRY_SECONDS


#: The store of this process; read at call time, so a test can replace it.
STORE = AttemptStore()


def one_decision[T](work: Callable[[], T]) -> T:
    """``work``, which asks and counts on one or more limiters, with no other thread or process counting meanwhile.

    It may run twice (see ``AttemptStore.run``): it only asks, counts and returns.
    """
    return STORE.run(lambda _connection: work())


class StoredWindowLimiter(SlidingWindowLimiter):
    """A ``SlidingWindowLimiter`` whose hits are kept in the store under ``name``, which no other limiter uses.

    The counts it inherits are the ones in memory, for when the file cannot be used. With more than ``max_keys`` keys the
    ones with the fewest hits in the window go first, and among those the one whose last hit is the oldest: a read does
    not write, so unlike in memory it does not make a key recent.
    """

    def __init__(self, name: str, limit: int, window_seconds: float, *, max_keys: int = 10_000, clock: Callable[[], float] = time.time) -> None:
        super().__init__(limit, window_seconds, max_keys=max_keys, clock=clock)
        self._name = name
        self._latest_stored = float("-inf")
        self._corrected: sqlite3.Connection | None = None

    def peek(self, key: Hashable = None, *, limit: int | None = None) -> RateDecision:
        """The decision a hit would get now, without counting it."""
        effective = self._resolve_limit(limit)
        in_memory = super().peek

        def work(connection: sqlite3.Connection | None) -> RateDecision:
            if connection is None:
                return in_memory(key, limit=effective)
            now = self._stored_now(connection)
            decision = decide(self._stored_hits(connection, self._row_key(key), now), effective, self._window, now)
            return self._with_memory(decision, key, effective)

        return STORE.run(work)

    def hit(self, key: Hashable = None, *, limit: int | None = None) -> RateDecision:
        """Count one hit for ``key`` when it is allowed; a refused hit is not counted."""
        effective = self._resolve_limit(limit)
        in_memory = super().hit

        def work(connection: sqlite3.Connection | None) -> RateDecision:
            if connection is None:
                return in_memory(key, limit=effective)
            now = self._stored_now(connection)
            row_key = self._row_key(key)
            hits = self._stored_hits(connection, row_key, now)
            decision = self._with_memory(decide(hits, effective, self._window, now), key, effective)
            if not decision.allowed:
                return decision
            connection.execute("DELETE FROM attempt WHERE expires <= ?", (now,))
            self._write(connection, row_key, [*hits, now])
            if not hits:
                self._make_room(connection, row_key, now)
            return RateDecision(allowed=True, remaining=effective - len(hits) - 1, retry_after=0.0, counted_at=now)

        return STORE.run(work)

    def take_back(self, key: Hashable, counted_at: float) -> None:
        """Remove one hit of ``key``, the one ``hit`` counted at ``counted_at``, from the file or from the memory that
        stood in for it; none when it is gone."""
        in_memory = super().take_back

        def work(connection: sqlite3.Connection | None) -> None:
            in_memory(key, counted_at)
            if connection is None:
                return
            row_key = self._row_key(key)
            hits = self._stored_hits(connection, row_key, self._stored_now(connection))
            if counted_at not in hits:
                return
            hits.remove(counted_at)
            if hits:
                self._write(connection, row_key, hits)
            else:
                connection.execute("DELETE FROM attempt WHERE limiter = ? AND key = ?", (self._name, row_key))

        STORE.run(work)

    def count(self, key: Hashable = None) -> int:
        """How many hits of ``key`` are in the window now."""
        in_memory = super().count

        def work(connection: sqlite3.Connection | None) -> int:
            return in_memory(key) if connection is None else len(self._stored_hits(connection, self._row_key(key), self._stored_now(connection)))

        return STORE.run(work)

    def reset(self, key: Hashable = None) -> None:
        """Forget the hits of one key."""
        in_memory = super().reset

        def work(connection: sqlite3.Connection | None) -> None:
            in_memory(key)
            if connection is not None:
                connection.execute("DELETE FROM attempt WHERE limiter = ? AND key = ?", (self._name, self._row_key(key)))

        STORE.run(work)

    def clear(self) -> None:
        """Forget every key of this limiter."""
        in_memory = super().clear

        def work(connection: sqlite3.Connection | None) -> None:
            in_memory()
            if connection is not None:
                connection.execute("DELETE FROM attempt WHERE limiter = ?", (self._name,))

        STORE.run(work)

    def __len__(self) -> int:
        """The keys holding a hit still in the window."""
        in_memory = super().__len__

        def work(connection: sqlite3.Connection | None) -> int:
            if connection is None:
                return in_memory()
            now = self._stored_now(connection)
            return connection.execute("SELECT count(*) FROM attempt WHERE limiter = ? AND expires > ?", (self._name, now)).fetchone()[0]

        return STORE.run(work)

    def _with_memory(self, decision: RateDecision, key: Hashable, limit: int) -> RateDecision:
        """``decision``, or the refusal the counts in memory give: what was refused while the file could not be used stays
        refused. Without such a time there is nothing in memory, and this costs nothing."""
        if not self._hits:
            return decision
        remembered = super().peek(key, limit=limit)
        return decision if remembered.allowed or decision.retry_after >= remembered.retry_after else remembered

    def _row_key(self, key: Hashable) -> bytes:
        message = json.dumps([self._name, key], ensure_ascii=False).encode()
        return hmac.new(STORE.secret, message, hashlib.sha256).digest()[:_KEY_BYTES]

    def _write(self, connection: sqlite3.Connection, row_key: bytes, hits: list[float]) -> None:
        connection.execute(
            "INSERT INTO attempt (limiter, key, hits, newest, expires) VALUES (?, ?, ?, ?, ?) ON CONFLICT (limiter, key) DO UPDATE SET hits = excluded.hits, newest = excluded.newest, expires = excluded.expires",
            (self._name, row_key, json.dumps(hits), hits[-1], hits[-1] + self._window),
        )

    def _stored_now(self, connection: sqlite3.Connection) -> float:
        """The clock's moment. At the first call on a connection (the date may have changed while the server was off), and
        when the moment is earlier than the last one read, no row of this limiter stays in the future."""
        now = self._clock()
        if self._corrected is not connection or now < self._latest_stored:
            for row_key, hits in connection.execute("SELECT key, hits FROM attempt WHERE limiter = ? AND newest > ?", (self._name, now)).fetchall():
                self._write(connection, row_key, pulled_back(json.loads(hits), now))
            self._corrected = connection
        self._latest_stored = now
        return now

    def _stored_hits(self, connection: sqlite3.Connection, row_key: bytes, now: float) -> list[float]:
        """The hits of a row still in the window, oldest first."""
        row = connection.execute("SELECT hits FROM attempt WHERE limiter = ? AND key = ?", (self._name, row_key)).fetchone()
        if row is None:
            return []
        hits = json.loads(row[0])
        if hits[-1] > now:  # another process wrote it before the date was set back
            hits = pulled_back(hits, now)
            self._write(connection, row_key, hits)
        return [hit for hit in hits if not left_the_window(hit, now, self._window)]

    def _make_room(self, connection: sqlite3.Connection, keep: bytes, now: float) -> None:
        """Past ``max_keys``, forget the lightest keys, never ``keep`` nor, in one go, a heavier one than the lightest."""
        excess = connection.execute("SELECT count(*) FROM attempt WHERE limiter = ?", (self._name,)).fetchone()[0] - self._max_keys
        if excess <= 0:
            return
        lightest = connection.execute(
            "SELECT key, (SELECT count(*) FROM json_each(attempt.hits) WHERE ? - json_each.value < ?) AS weight FROM attempt WHERE limiter = ? AND key <> ? ORDER BY weight, newest LIMIT ?",
            (now, self._window, self._name, keep, excess + self._max_keys // _EVICTION_SHARE),
        ).fetchall()
        go = [row_key for row_key, weight in lightest if weight == lightest[0][1]]
        connection.executemany("DELETE FROM attempt WHERE limiter = ? AND key = ?", [(self._name, row_key) for row_key in go])
