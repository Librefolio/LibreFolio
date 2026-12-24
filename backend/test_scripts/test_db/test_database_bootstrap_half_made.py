"""``ensure_database_exists`` after a first start killed half way (release 1.5).

The very first start creates the tables in migration 001, which has no guards and is frozen. A process killed meanwhile
leaves some tables and an ``alembic_version`` that exists and is EMPTY: at the next start ``upgrade head`` would fail on the
tables already there, so the bootstrap left the database as it was, for ever. The contract pinned here:

(a) Half-made: ``alembic_version`` exists, is empty, and no table holds a row. The next start makes the database again: one
    revision, the head, and the very schema (``sqlite_master``, name and sql) of a database created from scratch, whatever
    stayed behind (an index, a trigger, a view, an ``_alembic_tmp_*`` table, foreign keys, a name that needs quoting).
(b) Rows of ``global_settings`` do not count when they are the ones the app seeds: a known key, its default value and type,
    ``updated_by_user_id`` NULL; any subset of the keys, any description, any time.
(c) Anything else is somebody's data: the main file stays as it was, byte for byte, the start ends without an error, and one
    warning says why in its ``reason``: ``rows``, ``settings_changed`` or ``unreadable``. Without an ``alembic_version`` table
    the database is not one of these, and stays as it was too.
(d) The same with a real SIGKILL in the middle of the real first start.
(e) Alembic inherits the migration lock: when the process that started it is killed, the next one waits for that Alembic,
    says so in a line whose ``lock`` names the lock file, then finds the head, migrates nothing and empties nothing.
(f) No other child inherits the lock: once ``ensure_database_exists`` returned, a child of that process that lives on does
    not hold it.

Pure: no lane database, no server, no port, no network. The processes are real, as in
``test_database_bootstrap_concurrency.py``: one script written under ``tmp_path`` and run by ``sys.executable``,
``LIBREFOLIO_TEST_MODE`` "0" and ``LIBREFOLIO_DATA_DIR`` a folder of ``tmp_path``. Each process is the leader of its own
session, killed as a group and reaped in a ``finally``, so no Alembic outlives the test. In its own memory it wraps the
bootstrap's ``subprocess.run``, to record each run and, for (e), to hold the real Alembic until the test says so. The lines
read are the JSON ones the app writes on stdout. Every wait polls a state against a generous deadline.
"""

from __future__ import annotations

import contextlib
import json
import os
import signal
import sqlite3
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from backend.app.schemas.settings import GLOBAL_SETTINGS_DEFAULTS
from backend.app.services.platform.readiness import alembic_head_revision
from backend.test_scripts.test_utils import print_section, print_success

fcntl = pytest.importorskip("fcntl", reason="the migration lock is POSIX only")

REPO_ROOT = Path(__file__).resolve().parents[3]

#: The longest one wait may take, imports and an Alembic run included, on a loaded machine.
DEADLINE_SECONDS = 240
#: The lock file beside the database, a literal of the contract.
LOCK_NAME = "app.db.migrate.lock"
#: How many first starts (d) may kill before one is cut inside migration 001: it lasts a few milliseconds.
CUT_ATTEMPTS = 12
FIRST_REVISION = "001_initial"
#: 001's tables up to ``brokers``, one foreign key between them (``user_settings`` to ``users``) and one from the settings.
FIRST_TABLES = ("users", "user_settings", "global_settings", "assets", "brokers")

#: argv: the work folder, this process's name, its role. ``held`` runs its Alembic through ``held.py``; ``spawner`` starts a
#: long-lived child once the bootstrap returned, and waits with it.
CHILD = r"""
import subprocess, sys, types
from pathlib import Path

work, me, role = Path(sys.argv[1]), sys.argv[2], sys.argv[3]

from backend.app.logging_config import configure_logging

configure_logging(enable_file_logging=False)

from backend.app.services.platform import database_bootstrap as boot


def recording_run(cmd, *args, **kwargs):
    with open(work / "runs.log", "a", encoding="utf-8") as record:
        record.write(me + "\n")
    if role == "held":
        cmd = [sys.executable, str(work / "held.py"), str(work), *cmd]
    return subprocess.run(cmd, *args, **kwargs)


boot.subprocess = types.SimpleNamespace(**{**vars(subprocess), "run": recording_run})
boot.ensure_database_exists()

if role == "spawner":
    # close_fds off: the child gets every descriptor this process left inheritable
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(3600)"], close_fds=False)
    (work / "spawned").write_text(str(child.pid), encoding="utf-8")
    child.wait()
"""

