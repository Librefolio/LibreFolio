"""The commands that write the database's schema take the lock a server's start takes (release 1.5).

A server that starts holds ``<db file name>.migrate.lock``, beside the database, while it creates or migrates it
(``test_database_bootstrap_concurrency.py``). ``dev.py db upgrade``, ``db downgrade`` and ``db create-clean``, and the test
runner's creation of its database, did not look at it: they could delete or migrate the file under a server that had not
opened its port yet. The contract pinned here, on the lock file alone:

(1) ``db upgrade`` waits for it: a line that starts with «⏳», no Alembic; then it upgrades.
(2) ``db create-clean`` refuses: exit 1, «❌ Nothing deleted: another LibreFolio process is creating or migrating this
    database», what to do after «👉», the command to run again alone on the next line, not a byte changed.
(3) ``db downgrade`` refuses the same way: «❌ Nothing rolled back: …».
(4) With the lock free each command works, and leaves the lock free, its file ``0o600`` beside the database.
(5) Their Alembic inherits the lock: it stays taken when ``dev.py`` alone is killed, until that Alembic ends.
(6) A symbolic link in the lock's place stops the command: exit 1, one «❌» line, nothing changed.
(7) Ctrl+C while ``db upgrade`` waits: exit 130, «Interrupted».
(8) The runner's ``_db_create_body`` refuses in the same words while the lock is taken, deletes under it, and gives it back
    before it starts ``dev.py db upgrade``, which takes it in its turn.

Pure: no lane database, no lane server. (1) to (7) run the real ``dev.py`` through ``_dev_db_lane.Lane``, which checks before
each start that both data directories are inside ``tmp_path``: ``create-clean`` deletes a database. The test holds the lock
itself, as a starting server would. Every wait polls a state against a generous deadline.
"""

from __future__ import annotations

import os
import shlex
import signal
import stat
import sys
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.script import ScriptDirectory

from backend.app.services.platform.readiness import alembic_head_revision
from backend.test_scripts.test_db._dev_db_lane import REPO_ROOT, SENTINEL, TRACEBACK, Command, Lane, database_at_head, place, revisions
from backend.test_scripts.test_db.test_database_bootstrap_half_made import DEADLINE_SECONDS, _group_runs, _wait_for
from backend.test_scripts.test_utils import print_section, print_success
from scripts import cli_base
from scripts.test_runner import _backend_db as runner_db

fcntl = pytest.importorskip("fcntl", reason="the migration lock is POSIX only")

SOMEBODY_ELSE = "another LibreFolio process is creating or migrating this database"
WHAT_TO_DO = "👉 Wait for it to end, or stop the server that is starting. Then run this again:"


# --------------------------------------------------------------------------
# The lock
# --------------------------------------------------------------------------
def _lock_of(db_path: Path) -> Path:
    return db_path.with_name(f"{db_path.name}.migrate.lock")


def _is_free(lock_path: Path) -> bool:
    """Whether nobody holds the lock: a file that does not exist is held by nobody."""
    if not lock_path.exists():
        return True
    descriptor = os.open(lock_path, os.O_RDWR)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    finally:
        os.close(descriptor)
    return True


