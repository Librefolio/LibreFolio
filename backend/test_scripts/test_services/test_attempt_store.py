"""
The limits on attempts that outlive the process (release 1.5, workstream H): ``services/platform/attempt_store.py``.

The developer's rule (23/12/2026): a wait is real time, and nobody tries again before the clock says it is over, also
when the server was off meanwhile. The contract pinned here:

1. **The date.** The time the machine slept, or was off, counts.
2. **A restart forgets nothing**, of a key at its limit and of one below it.
3. **The date set back** refuses for one window at most from then, also when the key only gets refusals, in this process
   and after a restart.
4. **One count for every process** of the instance, and one transaction for a decision over several limiters.
5. **A file that cannot be used** (damaged, another thing in its place, a folder that cannot be written) locks nobody out
   and drops no limit: counts in memory, one warning, a new try after ``RETRY_SECONDS``; what was refused stays refused.
6. **Nothing readable** in the file: no name, email or address; mode 600; rows go once they expired.
7. **The bound on the keys**, as in ``rate_window``: a spray frees no key heavier than the ones it adds.
8. It is a ``SlidingWindowLimiter``: same answers, call by call, a hit taken back included.
9. **The app's limits** of the sign-in and of the emails are all stored, each under its name.

How. Pure: no server, no database, no network. Each test has a data directory of its own in ``tmp_path`` and a store on it
in place of the in-memory one ``conftest.py`` gives every test. «A restart» is a new store and new limiters on the same
file, and once a real new process. The clock is injected, but in the tests with processes, which use the real one.
"""

from __future__ import annotations

import asyncio
import multiprocessing
import os
import random
import sqlite3
import stat
import sys
import threading
from pathlib import Path
from types import ModuleType

import pytest

from backend.app.services.accounts import email_change, login_throttle, oidc_identity
from backend.app.services.email import delivery, flows, verification
from backend.app.services.platform import attempt_store
from backend.app.services.platform.attempt_store import ATTEMPTS_FILE, RETRY_SECONDS, AttemptStore, StoredWindowLimiter, one_decision
from backend.app.utils.runtime.rate_window import RateDecision, SlidingWindowLimiter
from backend.test_scripts.test_utils import print_section, print_success

WINDOW = 900.0
LIMIT = 10
DAY = 86_400.0
START = 1_800_000_000.0
#: Generous: a spawned process imports the application first, and a loaded run is slow. A hang still ends.
PROCESS_DEADLINE_S = 120


class Clock:
    """A clock that moves only when the test moves it."""

    def __init__(self, now: float = START) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


class Instance:
    """An instance on its data directory: its clock, and the server started again on demand."""

    def __init__(self, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.folder = folder
        self.path = folder / ATTEMPTS_FILE
        self.clock = Clock()
        self.awake = Clock(0.0)  # the monotonic clock: only the store's new tries follow it
        self._monkeypatch = monkeypatch
        self._stores: list[AttemptStore] = []
        self.start()

    def start(self) -> None:
        """A server process: nothing in memory, the store on the file."""
        for store in self._stores:
            store.close()
        store = AttemptStore(lambda: self.path, retry_clock=self.awake)
        self._stores.append(store)
        self._monkeypatch.setattr(attempt_store, "STORE", store)

    def limiter(self, name: str = "test", limit: int = LIMIT, window: float = WINDOW, **options) -> StoredWindowLimiter:
        return StoredWindowLimiter(name, limit, window, clock=self.clock, **options)

    def rows(self) -> list[tuple]:
        connection = sqlite3.connect(self.path)
        try:
            return connection.execute("SELECT limiter, key, hits, newest, expires FROM attempt").fetchall()
        finally:
            connection.close()

    def close(self) -> None:
        for store in self._stores:
            store.close()


@pytest.fixture
def instance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    folder = tmp_path / "data"
    folder.mkdir(mode=0o700)
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(folder))
    # The file date the store purges by at an opening is the real one: far behind the injected dates, it purges nothing
    made = Instance(folder, monkeypatch)
    yield made
    made.close()