#: Alembic's stand-in: says it is alive, waits for ``go``, then becomes the real command.
HELD = r"""
import os, sys, time
from pathlib import Path

work = Path(sys.argv[1])
(work / "alembic.tmp").write_text(str(os.getpid()), encoding="utf-8")
(work / "alembic.tmp").rename(work / "alembic.pid")
while not (work / "go").exists():
    time.sleep(0.02)
os.execvp(sys.argv[2], sys.argv[2:])
"""


# --------------------------------------------------------------------------
# Processes
# --------------------------------------------------------------------------
class Start:
    """One process that starts on a data directory: its exit code and the lines it wrote, readable while it runs."""

    def __init__(self, process: subprocess.Popen, log: Path):
        self.process = process
        self._log = log

    @property
    def output(self) -> str:
        return self._log.read_text(encoding="utf-8", errors="replace")

    def lines(self) -> list[dict]:
        """The structured lines written so far; a line still being written, or not JSON, is left out."""
        found = []
        for text in self.output.splitlines():
            with contextlib.suppress(json.JSONDecodeError):
                line = json.loads(text)
                if isinstance(line, dict):
                    found.append(line)
        return found

    def finish(self) -> Start:
        self.process.wait(timeout=DEADLINE_SECONDS)
        return self


class Sandbox:
    """A work folder, a data directory and the processes started on it."""

    def __init__(self, root: Path):
        self.work = root / "work"
        self.data_dir = root / "data"
        self.db_path = self.data_dir / "sqlite" / "app.db"
        self.lock_path = self.db_path.with_name(LOCK_NAME)
        self.work.mkdir(parents=True)
        self.db_path.parent.mkdir(parents=True)
        (self.work / "child.py").write_text(CHILD, encoding="utf-8")
        (self.work / "held.py").write_text(HELD, encoding="utf-8")
        self._started: list[subprocess.Popen] = []

    def env(self) -> dict[str, str]:
        env = {key: value for key, value in os.environ.items() if not key.startswith(("COVERAGE", "LIBREFOLIO_"))}
        path = os.pathsep.join([str(Path(sys.executable).parent), env.get("PATH", "")])
        return {**env, "LIBREFOLIO_TEST_MODE": "0", "LIBREFOLIO_DATA_DIR": str(self.data_dir), "PYTHONPATH": str(REPO_ROOT), "PATH": path}

    def launch(self, *command: str, name: str) -> Start:
        log = self.work / f"{name}.log"
        with open(log, "w", encoding="utf-8") as stream:
            process = subprocess.Popen(list(command), cwd=REPO_ROOT, env=self.env(), stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        self._started.append(process)
        return Start(process, log)

    def start(self, name: str = "start", role: str = "plain") -> Start:
        return self.launch(sys.executable, str(self.work / "child.py"), str(self.work), name, role, name=name)

    def runs(self) -> list[str]:
        """Which process ran Alembic, once per run."""
        record = self.work / "runs.log"
        return record.read_text(encoding="utf-8").split() if record.exists() else []

    def close(self) -> None:
        for process in self._started:
            _kill_group(process)


def _kill_group(process: subprocess.Popen) -> None:
    """SIGKILL everything in the process's session, orphans included, and wait until nothing of it runs."""
    with contextlib.suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGKILL)
    process.wait()
    _wait_for(lambda: not _group_runs(process.pid), "the killed processes to end")


