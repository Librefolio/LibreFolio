"""``dev.py db`` without a path names, checks and replaces the database its commands open (release 1.5).

What ``dev.py`` launches opens the configured database: the TEST one when ``LIBREFOLIO_TEST_MODE`` is on (``switch_on``),
otherwise the production one. ``dev.py`` chose by its ``--test`` option alone: in a shell with the variable on,
``db upgrade`` said it upgraded the production database while Alembic upgraded the test one, looked at the production
server's port, and ``db create-clean`` DELETED the production database, then migrated the test one.

The contract, for ``check``, ``check --integrity``, ``currencies``, ``current``, ``migrate``, ``upgrade``, ``downgrade`` and
``create-clean``: the database printed is the one opened, whatever the variable holds, and the other one is never touched.
The four that refuse to work under a running server look at the port of the server that has that database.

A value may come from the shell or from the project's ``.env``. The shell wins, in ``dev.py`` and in what it launches: left
alone, ``pipenv run`` loads ``.env`` over the shell, so when the two differed ``dev.py`` named, and ``create-clean`` deleted,
one database, and Alembic opened the other.

Pure: no lane database, no lane server. What ``dev.py`` says, and the port it looks at, are read in this process, with
nothing launched (``DevPy``); that it works on the right database, by running the real ``dev.py`` and Alembic
(``_dev_db_lane.Lane``, which keeps ``db migrate`` from writing a revision into the repository). Either way
``Lane.environment`` checks first that both data directories are inside ``tmp_path``: ``create-clean`` deletes a database.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from unittest import mock

import pytest
from alembic.script import ScriptDirectory

import dev
from backend.app.services.platform.readiness import alembic_head_revision
from backend.test_scripts.test_db._dev_db_lane import ANSI, REPO_ROOT, SENTINEL, Command, Lane, database_at_head, place, revisions
from backend.test_scripts.test_utils import print_section, print_success

READING = {"check": ["check"], "check-integrity": ["check", "--integrity"], "currencies": ["currencies"], "current": ["current"]}
#: The ones that refuse to work under a running server.
GUARDED = {"migrate": ["migrate", "a new column"], "upgrade": ["upgrade"], "downgrade": ["downgrade"], "create-clean": ["create-clean"]}
#: ``LIBREFOLIO_TEST_MODE`` -> whether it is on. None: the variable is not there.
MODES = {"absent": (None, False), "zero": ("0", False), "empty": ("", False), "one": ("1", True), "true": ("true", True)}

every_command = pytest.mark.parametrize("arguments", [pytest.param(value, id=name) for name, value in (READING | GUARDED).items()])
guarded_command = pytest.mark.parametrize("arguments", [pytest.param(value, id=name) for name, value in GUARDED.items()])
both_modes = pytest.mark.parametrize(("variable", "is_test"), [pytest.param(*MODES[name], id=name) for name in ("absent", "one")])


@pytest.fixture
def lane(tmp_path) -> Iterator[Lane]:
    box = Lane(tmp_path / "lane")
    try:
        yield box
    finally:
        box.close()


class DevPy:
    """``dev.py`` in this process, on a lane's directories; the programs it launches are recorded, and succeed unrun."""

    def __init__(self, lane: Lane, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
        self._lane, self._monkeypatch, self._capsys = lane, monkeypatch, capsys
        self.launched: list[list[str]] = []
        self.output = ""

    def run(self, *arguments: str, test_mode: str | None) -> int:
        def record(command: list[str], *_args: object, **_kwargs: object) -> subprocess.CompletedProcess:
            self.launched.append(command)
            return subprocess.CompletedProcess(command, 0)

        environment = self._lane.environment(test_mode)
        with mock.patch.dict(os.environ, environment, clear=True), self._monkeypatch.context() as patch:
            patch.setattr(subprocess, "run", record)
            patch.setattr(sys, "argv", ["dev.py", "db", *arguments])
            self._capsys.readouterr()
            exit_code = dev.main()
            self.output = ANSI.sub("", self._capsys.readouterr().out)
        return exit_code


@pytest.fixture
def dev_py(lane, monkeypatch, capsys) -> DevPy:
    return DevPy(lane, monkeypatch, capsys)


@pytest.fixture(scope="module")
def at_head(tmp_path_factory) -> Path:
    """A database at head; copy it, never write it."""
    return database_at_head(tmp_path_factory.mktemp("at_head"))


def _databases(lane: Lane, is_test: bool) -> tuple[Path, Path]:
    """The database the commands must work on, and the other one."""
    return (lane.test_db, lane.prod_db) if is_test else (lane.prod_db, lane.test_db)


def _prepare(right: Path, other: Path, name: str, at_head: Path) -> None:
    """What ``db <name>`` needs to succeed on ``right``; ``other`` is not a SQLite file: a command that opens it fails."""
    if name != "upgrade":
        place(right, SENTINEL if name == "create-clean" else at_head)
    place(other, SENTINEL)


def _assert_it_worked_on(right: Path, other: Path, name: str, command: Command) -> None:
    head = alembic_head_revision()
    assert other.exists(), f"the other database was DELETED:\n{command.output[-3000:]}"
    assert other.read_bytes() == SENTINEL, "the other database was written"
    assert command.process.returncode == 0, f"exit {command.process.returncode}:\n{command.output[-3000:]}"
    assert revisions(right) == [ScriptDirectory(str(REPO_ROOT / "backend" / "alembic")).get_revision(head).down_revision if name == "downgrade" else head]


@every_command
@pytest.mark.parametrize(("variable", "is_test"), [pytest.param(*mode, id=name) for name, mode in MODES.items()])
def test_the_command_names_the_database_it_opens(lane, dev_py, arguments: list[str], variable: str | None, is_test: bool):
    print_section(f"db {arguments[0]}, LIBREFOLIO_TEST_MODE={variable!r}: the database named")
    right, other = _databases(lane, is_test)
    for db_path in (right, other):
        place(db_path, SENTINEL)

    exit_code = dev_py.run(*arguments, test_mode=variable)

    assert other.exists(), f"the other database was DELETED:\n{dev_py.output}"
    assert other.read_bytes() == SENTINEL
    assert exit_code == 0 and len(dev_py.launched) == 1, dev_py.output
    assert str(other) not in dev_py.output, f"it names the other database:\n{dev_py.output}"
    assert str(right) in dev_py.output, f"it does not name {right}:\n{dev_py.output}"
    print_success(f"It named {right}")


@every_command
@both_modes
def test_the_command_works_on_that_database(lane, at_head, arguments: list[str], variable: str | None, is_test: bool):
    print_section(f"db {arguments[0]}, LIBREFOLIO_TEST_MODE={variable!r}: the database opened")
    right, other = _databases(lane, is_test)
    _prepare(right, other, arguments[0], at_head)

    command = lane.run(*arguments, test_mode=variable)

    _assert_it_worked_on(right, other, arguments[0], command)
    print_success(f"It worked on {right}")


@pytest.mark.parametrize("variable", ["0", "1"])
def test_create_clean_test_is_the_test_database_whatever_the_variable_holds(lane, variable: str):
    print_section(f"db create-clean --test, LIBREFOLIO_TEST_MODE={variable!r}")
    for db_path in (lane.prod_db, lane.test_db):
        place(db_path, SENTINEL)

    command = lane.run("create-clean", "--test", test_mode=variable)

    assert lane.prod_db.exists() and lane.prod_db.read_bytes() == SENTINEL, command.output[-3000:]
    assert command.process.returncode == 0, command.output[-3000:]
    assert revisions(lane.test_db) == [alembic_head_revision()]
    print_success("The test database made again, the production one untouched")


@guarded_command
@both_modes
def test_the_command_refuses_under_the_server_that_has_that_database(lane, dev_py, arguments: list[str], variable: str | None, is_test: bool):
    print_section(f"db {arguments[0]}, LIBREFOLIO_TEST_MODE={variable!r}: its server runs")
    for db_path in (lane.prod_db, lane.test_db):
        place(db_path, SENTINEL)
    before = lane.snapshot()

    with socket.create_server(("127.0.0.1", lane.test_port if is_test else lane.port)):
        exit_code = dev_py.run(*arguments, test_mode=variable)

    assert lane.snapshot() == before and dev_py.launched == [], f"it went on under the server that has the database:\n{dev_py.output}"
    assert exit_code == 1, dev_py.output
    print_success("Refused, nothing changed")


@guarded_command
@both_modes
def test_the_command_does_not_mind_the_other_server(lane, dev_py, arguments: list[str], variable: str | None, is_test: bool):
    print_section(f"db {arguments[0]}, LIBREFOLIO_TEST_MODE={variable!r}: the other server runs")
    for db_path in (lane.prod_db, lane.test_db):
        place(db_path, SENTINEL)

    with socket.create_server(("127.0.0.1", lane.port if is_test else lane.test_port)):
        exit_code = dev_py.run(*arguments, test_mode=variable)

    assert exit_code == 0 and len(dev_py.launched) == 1, f"the other database's server stopped it:\n{dev_py.output}"
    print_success("It went on")


# --------------------------------------------------------------------------
# The shell and .env
# --------------------------------------------------------------------------
def _assert_it_said_so(right: Path, other: Path, command: Command) -> None:
    assert str(right) in command.output and str(other) not in command.output, f"what is named is not what was opened:\n{command.output[-3000:]}"


@pytest.mark.parametrize("arguments", [pytest.param(value, id=name) for name, value in (READING | GUARDED).items() if name in ("check-integrity", "current", "upgrade", "create-clean")])
@pytest.mark.parametrize(("shell", "dotenv"), [("0", "1"), ("1", "0")], ids=["shell-0-dotenv-1", "shell-1-dotenv-0"])
def test_the_shell_s_test_mode_wins_over_dotenv(lane, at_head, arguments: list[str], shell: str, dotenv: str):
    print_section(f"db {arguments[0]}, LIBREFOLIO_TEST_MODE={shell} in the shell, {dotenv} in .env")
    right, other = _databases(lane, shell == "1")
    _prepare(right, other, arguments[0], at_head)
    lane.write_dotenv({"LIBREFOLIO_TEST_MODE": dotenv})

    command = lane.run(*arguments, test_mode=shell)

    _assert_it_worked_on(right, other, arguments[0], command)
    _assert_it_said_so(right, other, command)
    print_success(f"It worked on the shell's: {right}")


@pytest.mark.parametrize(
    ("name", "shell"),
    [
        pytest.param("current", {}, id="current"),
        pytest.param("create-clean", {}, id="create-clean"),
        # In a container dev.py launches Alembic itself: no pipenv to load .env for it
        pytest.param("current", {"container": "docker"}, id="current-without-pipenv"),
    ],
)
def test_dotenv_s_test_mode_counts_when_the_shell_has_none(lane, at_head, name: str, shell: dict[str, str]):
    print_section(f"db {name}, LIBREFOLIO_TEST_MODE=1 in .env alone")
    _prepare(lane.test_db, lane.prod_db, name, at_head)
    lane.write_dotenv({"LIBREFOLIO_TEST_MODE": "1"})
    lane.shell = shell

    command = lane.run(name, test_mode=None)

    _assert_it_worked_on(lane.test_db, lane.prod_db, name, command)
    _assert_it_said_so(lane.test_db, lane.prod_db, command)
    print_success("It worked on the test database")


def test_create_clean_test_is_the_test_database_whatever_dotenv_holds(lane, at_head):
    print_section("db create-clean --test, LIBREFOLIO_TEST_MODE=0 in .env")
    _prepare(lane.test_db, lane.prod_db, "create-clean", at_head)
    lane.write_dotenv({"LIBREFOLIO_TEST_MODE": "0"})

    command = lane.run("create-clean", "--test", test_mode=None)

    _assert_it_worked_on(lane.test_db, lane.prod_db, "create-clean", command)
    _assert_it_said_so(lane.test_db, lane.prod_db, command)
    print_success("The test database made again, the production one untouched")


@pytest.mark.parametrize("variable", ["LIBREFOLIO_DATA_DIR", "LIBREFOLIO_TEST_DATA_DIR"])
def test_create_clean_works_in_the_shell_s_folder_not_in_dotenv_s(lane, at_head, variable: str):
    print_section(f"db create-clean, one {variable} in the shell and another in .env")
    is_test = variable == "LIBREFOLIO_TEST_DATA_DIR"
    right = lane.test_db if is_test else lane.prod_db
    elsewhere = lane.data / "dotenv-s"
    other = elsewhere / "sqlite" / "app.db"
    _prepare(right, other, "create-clean", at_head)
    lane.write_dotenv({variable: str(elsewhere)})

    command = lane.run("create-clean", *(["--test"] if is_test else []))

    assert sorted(path.relative_to(elsewhere).as_posix() for path in elsewhere.rglob("*")) == ["sqlite", "sqlite/app.db"], f"something changed in .env's folder:\n{command.output[-3000:]}"
    _assert_it_worked_on(right, other, "create-clean", command)
    _assert_it_said_so(right, other, command)
    print_success("Only the shell's folder changed")