class StartingServer:
    """The lock as a server's start holds it, until ``release()``."""

    def __init__(self, db_path: Path):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._descriptor: int | None = os.open(_lock_of(db_path), os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(self._descriptor, fcntl.LOCK_EX)

    def release(self) -> None:
        descriptor, self._descriptor = self._descriptor, None
        if descriptor is not None:
            os.close(descriptor)

    def __enter__(self) -> StartingServer:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.release()


# --------------------------------------------------------------------------
# Databases and commands
# --------------------------------------------------------------------------
@pytest.fixture
def lane(tmp_path) -> Iterator[Lane]:
    box = Lane(tmp_path / "lane")
    try:
        yield box
    finally:
        box.close()


@pytest.fixture(scope="module")
def at_head(tmp_path_factory) -> Path:
    """A database at head; copy it, never write it."""
    return database_at_head(tmp_path_factory.mktemp("at_head"))


@pytest.fixture(scope="module")
def previous_revision() -> str:
    revision = ScriptDirectory(str(REPO_ROOT / "backend" / "alembic")).get_revision(alembic_head_revision()).down_revision
    assert isinstance(revision, str), f"PREMISE: the head has one parent: {revision!r}"
    return revision


def _until_it_waits(command: Command, lane: Lane) -> None:
    """Until ``command`` says it waits; fails when it ends or starts Alembic instead."""

    def says_it_waits() -> bool:
        return any(line.startswith("⏳") for line in command.lines)

    _wait_for(lambda: says_it_waits() or command.process.poll() is not None or lane.launched(), "the command to meet the lock")
    assert says_it_waits(), f"it did not wait for the lock (exit {command.process.poll()}, Alembic runs: {len(lane.launched())}):\n{command.output[-3000:]}"
    assert command.process.poll() is None, command.output[-3000:]


def _assert_refused(command: Command, lane: Lane, before: dict[str, bytes | None], nothing: str, *again: str) -> None:
    """Exit 1, nothing done, and three lines: what did not happen and why, what to do, the command alone."""
    assert command.process.returncode == 1, f"exit {command.process.returncode}:\n{command.output[-3000:]}"
    assert lane.snapshot() == before and lane.launched() == [], f"something was done:\n{command.output[-3000:]}"
    said = [line for line in command.lines if line]
    expected = [f"❌ {nothing}: {SOMEBODY_ELSE}", WHAT_TO_DO, shlex.join(["./dev.py", "db", *again])]
    assert expected[0] in said, command.output[-3000:]
    start = said.index(expected[0])
    assert said[start : start + 3] == expected, command.output[-3000:]


# --------------------------------------------------------------------------
# (1), (7) — db upgrade waits
# --------------------------------------------------------------------------
@pytest.mark.parametrize("which", ["path", "configured", "configured-in-test-mode"])
def test_db_upgrade_waits_for_the_lock_then_upgrades(lane, which: str):
    print_section(f"db upgrade while a server starts: {which}")
    db_path = {"path": lane.root / "elsewhere" / "app.db", "configured": lane.prod_db, "configured-in-test-mode": lane.test_db}[which]
    with StartingServer(db_path) as server:
        command = lane.launch("upgrade", *([str(db_path)] if which == "path" else []), test_mode="1" if which == "configured-in-test-mode" else "0")
        _until_it_waits(command, lane)
        assert not db_path.exists() and lane.launched() == [], "it did not wait"

        (lane.work / "released").touch()
        server.release()
        command.finish()

    assert command.process.returncode == 0, command.output[-3000:]
    assert [run["released"] for run in lane.launched()] == [True], "Alembic started while the lock was taken"
    assert revisions(db_path) == [alembic_head_revision()]
    print_success("It waited, then upgraded")


def test_ctrl_c_while_db_upgrade_waits(lane):
    print_section("Ctrl+C while db upgrade waits")
    with StartingServer(lane.prod_db):
        command = lane.launch("upgrade")
        _until_it_waits(command, lane)
        os.killpg(command.process.pid, signal.SIGINT)
        command.finish()

        assert command.process.returncode == 130, command.output[-3000:]
        assert "Interrupted" in command.output and TRACEBACK not in command.output, command.output[-3000:]
        assert lane.launched() == [] and not lane.prod_db.exists()
    print_success("130, Interrupted, nothing done")


# --------------------------------------------------------------------------
# (2), (3) — create-clean and downgrade refuse
# --------------------------------------------------------------------------
@pytest.mark.parametrize("options", [pytest.param([], id="production"), pytest.param(["--test"], id="test")])
def test_db_create_clean_refuses_while_the_lock_is_taken(lane, options: list[str]):
    print_section("db create-clean while a server starts")
    for db_path in (lane.prod_db, lane.test_db):
        place(db_path, SENTINEL)
    before = lane.snapshot()

    with StartingServer(lane.test_db if options else lane.prod_db):
        command = lane.run("create-clean", *options)

    _assert_refused(command, lane, before, "Nothing deleted", "create-clean", *options)
    print_success("Refused, not a byte changed, the command to run again on its line")


@pytest.mark.parametrize("folder", ["elsewhere", "a folder with spaces"])
def test_db_downgrade_refuses_while_the_lock_is_taken(lane, at_head, folder: str):
    print_section("db downgrade while a server starts")
    db_path = place(lane.data / folder / "app.db", at_head)
    before = lane.snapshot()

    with StartingServer(db_path):
        command = lane.run("downgrade", str(db_path))

    _assert_refused(command, lane, before, "Nothing rolled back", "downgrade", str(db_path))
    print_success("Refused, not a byte changed, the command to run again on its line")


# --------------------------------------------------------------------------
# (4) — the lock is free
# --------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("arguments", "database"),
    [
        pytest.param(["upgrade", "{db}"], "elsewhere", id="upgrade-path"),
        pytest.param(["upgrade"], "prod", id="upgrade-configured"),
        pytest.param(["downgrade", "{db}"], "elsewhere", id="downgrade-path"),
        pytest.param(["create-clean"], "prod", id="create-clean"),
        pytest.param(["create-clean", "--test"], "test", id="create-clean-test"),
    ],
)
def test_with_the_lock_free_each_command_works_and_gives_it_back(lane, at_head, previous_revision, arguments: list[str], database: str):
    print_section(f"db {arguments[0]} with nobody around")
    db_path = {"prod": lane.prod_db, "test": lane.test_db, "elsewhere": lane.data / "elsewhere" / "app.db"}[database]
    if arguments[0] == "downgrade":
        place(db_path, at_head)
    elif arguments[0] == "create-clean":
        place(db_path, SENTINEL)

    command = lane.run(*(argument.format(db=db_path) for argument in arguments))

    assert command.process.returncode == 0, command.output[-3000:]
    assert revisions(db_path) == [previous_revision if arguments[0] == "downgrade" else alembic_head_revision()]
    lock = _lock_of(db_path)
    assert lock.is_file() and not lock.is_symlink(), f"it never took the lock: no file at {lock}"
    assert stat.S_IMODE(lock.stat().st_mode) == 0o600, oct(stat.S_IMODE(lock.stat().st_mode))
    assert _is_free(lock)
    print_success("Done, the lock free, 0o600 beside the database")