def _group_runs(pgid: int) -> bool:
    """Whether a process of the group still runs. A zombie does not: an orphan is reaped by whoever adopted it, or never."""
    if not Path("/proc/self/stat").exists():
        try:
            os.killpg(pgid, 0)
        except (ProcessLookupError, PermissionError):
            return False
        return True
    for stat in Path("/proc").glob("[0-9]*/stat"):
        with contextlib.suppress(OSError):
            # After the command's closing parenthesis: state, parent, group
            state, _parent, group = stat.read_text(encoding="utf-8", errors="replace").rpartition(")")[2].split()[:3]
            if int(group) == pgid and state not in ("Z", "X"):
                return True
    return False


def _wait_for(condition: Callable[[], object], what: str, *, every: float = 0.05) -> None:
    deadline = time.monotonic() + DEADLINE_SECONDS
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError(f"timed out waiting for {what}")
        time.sleep(every)


@pytest.fixture
def sandbox(tmp_path) -> Iterator[Sandbox]:
    box = Sandbox(tmp_path / "box")
    try:
        yield box
    finally:
        box.close()


# --------------------------------------------------------------------------
# Databases
# --------------------------------------------------------------------------
def _schema(db_path: Path) -> list[tuple]:
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        return sorted(conn.execute("SELECT type, name, tbl_name, coalesce(sql, '') FROM sqlite_master"))


def _revisions(db_path: Path) -> list[str]:
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        return [row[0] for row in conn.execute("SELECT version_num FROM alembic_version")]


def _peek(db_path: Path) -> tuple[set[str], list[str]] | None:
    """The tables and the revisions, read without writing anything; ``None`` when they cannot be read at this instant."""
    if not db_path.exists():
        return None
    try:
        with contextlib.closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True, timeout=0)) as conn:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")}
            return tables, [row[0] for row in conn.execute("SELECT version_num FROM alembic_version")] if "alembic_version" in tables else []
    except sqlite3.Error:
        return None


@pytest.fixture(scope="module")
def control(tmp_path_factory) -> Iterator[Sandbox]:
    """A database this version creates from scratch, on an empty data directory. Read it, never write it."""
    box = Sandbox(tmp_path_factory.mktemp("control") / "box")
    try:
        start = box.start().finish()
        assert start.process.returncode == 0, start.output[-4000:]
        assert _revisions(box.db_path) == [alembic_head_revision()], "PREMISE: a creation from scratch ends at head"
        yield box
    finally:
        box.close()


@pytest.fixture(scope="module")
def first_migration(tmp_path_factory) -> list[tuple[str, str]]:
    """The statements migration 001 leaves in ``sqlite_master``, in its own order: (the table they are about, the sql)."""
    box = Sandbox(tmp_path_factory.mktemp("first_migration") / "box")
    try:
        run = box.launch(sys.executable, "-m", "alembic", "-c", str(REPO_ROOT / "backend" / "alembic.ini"), "upgrade", FIRST_REVISION, name="alembic").finish()
        assert run.process.returncode == 0, run.output[-4000:]
        with contextlib.closing(sqlite3.connect(box.db_path)) as conn:
            return conn.execute("SELECT tbl_name, sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' AND name <> 'alembic_version' ORDER BY rowid").fetchall()
    finally:
        box.close()


@contextlib.contextmanager
def _half_made(db_path: Path, statements: list[tuple[str, str]], *, version_table: bool = True, instead: dict[str, str] | None = None) -> Iterator[sqlite3.Connection]:
    """Write the database a cut start leaves, with ``statements`` done, and hand it over for what the case adds.

    Closed and quiescent afterwards: a rollback journal, no ``-wal`` beside it, so that only a write changes its bytes.
    ``instead`` replaces the statements about a table with one of the case's own."""
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA journal_mode=DELETE")
        if version_table:
            conn.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL, CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))")
        for table, sql in statements:
            if table not in (instead or {}):
                conn.execute(sql)
        for sql in (instead or {}).values():
            conn.execute(sql)
        yield conn
        conn.commit()
    assert {path.name for path in db_path.parent.iterdir()} == {db_path.name}, "PREMISE: closed, nothing beside the database"


