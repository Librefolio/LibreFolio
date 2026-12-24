"""Where the tests of ``dev.py db`` run it: a production and a test data directory inside ``tmp_path``, and stand-ins for
the commands ``dev.py`` launches.

The real ``dev.py`` runs in a process of its own session, killed as a group and reaped by ``Lane.close``. ``db create-clean``
deletes a database, so nothing starts without ``Lane.environment``, which checks first that both data directories it hands
out are inside the lane; the two ports are free ones. No ``.env`` is read, unless a test gives the lane its own with
``write_dotenv``: then the data directories it names, and the file itself, must be inside the lane too.

First on the child's ``PATH`` stand ``pipenv``, ``python`` and ``alembic``. Each records what it was asked to run and then
becomes the real program, once ``let_go`` was called if a test asked it to ``hold``. Except for ``alembic revision``: it
would write a revision into the repository, so ``alembic current`` runs in its place, on the same database. ``pipenv`` first
loads the lane's ``.env`` OVER its environment, as the real ``pipenv run`` does (2026.14.2, ``load_dot_env``), unless
``PIPENV_DONT_LOAD_ENV`` is on.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shlex
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values

from backend.app.services.platform.readiness import alembic_head_revision
from backend.test_scripts.test_db.test_database_bootstrap_half_made import DEADLINE_SECONDS, LOCK_NAME, _kill_group

REPO_ROOT = Path(__file__).resolve().parents[3]
ANSI = re.compile(r"\x1b\[[0-9;]*m")
TRACEBACK = "Traceback (most recent call last)"
#: Not a SQLite file: a command that opens it fails.
SENTINEL = b"a database that must stay as it is\n"

#: argv: the work folder, the program called, its arguments.
LAUNCHER = r"""
import json, os, sys, time
from pathlib import Path

work, program, arguments = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
command = arguments[1:] if program == "pipenv" else [program, *arguments]
with open(work / "launched.log", "a", encoding="utf-8") as record:
    record.write(json.dumps({"command": command, "released": (work / "released").exists()}) + "\n")
if program == "pipenv" and os.environ.get("PIPENV_DONT_LOAD_ENV", "").lower() not in ("1", "true", "yes", "on"):
    from dotenv import load_dotenv

    if not Path(os.environ.get("PIPENV_DOTENV_LOCATION") or "/").is_relative_to(work):
        sys.exit("launcher: the lane's own .env, or none")
    load_dotenv(os.environ["PIPENV_DOTENV_LOCATION"], override=True)
if "revision" in command:
    command = [*command[: command.index("revision")], "current"]
while (work / "hold").exists():
    time.sleep(0.02)
if command[0] not in ("python", "alembic"):
    sys.exit(f"launcher: nobody expected {command}")
os.execv(sys.executable, [sys.executable, *(["-m", "alembic"] if command[0] == "alembic" else []), *command[1:]])
"""
#: dev.py as a terminal starts it: with SIGINT at its default, which a runner started in background may have ignored.
FROM_A_TERMINAL = "import os, signal, sys; signal.signal(signal.SIGINT, signal.SIG_DFL); os.execv(sys.executable, [sys.executable, *sys.argv[1:]])"


class Command:
    """One ``dev.py db`` command: its process, and what it printed, readable while it runs."""

    def __init__(self, process: subprocess.Popen, log: Path):
        self.process = process
        self._log = log

    @property
    def output(self) -> str:
        return ANSI.sub("", self._log.read_text(encoding="utf-8", errors="replace"))

    @property
    def lines(self) -> list[str]:
        return [line.strip() for line in self.output.splitlines()]

    def finish(self) -> Command:
        self.process.wait(timeout=DEADLINE_SECONDS)
        return self


def _free_ports(count: int) -> list[int]:
    """Ports nothing listens on: bound together, so they differ, then released."""
    with contextlib.ExitStack() as stack:
        sockets = [stack.enter_context(socket.socket()) for _ in range(count)]
        for probe in sockets:
            probe.bind(("127.0.0.1", 0))
        return [probe.getsockname()[1] for probe in sockets]


def base_env() -> dict[str, str]:
    """The runner's environment less what could point a child at another database, or start coverage in it."""
    return {key: value for key, value in os.environ.items() if not key.startswith(("COVERAGE", "LIBREFOLIO_")) and key not in ("DATABASE_URL", "ALEMBIC_DATABASE_URL", "PIPENV_DOTENV_LOCATION", "PIPENV_DONT_LOAD_ENV")}