@pytest.fixture
def warnings(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The store's warnings, by message."""
    seen: list[str] = []
    monkeypatch.setattr(attempt_store.logger, "warning", lambda message, **_fields: seen.append(message))
    return seen


def fill(limiter: SlidingWindowLimiter, key="k", hits: int = LIMIT) -> None:
    for _ in range(hits):
        assert limiter.hit(key).allowed


# =============================================================================
# 1-3. THE DATE, THE RESTART
# =============================================================================


def test_the_time_asleep_counts(instance: Instance) -> None:
    """ATS-001 — contract 1: at the limit, the machine sleeps for the window: the date moves, the monotonic clock does not. The key is free, and one second earlier it is not."""
    print_section("ATS-001: 15 minutes asleep")
    limiter = instance.limiter()
    fill(limiter)
    instance.clock.now += WINDOW - 1
    assert limiter.peek("k") == RateDecision(False, 0, pytest.approx(1.0))
    instance.clock.now += 1
    assert instance.awake.now == 0.0
    assert limiter.peek("k") == RateDecision(True, LIMIT, 0.0)
    print_success("free after 15 minutes of real time")


def test_a_restart_in_the_middle_of_a_wait_keeps_it(instance: Instance) -> None:
    """ATS-002 — contract 2: at the limit, the server starts again five minutes later: refused, with ten minutes left; and a refused hit counts nothing."""
    print_section("ATS-002: a restart in the middle")
    fill(instance.limiter())
    instance.clock.now += 300
    instance.start()
    limiter = instance.limiter()
    assert limiter.hit("k") == RateDecision(False, 0, pytest.approx(600.0))
    assert limiter.count("k") == LIMIT
    assert limiter.peek("another").allowed
    print_success("ten minutes left after the restart")


def test_a_server_off_for_the_whole_wait_starts_free(instance: Instance) -> None:
    """ATS-003 — contract 2: at the limit, the server is off until the window has passed: the key is free at the first call."""
    print_section("ATS-003: off for the whole wait")
    fill(instance.limiter())
    instance.clock.now += WINDOW
    instance.start()
    assert instance.limiter().peek("k") == RateDecision(True, LIMIT, 0.0)
    print_success("free at once")


def test_a_restart_one_hit_short_of_the_limit_gives_no_new_ones(instance: Instance) -> None:
    """ATS-004 — contract 2: nine hits, a restart, one more allowed, then refused: a restart is not worth nine fresh tries."""
    print_section("ATS-004: nine, a restart, one")
    fill(instance.limiter(), hits=LIMIT - 1)
    instance.start()
    limiter = instance.limiter()
    assert limiter.hit("k") == RateDecision(True, 0, 0.0)
    assert not limiter.hit("k").allowed
    print_success("the tenth, then refused")


@pytest.mark.parametrize("restart", [False, True], ids=["same-process", "after-a-restart"])
@pytest.mark.parametrize("operation", ["peek", "hit"])
def test_a_date_set_back_refuses_for_one_window_at_most(instance: Instance, restart: bool, operation: str) -> None:
    """ATS-005 — contract 3: at the limit, the date goes back a day, with or without a restart. The key only gets refusals, one a minute, and is free one window after the change: not a day and a window later."""
    print_section(f"ATS-005: a day back, restart={restart}, refused {operation}s")
    limiter = instance.limiter()
    fill(limiter)
    instance.clock.now -= DAY
    changed = instance.clock.now
    if restart:
        instance.start()
        limiter = instance.limiter()
    ask = getattr(limiter, operation)
    while instance.clock.now < changed + WINDOW:
        decision = ask("k")
        assert not decision.allowed and decision.retry_after == pytest.approx(changed + WINDOW - instance.clock.now)
        instance.clock.now += 60
    assert limiter.peek("k") == RateDecision(True, LIMIT, 0.0)
    print_success("one window from the change")


@pytest.mark.parametrize("restart", [False, True], ids=["same-process", "after-a-restart"])
def test_the_window_runs_from_the_change_for_the_keys_nobody_asks_about(instance: Instance, restart: bool) -> None:
    """ATS-018 — contract 3: the date goes back a day while two keys are at their limit; only the first is asked about then. The second, asked about one window later for the first time, is free: its wait ran from the change, not from the question."""
    print_section(f"ATS-018: a key nobody asks about, restart={restart}")
    limiter = instance.limiter()
    fill(limiter, "asked")
    fill(limiter, "silent")
    instance.clock.now -= DAY
    if restart:
        instance.start()
        limiter = instance.limiter()
    assert not limiter.peek("asked").allowed
    instance.clock.now += WINDOW
    assert limiter.peek("silent").allowed
    print_success("free one window after the change")


def test_a_row_another_process_wrote_before_the_date_went_back_is_corrected_too(instance: Instance) -> None:
    """ATS-006 — contract 3: this process read an earlier date already when a row dated a day ahead arrives from another one: it still waits one window at most."""
    print_section("ATS-006: a row from another process")
    here, ahead = instance.limiter(), instance.limiter()
    here.peek("k")
    ahead._clock = Clock(START + DAY)
    fill(ahead)
    assert here.peek("k").retry_after == pytest.approx(WINDOW)
    instance.clock.now += WINDOW
    assert here.peek("k").allowed
    print_success("corrected when found")


# =============================================================================
# 4. ONE COUNT
# =============================================================================


ROUNDS, PROCESSES, HITS_EACH, SHARED_LIMIT = 6, 3, 60, 100


def _hammer(folder: str, barrier, allowed) -> None:
    """In a spawned process: round after round, a new data directory, and hits on one key, all processes together."""
    os.environ["LIBREFOLIO_TEST_MODE"] = "1"
    for round_ in range(ROUNDS):
        os.environ["LIBREFOLIO_TEST_DATA_DIR"] = f"{folder}/{round_}"
        limiter = StoredWindowLimiter("shared", SHARED_LIMIT, WINDOW)
        barrier.wait(PROCESS_DEADLINE_S)
        allowed.put((round_, sum(limiter.hit("k").allowed for _ in range(HITS_EACH))))
    attempt_store.STORE.close()


def test_every_process_shares_one_count_that_outlives_them(instance: Instance, monkeypatch: pytest.MonkeyPatch) -> None:
    """ATS-007 — contracts 2 and 4: three spawned processes make 60 hits each on one key with a limit of 100, six times, each time on a new data directory where they create the file together: 100 allowed in all, every time. This process, started after them, refuses the key."""
    print_section("ATS-007: three processes")
    for round_ in range(ROUNDS):
        (instance.folder / str(round_)).mkdir(mode=0o700)
    context = multiprocessing.get_context("spawn")
    barrier, allowed = context.Barrier(PROCESSES), context.Queue()
    processes = [context.Process(target=_hammer, args=(str(instance.folder), barrier, allowed)) for _ in range(PROCESSES)]
    try:
        for process in processes:
            process.start()
        answers = [allowed.get(timeout=PROCESS_DEADLINE_S) for _ in range(ROUNDS * PROCESSES)]
        for process in processes:
            process.join(PROCESS_DEADLINE_S)
    finally:
        for process in processes:
            if process.is_alive():
                process.kill()
                process.join()
    totals = [sum(count for of, count in answers if of == round_) for round_ in range(ROUNDS)]
    assert totals == [SHARED_LIMIT] * ROUNDS, totals
    instance.path = instance.folder / "0" / ATTEMPTS_FILE
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(instance.path.parent))  # its instance key too
    instance.start()
    assert not StoredWindowLimiter("shared", SHARED_LIMIT, WINDOW).peek("k").allowed
    print_success(f"{SHARED_LIMIT} allowed in all, {ROUNDS} times, and refused afterwards")