def _until_brokers(statements: list[tuple[str, str]]) -> list[tuple[str, str]]:
    kept = [statement for statement in statements if statement[0] in FIRST_TABLES]
    assert {table for table, _sql in kept} == set(FIRST_TABLES), "PREMISE: 001 creates these tables"
    return kept


def _insert(conn: sqlite3.Connection, table: str) -> None:
    """One row in ``table``: a value in every column that must have one and has no default."""
    columns = {name: 1 if kind == "INTEGER" else "x" for _cid, name, kind, required, default, key in conn.execute(f"PRAGMA table_info({table})") if required and default is None and not key}
    conn.execute(f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})", list(columns.values()))


def _seed(conn: sqlite3.Connection, keys: list[str], **changed: object) -> None:
    """The rows of ``global_settings`` the app writes for ``keys``; ``changed`` replaces columns of the last one."""
    for index, key in enumerate(keys):
        default = GLOBAL_SETTINGS_DEFAULTS[key]
        row = {"key": key, "value": default["value"], "value_type": default["type"], "description": "The words of another release", "updated_at": f"2026-01-02 03:04:{index:02d}.000000", "updated_by_user_id": None}
        if index == len(keys) - 1:
            row |= changed
        conn.execute(f"INSERT INTO global_settings ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", list(row.values()))


def _assert_made_again(sandbox: Sandbox, control: Sandbox, start: Start) -> None:
    assert start.process.returncode == 0, start.output[-4000:]
    assert _revisions(sandbox.db_path) == [alembic_head_revision()], f"not at head:\n{start.output[-4000:]}"
    made, expected = _schema(sandbox.db_path), _schema(control.db_path)
    assert made == expected, f"left behind: {[row[:3] for row in made if row not in expected]}; missing: {[row[:3] for row in expected if row not in made]}"


# --------------------------------------------------------------------------
# (a), (b) — made again
# --------------------------------------------------------------------------
def _nothing_more(conn: sqlite3.Connection) -> None:
    """The cut left tables and nothing else."""


def _leftovers(conn: sqlite3.Connection) -> None:
    conn.execute("CREATE INDEX stray_index ON assets (display_name, id)")
    conn.execute("CREATE TRIGGER stray_trigger AFTER INSERT ON users BEGIN UPDATE assets SET display_name = 'x'; END")
    conn.execute("CREATE VIEW stray_view AS SELECT u.username, s.language FROM users u JOIN user_settings s ON s.user_id = u.id")
    conn.execute("CREATE TRIGGER stray_view_trigger INSTEAD OF DELETE ON stray_view BEGIN DELETE FROM users; END")
    conn.execute("CREATE TABLE _alembic_tmp_brokers (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users (id) ON DELETE CASCADE)")
    conn.execute('CREATE TABLE "x""y" (id INTEGER PRIMARY KEY, parent INTEGER REFERENCES "x""y" (id))')


def _whole_seed(conn: sqlite3.Connection) -> None:
    _seed(conn, list(GLOBAL_SETTINGS_DEFAULTS))


def _older_seed(conn: sqlite3.Connection) -> None:
    _seed(conn, list(GLOBAL_SETTINGS_DEFAULTS)[::2])


@pytest.mark.parametrize(
    ("whole_migration", "add"),
    [
        pytest.param(False, _nothing_more, id="some-tables"),
        pytest.param(True, _nothing_more, id="every-table-of-001"),
        pytest.param(False, _leftovers, id="leftovers"),
        pytest.param(False, _whole_seed, id="seeded-settings"),
        pytest.param(False, _older_seed, id="seeded-by-an-older-release"),
    ],
)
def test_a_half_made_database_is_made_again(sandbox, control, first_migration, whole_migration: bool, add: Callable[[sqlite3.Connection], None]):
    """(a) and (b): the result is the database a creation from scratch gives, with nothing of the first attempt in it."""
    print_section("Half-made database: made again")
    with _half_made(sandbox.db_path, first_migration if whole_migration else _until_brokers(first_migration)) as conn:
        add(conn)
    _assert_made_again(sandbox, control, sandbox.start().finish())
    print_success("At head, the schema of a database created from scratch")