class Lane:
    """The two data directories, the stand-ins, and the commands started on them."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.work = self.root / "work"
        self.data = self.root / "data"
        self.prod_dir, self.test_dir = self.data / "prod", self.data / "test"
        self.prod_db, self.test_db = (folder / "sqlite" / "app.db" for folder in (self.prod_dir, self.test_dir))
        self.port, self.test_port = _free_ports(2)
        #: More variables of the shell ``dev.py`` starts in.
        self.shell: dict[str, str] = {}
        self._dotenv: Path | None = None
        for folder in (self.work / "bin", self.prod_db.parent, self.test_db.parent):
            folder.mkdir(parents=True)
        (self.work / "launcher.py").write_text(LAUNCHER, encoding="utf-8")
        for program in ("pipenv", "python", "alembic"):
            stand_in = self.work / "bin" / program
            stand_in.write_text(f'#!/bin/sh\nexec {shlex.join([sys.executable, str(self.work / "launcher.py"), str(self.work), program])} "$@"\n', encoding="utf-8")
            stand_in.chmod(0o755)
        self._started: list[subprocess.Popen] = []

    def write_dotenv(self, values: dict[str, str]) -> None:
        """The ``.env`` file of this lane, which ``dev.py`` and ``pipenv`` read in place of the repository's."""
        self._dotenv = self.work / ".env"
        self._dotenv.write_text("".join(f"{name}={value}\n" for name, value in values.items()), encoding="utf-8")

    def environment(self, test_mode: str | None = "0") -> dict[str, str]:
        """What ``dev.py`` runs with here; ``test_mode`` is ``LIBREFOLIO_TEST_MODE``, None to leave it out."""
        env = base_env() | {
            "LIBREFOLIO_DATA_DIR": str(self.prod_dir),
            "LIBREFOLIO_TEST_DATA_DIR": str(self.test_dir),
            "LIBREFOLIO_WORK_DIR": str(self.work / "jobs"),
            "LIBREFOLIO_CACHE_DIR": str(self.work / "cache"),
            "PORT": str(self.port),
            "TEST_PORT": str(self.test_port),
            **({"PIPENV_DONT_LOAD_ENV": "1"} if self._dotenv is None else {"PIPENV_DOTENV_LOCATION": str(self._dotenv)}),
            "PYTHONPATH": str(REPO_ROOT),
            "PYTHONUTF8": "1",
            "PATH": os.pathsep.join([str(self.work / "bin"), os.environ.get("PATH", os.defpath)]),
            **self.shell,
        }
        if test_mode is not None:
            env["LIBREFOLIO_TEST_MODE"] = test_mode
        written = {}
        if self._dotenv is not None:
            assert Path(env["PIPENV_DOTENV_LOCATION"]).resolve().is_relative_to(self.root), f"SAFETY: {env['PIPENV_DOTENV_LOCATION']} is outside {self.root}"
            written = dotenv_values(env["PIPENV_DOTENV_LOCATION"])
        for name in ("LIBREFOLIO_DATA_DIR", "LIBREFOLIO_TEST_DATA_DIR"):
            for value in (env[name], written.get(name, env[name])):
                assert Path(value).is_absolute() and Path(value).resolve().is_relative_to(self.root), f"SAFETY: {name}={value} is outside {self.root}"
        assert {self.port, self.test_port}.isdisjoint({6040, 6041}), "SAFETY: the ports of a real server"
        return env

    def launch(self, *arguments: str, test_mode: str | None = "0") -> Command:
        """``./dev.py db <arguments>`` in a process of its own."""
        env = self.environment(test_mode)
        log = self.work / f"command-{len(self._started)}.log"
        with open(log, "w", encoding="utf-8") as stream:
            process = subprocess.Popen(
                [sys.executable, "-c", FROM_A_TERMINAL, "dev.py", "db", *arguments],
                cwd=REPO_ROOT,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        self._started.append(process)
        return Command(process, log)

    def run(self, *arguments: str, test_mode: str | None = "0") -> Command:
        return self.launch(*arguments, test_mode=test_mode).finish()

    def launched(self) -> list[dict]:
        """One entry per program ``dev.py`` launched: the ``command``, and whether the test had written ``released``."""
        record = self.work / "launched.log"
        return [json.loads(line) for line in record.read_text(encoding="utf-8").splitlines()] if record.exists() else []

    def hold(self) -> None:
        """What ``dev.py`` launches waits, once recorded, until ``let_go``."""
        (self.work / "hold").touch()

    def let_go(self) -> None:
        (self.work / "hold").unlink(missing_ok=True)

    def snapshot(self) -> dict[str, bytes | None]:
        """Every path below the data directories with its bytes, the lock files aside: whoever takes a lock creates one."""
        return {str(path.relative_to(self.data)): path.read_bytes() if path.is_file() else None for path in self.data.rglob("*") if path.name != LOCK_NAME}

    def close(self) -> None:
        for process in self._started:
            _kill_group(process)


def place(db_path: Path, content: Path | bytes) -> Path:
    """A database at ``db_path``: a copy of another, or these bytes."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db_path.write_bytes(content if isinstance(content, bytes) else content.read_bytes())
    return db_path


def revisions(db_path: Path) -> list[str]:
    try:
        with contextlib.closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)) as conn:
            return [row[0] for row in conn.execute("SELECT version_num FROM alembic_version")]
    except sqlite3.Error as error:
        return [f"<unreadable: {error}>"]


def database_at_head(root: Path) -> Path:
    """A database Alembic itself brought to head, in ``root``."""
    db_path = root.resolve() / "app.db"
    env = base_env() | {"LIBREFOLIO_TEST_MODE": "0", "LIBREFOLIO_DATA_DIR": str(root.resolve() / "data"), "PYTHONPATH": str(REPO_ROOT)}
    command = [sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", "-x", f"sqlalchemy.url=sqlite:///{db_path}", "upgrade", "head"]
    made = subprocess.run(command, cwd=REPO_ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=DEADLINE_SECONDS)
    assert made.returncode == 0 and revisions(db_path) == [alembic_head_revision()], f"PREMISE: {made.stdout[-4000:]}"
    return db_path