@pytest.mark.parametrize("stored", [True, False], ids=["file", "memory"])
def test_one_decision_leaves_no_room_between_the_look_and_the_count(instance: Instance, monkeypatch: pytest.MonkeyPatch, stored: bool) -> None:
    """ATS-008 — contract 4: eight threads each look at two limiters and count on the second only when both allow, the first's last unit being taken by whoever passes. Exactly one passes, on the file and in memory."""
    print_section(f"ATS-008: one decision, stored={stored}")
    if not stored:
        monkeypatch.setattr(attempt_store, "STORE", AttemptStore(None))
    first, second = instance.limiter("first", 1), instance.limiter("second", 100)
    barrier, passed = threading.Barrier(8, timeout=30), []

    def decision() -> bool:
        if not (first.peek("k").allowed and second.peek("k").allowed):
            return False
        second.hit("k")
        first.hit("k")
        return True

    def ask() -> None:
        barrier.wait()
        passed.append(one_decision(decision))

    interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        threads = [threading.Thread(target=ask) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(30)
    finally:
        sys.setswitchinterval(interval)
    assert sorted(passed) == [False] * 7 + [True]
    assert second.count("k") == 1
    print_success("one of eight")


# =============================================================================
# 5. A FILE THAT CANNOT BE USED
# =============================================================================


def _in_its_place(instance: Instance, kind: str) -> None:
    if kind == "folder":
        instance.path.mkdir()
    elif kind == "link":
        target = instance.folder / "elsewhere.sqlite3"
        sqlite3.connect(target).close()
        instance.path.symlink_to(target)
    elif kind == "dangling-link":
        instance.path.symlink_to(instance.folder / "nowhere.sqlite3")
    else:
        instance.folder.chmod(0o500)


@pytest.mark.parametrize("kind", ["folder", "link", "dangling-link", "read-only-folder"])
def test_an_unusable_file_counts_in_memory_and_is_tried_again(instance: Instance, warnings: list[str], kind: str) -> None:
    """ATS-009 — contract 5: something else stands in the file's place, or nothing can be written there. The limit holds all the same, with one warning for all the calls, and nothing in its place is touched. Once the way is clear and the pause is over, the file is used; the key refused meanwhile stays refused, and a new key is counted in the file."""
    if kind == "read-only-folder" and os.geteuid() == 0:
        pytest.skip("root writes everywhere")
    print_section(f"ATS-009: {kind}")
    _in_its_place(instance, kind)
    limiter = instance.limiter()
    fill(limiter)
    assert not limiter.hit("k").allowed and limiter.peek("other").allowed
    assert len(warnings) == 1, warnings
    if kind == "read-only-folder":
        instance.folder.chmod(0o700)
    elif kind == "folder":
        assert not any(instance.path.iterdir())
        instance.path.rmdir()
    else:
        assert instance.path.is_symlink() and not (instance.folder / "nowhere.sqlite3").exists()
        instance.path.unlink()
    limiter.hit("other")
    assert not instance.path.exists(), "not before the pause is over"
    instance.awake.now += RETRY_SECONDS
    assert not limiter.hit("k").allowed, "refused in memory: refused still"
    assert limiter.hit("new").allowed
    assert len(instance.rows()) == 1
    instance.clock.now += WINDOW
    assert limiter.peek("k").allowed
    assert len(warnings) == 1, warnings
    print_success("in memory, one warning, then the file")


@pytest.mark.parametrize("damage", ["not-sqlite", "torn", "one-page"])
def test_a_damaged_file_is_replaced(instance: Instance, warnings: list[str], damage: str) -> None:
    """ATS-010 — contract 5: at a start the file is not SQLite, or its pages are torn, or only one of them, which nothing but a check finds: an empty one takes its place, with a warning, and counts at once."""
    print_section(f"ATS-010: {damage}")
    limiter = instance.limiter()
    for index in range(300):
        limiter.hit(f"k{index}")
    attempt_store.STORE.close()
    if damage == "not-sqlite":
        instance.path.write_bytes(b"not a database at all" * 100)
    else:
        content = bytearray(instance.path.read_bytes())
        first_torn = 4096 if damage == "torn" else len(content) - 4096
        content[first_torn:] = b"\xa5" * (len(content) - first_torn)
        instance.path.write_bytes(content)
    instance.start()
    limiter = instance.limiter()
    fill(limiter)
    assert not limiter.hit("k").allowed
    assert len(instance.rows()) == 1 and len(warnings) == 1, warnings
    print_success("an empty file in its place")


def test_a_file_that_breaks_while_it_is_used_loses_no_decision(instance: Instance, warnings: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """ATS-011 — contract 5: the disk fills between two counts of one decision: the decision runs again in memory and both limiters count it, once each."""
    print_section("ATS-011: a failure halfway")
    first, second = instance.limiter("first"), instance.limiter("second")
    first.hit("k")
    write = StoredWindowLimiter._write

    def full(self, *arguments) -> None:
        if self._name == "second":
            raise sqlite3.OperationalError("database or disk is full")
        write(self, *arguments)

    monkeypatch.setattr(StoredWindowLimiter, "_write", full)

    def both() -> list[bool]:
        return [first.hit("k").allowed, second.hit("k").allowed]

    assert one_decision(both) == [True, True]
    assert (first.count("k"), second.count("k")) == (1, 1), "in memory, once each"
    instance.awake.now += RETRY_SECONDS
    assert first.count("k") == 1, "the half already written was rolled back: the file still has the first hit alone"
    assert len(warnings) == 1
    print_success("rolled back, then counted in memory")


# =============================================================================
# 6. WHAT THE FILE HOLDS
# =============================================================================


def test_the_file_holds_nothing_readable(instance: Instance) -> None:
    """ATS-012 — contract 6: after hits by name and address, by mailbox and by number, neither the file nor its journal holds any of them; two limiters give one mailbox two different keys; the file is the owner's alone, under the umask 022."""
    print_section("ATS-012: nothing readable")
    before = os.umask(0o022)
    try:
        by_pair, by_mailbox = instance.limiter("pair"), instance.limiter("mailbox")
        by_pair.hit(("alice", "203.0.113.7"))
        by_pair.hit("mallory@example.com")
        by_mailbox.hit("mallory@example.com")
        by_mailbox.hit(None)
        by_mailbox.hit(42)
    finally:
        os.umask(before)
    content = b"".join(path.read_bytes() for path in instance.folder.glob(f"{ATTEMPTS_FILE}*"))
    for text in (b"alice", b"203.0.113.7", b"mallory", b"example.com"):
        assert text not in content, text
    keys = [row[1] for row in instance.rows()]
    assert len(set(keys)) == 5 and {len(key) for key in keys} == {16}
    for path in instance.folder.glob(f"{ATTEMPTS_FILE}*"):
        assert stat.S_IMODE(path.stat().st_mode) == 0o600, path.name
    print_success("five keys of 16 bytes, mode 600")


def test_expired_rows_leave_the_file(instance: Instance) -> None:
    """ATS-013 — contract 6: a hit of any key takes out the rows whose last hit left the window, of the other limiters too, and so does an opening."""
    print_section("ATS-013: expired rows")
    limiter, other = instance.limiter("one"), instance.limiter("other")
    other.hit("old")
    limiter.hit("old")
    instance.clock.now += WINDOW
    limiter.hit("new")
    assert len(instance.rows()) == 1
    long_ago = instance.limiter("ancient")
    long_ago._clock = Clock(1_000.0)
    long_ago.hit("k")
    instance.start()
    instance.limiter("one").peek("new")
    assert len(instance.rows()) == 1
    print_success("gone at the next hit, or at an opening")


# =============================================================================
# 7-8. THE BOUND, THE SAME ANSWERS
# =============================================================================


@pytest.mark.parametrize("max_keys", [5, 300])
def test_a_spray_frees_no_heavier_key(instance: Instance, max_keys: int) -> None:
    """ATS-014 — contract 7: a key at its limit and one a hit short outlive three times ``max_keys`` fresh keys; the keys are never more than ``max_keys``, and the newest is always there."""
    print_section(f"ATS-014: a spray over {max_keys} keys")
    limiter = instance.limiter(max_keys=max_keys)
    fill(limiter, "locked")
    fill(limiter, "short", LIMIT - 1)
    for index in range(3 * max_keys):
        instance.clock.now += 0.001
        limiter.hit(f"fresh-{index}")
        assert limiter.count(f"fresh-{index}") == 1
        assert len(limiter) <= max_keys
    assert not limiter.peek("locked").allowed
    assert limiter.peek("short").remaining == 1
    print_success("both still there")


def test_room_is_made_from_the_lightest_keys_alone(instance: Instance) -> None:
    """ATS-019 — contract 7: 300 keys, one with a single hit and the others with two: a new key takes the place of the light one, and of no other, though an eviction may take several keys at once."""
    print_section("ATS-019: one light key")
    limiter = instance.limiter(max_keys=300)
    limiter.hit("light")
    for index in range(299):
        fill(limiter, f"heavy-{index}", 2)
    limiter.hit("new")
    assert len(limiter) == 300
    assert (limiter.count("light"), limiter.count("new")) == (0, 1)
    print_success("the light one alone")


def test_a_key_weighs_only_its_hits_in_the_window(instance: Instance) -> None:
    """ATS-015 — contract 7: an old key with nine hits, eight of them expired, weighs one: it goes before a newer key with two."""
    print_section("ATS-015: the weight")
    limiter = instance.limiter(max_keys=2)
    fill(limiter, "old", 8)
    instance.clock.now += WINDOW - 1
    limiter.hit("old")
    instance.clock.now += 1
    fill(limiter, "newer", 2)
    limiter.hit("newest")
    assert (limiter.count("old"), limiter.count("newer"), limiter.count("newest")) == (0, 2, 1)
    print_success("the expired hits weigh nothing")


def test_it_answers_as_the_limiter_in_memory(instance: Instance) -> None:
    """ATS-016 — contract 8: 1500 random calls — hits, hits taken back, looks, counts, resets, limits of their own, a clock that moves on or stands still, a restart now and then — get the same answers from the stored limiter and from one in memory. (The date set back is ATS-005 and ATS-006: there the two may differ on a hit that had expired and is inside the window again, which the one in memory has forgotten.)"""
    print_section("ATS-016: call by call")
    dice = random.Random(20261223)
    reference = SlidingWindowLimiter(4, 60.0, clock=instance.clock)
    stored = instance.limiter(limit=4, window=60.0)
    counted: list[tuple[object, float]] = []
    for step in range(1500):
        instance.clock.now += dice.choice([0.0, 0.5, 3.0, 20.0, 61.0])
        if dice.random() < 0.02:
            instance.start()
            stored = instance.limiter(limit=4, window=60.0)
        if counted and dice.random() < 0.2:
            key, moment = counted.pop(dice.randrange(len(counted)))
            for limiter in (reference, stored):
                limiter.take_back(key, moment)
            assert stored.count(key) == reference.count(key), f"step {step}: take_back({key!r}, {moment})"
        key = dice.choice(["a", "b", ("a", "b"), None, 7])
        operation = dice.choice(["hit", "hit", "hit", "peek", "count", "reset"])
        options = {"limit": dice.choice([1, 2, 6])} if operation in ("hit", "peek") and dice.random() < 0.3 else {}
        expected, answer = (getattr(limiter, operation)(key, **options) for limiter in (reference, stored))
        assert answer == expected, f"step {step}: {operation}({key!r}, {options})"
        if operation == "hit" and answer.allowed:
            assert answer.counted_at == expected.counted_at == instance.clock.now
            counted.append((key, answer.counted_at))
        assert len(stored) == len(reference), f"step {step}"
    print_success("1500 equal answers")


def test_a_hit_counted_in_memory_is_taken_back_once_the_file_is_there(instance: Instance) -> None:
    """ATS-023 — contracts 5 and 8: two hits counted while the file could not be used; one is taken back when it can: the memory gives it up, so the limit has that place again, and a hit of the file is taken back there."""
    print_section("ATS-023: counted in memory, taken back later")
    _in_its_place(instance, "folder")
    limiter = instance.limiter(limit=2)
    moment = limiter.hit("k").counted_at
    assert limiter.hit("k").allowed and not limiter.peek("k").allowed
    instance.path.rmdir()
    instance.awake.now += RETRY_SECONDS
    assert not limiter.peek("k").allowed, "barrier: refused by the memory, the file open"
    limiter.take_back("k", moment)
    stored = limiter.hit("k")
    assert stored.allowed and len(instance.rows()) == 1
    limiter.take_back("k", stored.counted_at)
    assert instance.rows() == [], "a key left without hits leaves no row"
    print_success("each taken back where it was counted")


def test_one_of_the_hits_of_a_moment_is_taken_back(instance: Instance) -> None:
    """ATS-024 — contract 8: three hits of one moment, as attempts sent together have; one is taken back: two stay in the file, also after a restart."""
    print_section("ATS-024: one of three of the same moment")
    limiter = instance.limiter()
    moments = [limiter.hit("k").counted_at for _ in range(3)]
    assert len(set(moments)) == 1, "barrier: the clock stands still"
    limiter.take_back("k", moments[0])
    assert limiter.count("k") == 2
    instance.start()
    assert instance.limiter().count("k") == 2
    print_success("two left")


def test_clear_forgets_one_limiter(instance: Instance) -> None:
    """ATS-017 — contract 8: ``clear`` and ``reset`` leave the other limiters' counts alone, and hold after a restart."""
    print_section("ATS-017: clear and reset")
    one, two = instance.limiter("one"), instance.limiter("two")
    for limiter in (one, two):
        limiter.hit("a")
        limiter.hit("b")
    one.clear()
    two.reset("a")
    instance.start()
    one, two = instance.limiter("one"), instance.limiter("two")
    assert (one.count("a"), one.count("b"), two.count("a"), two.count("b")) == (0, 0, 0, 1)
    print_success("only what was asked")


# =============================================================================
# 9. THE APP'S LIMITS
# =============================================================================


#: The modules that limit the sign-in, with a password or with a provider, and the emails.
_LIMITING_MODULES = (login_throttle, oidc_identity, delivery, flows, verification, email_change)


def _limiters_of(module: ModuleType) -> dict[str, SlidingWindowLimiter]:
    return {f"{module.__name__}.{name}": value for name, value in vars(module).items() if isinstance(value, SlidingWindowLimiter) and name.isupper()}


def test_every_sign_in_and_email_limit_is_stored_under_a_name_of_its_own() -> None:
    """ATS-020 — contract 9: the limiters of the sign-in and of the emails are all stored, and no two share a name, which would add up their counts."""
    print_section("ATS-020: the app's limiters")
    assert [module.__name__ for module in _LIMITING_MODULES if not _limiters_of(module)] == [], "a module without a limiter: the list above is old"
    limiters = {name: limiter for module in _LIMITING_MODULES for name, limiter in _limiters_of(module).items()}
    assert [name for name, limiter in limiters.items() if not isinstance(limiter, StoredWindowLimiter)] == []
    stored_as = [limiter._name for limiter in {id(limiter): limiter for limiter in limiters.values()}.values()]
    assert sorted(stored_as) == sorted(set(stored_as)), "two limits under one name"
    print_success(f"{len(stored_as)}, each with its name")


def test_a_restart_does_not_let_a_refused_sign_in_back_in(instance: Instance, monkeypatch: pytest.MonkeyPatch) -> None:
    """ATS-021 — contract 9: ten failed sign-ins, a restart: the app's own limit still refuses the pair, and not the same name from another address."""
    print_section("ATS-021: the sign-in after a restart")
    monkeypatch.setenv("LIBREFOLIO_LOGIN_LIMIT", "on")
    for _ in range(10):
        assert login_throttle.check_password("alice", "203.0.113.7", lambda: False) is False
    instance.start()
    refused = login_throttle.refusal("alice", "203.0.113.7")
    assert refused is not None and 0 < refused.retry_after <= login_throttle.LOGIN_BY_IDENTIFIER.window_seconds
    assert login_throttle.refusal("alice", "203.0.113.8") is None
    assert {row[0] for row in instance.rows()} == {"login.identifier", "login.address"}
    print_success("still refused")


@pytest.mark.asyncio
async def test_registrations_in_parallel_get_one_last_email(instance: Instance, monkeypatch: pytest.MonkeyPatch) -> None:
    """ATS-022 — contracts 4 and 9: one activation email left for an address and eight registrations from it at once: one gets it, the others are told how long to wait."""
    print_section("ATS-022: the last email")
    monkeypatch.setenv("LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS", "1")
    verdicts = await asyncio.gather(*(verification.registration_email_verdict("203.0.113.7") for _ in range(8)))
    assert sorted(verdict.allowed for verdict in verdicts) == [False] * 7 + [True]
    assert all(verdict.retry_after > 0 for verdict in verdicts if not verdict.allowed)
    print_success("one of eight")