# --------------------------------------------------------------------------
# (c) — left as it was
# --------------------------------------------------------------------------
_SOME_KEYS = list(GLOBAL_SETTINGS_DEFAULTS)[:3]


@pytest.mark.parametrize(
    ("add", "instead", "reason"),
    [
        pytest.param(lambda conn: _insert(conn, "users"), {}, "rows", id="a-user"),
        pytest.param(lambda conn: _insert(conn, "brokers"), {}, "rows", id="a-broker"),
        pytest.param(lambda conn: conn.execute('INSERT INTO "x""y" VALUES (1)'), {'x"y': 'CREATE TABLE "x""y" (id INTEGER)'}, "rows", id="a-row-in-an-unknown-table"),
        pytest.param(lambda conn: _seed(conn, _SOME_KEYS, value="another value"), {}, "settings_changed", id="a-changed-setting"),
        pytest.param(lambda conn: _seed(conn, _SOME_KEYS, value_type="another"), {}, "settings_changed", id="a-setting-of-another-type"),
        pytest.param(lambda conn: _seed(conn, _SOME_KEYS, key="a_key_nobody_knows"), {}, "settings_changed", id="an-unknown-setting"),
        pytest.param(lambda conn: _seed(conn, _SOME_KEYS, updated_by_user_id=1), {}, "settings_changed", id="a-setting-somebody-saved"),
        pytest.param(lambda conn: conn.execute("INSERT INTO global_settings VALUES ('session_ttl_hours', 'x')"), {"global_settings": "CREATE TABLE global_settings (key TEXT PRIMARY KEY, other TEXT)"}, "unreadable", id="settings-without-their-columns"),
    ],
)
def test_a_database_that_holds_anything_else_is_left_as_it_was(sandbox, first_migration, add: Callable[[sqlite3.Connection], None], instead: dict[str, str], reason: str):
    """(c): one row that is not the app's own seed keeps the whole database, and the operator is told why."""
    print_section(f"Half-made database: left as it was ({reason})")
    with _half_made(sandbox.db_path, _until_brokers(first_migration), instead=instead) as conn:
        add(conn)
    before = sandbox.db_path.read_bytes()

    start = sandbox.start().finish()

    assert start.process.returncode == 0, start.output[-4000:]
    assert sandbox.db_path.read_bytes() == before, "the database was written"
    assert sandbox.runs() == [], "Alembic ran on a database to leave alone"
    reasons = [(line["level"], line["reason"]) for line in start.lines() if "reason" in line]
    assert reasons == [("WARNING", reason)], start.output[-4000:]
    print_success("Not a byte changed, and the warning says why")


def test_a_database_without_the_version_table_is_left_as_it_was(sandbox, first_migration):
    """(c): no ``alembic_version`` at all is not what a cut first start leaves, even with every table empty."""
    print_section("Tables without alembic_version: left as they were")
    with _half_made(sandbox.db_path, _until_brokers(first_migration), version_table=False):
        pass
    before = sandbox.db_path.read_bytes()

    start = sandbox.start().finish()

    assert start.process.returncode == 0, start.output[-4000:]
    assert sandbox.db_path.read_bytes() == before, "the database was written"
    assert sandbox.runs() == [], "Alembic ran on a database to leave alone"
    print_success("Not a byte changed")


# --------------------------------------------------------------------------
# (d) — a real cut
# --------------------------------------------------------------------------
def test_a_first_start_killed_while_it_creates_the_tables_is_finished_by_the_next(tmp_path, control):
    """(d): the whole session is killed as soon as three tables are there. The cut must land inside 001, before its
    revision is written; one that landed later proves nothing, and is tried again on a new directory."""
    print_section("First start killed in migration 001")
    landings = []
    for attempt in range(CUT_ATTEMPTS):
        box = Sandbox(tmp_path / f"cut-{attempt}")
        try:
            first = box.start("first")

            def cut_now(box=box, first=first) -> bool:
                seen = _peek(box.db_path)
                return first.process.poll() is not None or (seen is not None and len(seen[0]) >= 3)

            _wait_for(cut_now, "three tables", every=0)
            _kill_group(first.process)
            left = _peek(box.db_path)
            landings.append(left and (len(left[0]), left[1]))
            if left is None or left[1] or "alembic_version" not in left[0] or len(left[0]) < 2:
                continue
            _assert_made_again(box, control, box.start("second").finish())
            print_success(f"Cut at {len(left[0])} tables, attempt {attempt + 1}: the next start finished the job")
            return
        finally:
            box.close()
    pytest.fail(f"PREMISE: no cut landed inside migration 001; (tables, revisions) left by each: {landings}")