# --------------------------------------------------------------------------
# (5) — Alembic inherits the lock
# --------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["upgrade", "downgrade", "create-clean"])
def test_an_alembic_that_outlives_dev_py_keeps_the_lock(lane, at_head, previous_revision, name: str):
    print_section(f"db {name}: dev.py killed, its Alembic goes on")
    db_path = lane.prod_db
    if name != "upgrade":
        place(db_path, at_head)
    lane.hold()
    command = lane.launch(name, *([] if name == "create-clean" else [str(db_path)]))
    _wait_for(lambda: lane.launched() or command.process.poll() is not None, "Alembic to start")
    assert command.process.poll() is None, command.output[-3000:]

    os.kill(command.process.pid, signal.SIGKILL)
    command.process.wait()
    assert _group_runs(command.process.pid), "PREMISE: Alembic outlives dev.py"
    assert not _is_free(_lock_of(db_path)), "the lock is free while Alembic still runs"

    lane.let_go()
    _wait_for(lambda: not _group_runs(command.process.pid), "the orphaned Alembic to end")
    assert _is_free(_lock_of(db_path))
    assert revisions(db_path) == [previous_revision if name == "downgrade" else alembic_head_revision()], command.output[-3000:]
    print_success("Taken until Alembic ended")


# --------------------------------------------------------------------------
# (6) — a symbolic link in the lock's place
# --------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["upgrade", "downgrade", "create-clean"])
def test_a_symbolic_link_in_the_lock_s_place_stops_the_command(lane, at_head, name: str):
    print_section(f"db {name}: the lock is a symbolic link")
    place(lane.prod_db, at_head)
    target = lane.root / "somebody-s-file"
    target.write_text("not a lock\n", encoding="utf-8")
    target.chmod(0o640)
    _lock_of(lane.prod_db).symlink_to(target)
    before = lane.snapshot()

    command = lane.run(name, *([] if name == "create-clean" else [str(lane.prod_db)]))

    assert command.process.returncode == 1, f"exit {command.process.returncode}:\n{command.output[-3000:]}"
    assert lane.snapshot() == before and lane.launched() == [], f"something was done:\n{command.output[-3000:]}"
    assert (_lock_of(lane.prod_db).readlink(), target.read_text(encoding="utf-8"), stat.S_IMODE(target.stat().st_mode)) == (target, "not a lock\n", 0o640)
    assert len([line for line in command.lines if line.startswith("❌")]) == 1 and TRACEBACK not in command.output, command.output[-3000:]
    print_success("One ❌ line, nothing changed")