# --------------------------------------------------------------------------
# (e), (f) — who holds the lock
# --------------------------------------------------------------------------
def test_an_alembic_that_outlives_its_starter_keeps_the_next_start_waiting(sandbox, control):
    """(e): the starter alone is killed, its Alembic goes on. The second start would find a database half made and take it
    for a dead one's; the lock its Alembic inherited keeps it out until the head is there."""
    print_section("Orphaned Alembic: the next start waits for it")
    alembic_pid = sandbox.work / "alembic.pid"
    first = sandbox.start("first", role="held")
    _wait_for(lambda: alembic_pid.exists() or first.process.poll() is not None, "the first process to start Alembic")
    assert first.process.poll() is None, first.output[-4000:]
    os.kill(first.process.pid, signal.SIGKILL)
    first.process.wait()
    assert _group_runs(first.process.pid), "PREMISE: Alembic outlives the process that started it"

    second = sandbox.start("second")

    def says_it_waits() -> bool:
        return any(Path(str(line["lock"])).name == LOCK_NAME for line in second.lines() if "lock" in line)

    _wait_for(lambda: says_it_waits() or second.process.poll() is not None or "second" in sandbox.runs(), "the second process to meet the lock")
    assert says_it_waits(), f"the second process did not wait for the lock; Alembic was run by {sandbox.runs()}:\n{second.output[-4000:]}"
    assert second.process.poll() is None and sandbox.runs() == ["first"]

    # Stopped while the orphan ends, so that the table below is there before the second process reads the database
    os.kill(second.process.pid, signal.SIGSTOP)
    (sandbox.work / "go").touch()
    _wait_for(lambda: not _group_runs(first.process.pid), "the orphaned Alembic to end")
    assert _revisions(sandbox.db_path) == [alembic_head_revision()], "PREMISE: the orphan finished its job"
    with contextlib.closing(sqlite3.connect(sandbox.db_path)) as conn:
        conn.execute("CREATE TABLE kept_by_the_second_start (id INTEGER)")
    os.kill(second.process.pid, signal.SIGCONT)
    second.finish()

    assert second.process.returncode == 0, second.output[-4000:]
    assert sandbox.runs() == ["first"], "the second process ran Alembic again"
    assert _revisions(sandbox.db_path) == [alembic_head_revision()]
    left = _schema(sandbox.db_path)
    assert [row[1] for row in left if row not in _schema(control.db_path)] == ["kept_by_the_second_start"], "the second process emptied the database"
    print_success("The second start waited, found the head and touched nothing")


def test_a_child_that_lives_on_does_not_hold_the_lock(sandbox):
    """(f): the process that migrated is still there and so is a child it started afterwards; the lock is free."""
    print_section("The migration lock after the bootstrap returned")
    spawned = sandbox.work / "spawned"
    spawner = sandbox.start("spawner", role="spawner")
    _wait_for(lambda: (spawned.exists() and spawned.read_text(encoding="utf-8")) or spawner.process.poll() is not None, "the process to start its child")
    assert spawner.process.poll() is None, spawner.output[-4000:]
    assert sandbox.runs() == ["spawner"], "PREMISE: this process ran Alembic, under the lock"

    descriptor = os.open(sandbox.lock_path, os.O_RDWR)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)  # BlockingIOError: somebody still holds it
    finally:
        os.close(descriptor)
    os.kill(int(spawned.read_text(encoding="utf-8")), 0)  # the child was there all along
    print_success("Free, with the process and its child alive")