# --------------------------------------------------------------------------
# (8) — the runner
# --------------------------------------------------------------------------
class RunnerCreation:
    """``_db_create_body`` on a database of the test, its neighbours stood in for; whether the lock was free at each step."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        self.db_path = place(tmp_path / "test-data" / "sqlite" / "app.db", SENTINEL)
        self.commands: list[list[str]] = []
        self.free_at: dict[str, bool] = {}
        self.file_stores_cleared = False
        unlink = Path.unlink

        def recording_unlink(path: Path, *args: object, **kwargs: object) -> None:
            if path == self.db_path:
                self.free_at["delete"] = _is_free(_lock_of(self.db_path))
            unlink(path, *args, **kwargs)

        def run_command(command: list[str], *_args: object, **_kwargs: object) -> bool:
            self.free_at["upgrade"] = _is_free(_lock_of(self.db_path))
            self.commands.append(command)
            self.db_path.write_bytes(b"a new database\n")
            return True

        monkeypatch.setattr(runner_db, "setup_test_database", lambda: self.db_path)
        monkeypatch.setattr(runner_db, "get_test_db_path", lambda: self.db_path)
        monkeypatch.setattr(runner_db, "_reset_test_file_store", lambda: setattr(self, "file_stores_cleared", True))
        monkeypatch.setattr(runner_db, "run_command", run_command)
        monkeypatch.setattr(cli_base, "get_test_server_port", lambda: 6199)
        monkeypatch.setattr(cli_base, "check_server_running", lambda *_args, **_kwargs: True)
        monkeypatch.setattr(Path, "unlink", recording_unlink)


@pytest.fixture
def creation(monkeypatch, tmp_path) -> RunnerCreation:
    return RunnerCreation(monkeypatch, tmp_path)


def test_the_runner_leaves_the_database_alone_while_the_lock_is_taken(creation, capsys):
    print_section("The runner's db create while a server starts")
    with StartingServer(creation.db_path) as server:
        # A body that waits instead of refusing would wait for this very test: the timer lets it go on, and fail below
        rescue = threading.Timer(DEADLINE_SECONDS, server.release)
        rescue.daemon = True
        rescue.start()
        try:
            created = runner_db._db_create_body()
        finally:
            rescue.cancel()

    assert creation.db_path.read_bytes() == SENTINEL, "the database was replaced while a server was creating it"
    assert created is False and creation.commands == [] and not creation.file_stores_cleared
    assert f"Nothing deleted: {SOMEBODY_ELSE}" in capsys.readouterr().out
    print_success("Refused, nothing deleted, nothing launched")


def test_the_runner_deletes_under_the_lock_and_gives_it_back_before_the_upgrade(creation):
    print_section("The runner's db create with nobody around")
    assert runner_db._db_create_body() is True

    assert creation.commands == [[sys.executable, "dev.py", "db", "upgrade", str(creation.db_path)]]
    assert creation.free_at["upgrade"], "dev.py db upgrade would wait for its own caller for ever"
    assert not creation.free_at["delete"], "the database was deleted without the lock"
    print_success("Taken to delete, given back to upgrade")
