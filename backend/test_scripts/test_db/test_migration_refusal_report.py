"""A start that a migration refuses ends on plain words: what an operator reads in ``docker compose logs``.

Developer, 23/12: an instance that does not restart must say, in its log, what to do. The contract pinned here, through
the real start (``python -m backend.app.launcher``, the container's command) and through ``alembic upgrade head`` (what
``./dev.py db upgrade`` runs):

(a) The output **ends** with one block, after the traceback and after uvicorn's own lines: LibreFolio did not start,
    why (the migration's message), what to type (every command the message writes in backquotes, one per line, whole),
    and the guide's page. The traceback stays above it, and the line «Failed to apply database migrations» is kept.
(b) A failure that is not a refusal (a database from a newer version, a locked file) says its short reason and offers
    no command.
(c) No e-mail address anywhere in the output.

Pure: no lane database, no lane server. Each case builds its own database at release 1.2 under ``tmp_path``, with the
data, work and cache folders beside it; the server it starts never listens (the start fails first). The locked case
holds a write lock from the test, which the upgrade's own busy timeout (5 s) turns into the error.
"""

from __future__ import annotations

import contextlib
import os
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
#: Release 1.2's head: the revision the refusing migration (005, release 1.3) starts from.
RELEASE_1_2 = "004_release_1_2_0_schema"
NEWER_REVISION = "999_release_9_9_0_schema"
RUN_SECONDS = 180

RULE = "=" * 78
GUIDE_URL = "https://librefolio.github.io/LibreFolio/admin/cli_tools/database/"
NOT_STARTED = "LibreFolio did not start: its database could not be upgraded."
NOT_UPGRADED = "LibreFolio could not upgrade its database."
HOST_COMMAND = "./dev.py user set-email <username> <address>"
DOCKER_COMMAND = "docker compose run --rm librefolio python dev.py user set-email <username> <address>"


def _environment(root: Path) -> dict[str, str]:
    """The child's environment: the data, work and cache folders of this case, nothing inherited of the lane's."""
    env = {key: value for key, value in os.environ.items() if not key.startswith(("COVERAGE", "LIBREFOLIO_")) and key != "DATABASE_URL"}
    env.update(
        {
            "LIBREFOLIO_TEST_MODE": "0",
            "LIBREFOLIO_DATA_DIR": str(root / "data"),
            "LIBREFOLIO_WORK_DIR": str(root / "work"),
            "LIBREFOLIO_CACHE_DIR": str(root / "cache"),
            "PYTHONPATH": str(REPO_ROOT),
        }
    )
    return env


def _alembic(root: Path, db: Path, revision: str) -> subprocess.CompletedProcess:
    command = [sys.executable, "-m", "alembic", "-c", str(REPO_ROOT / "backend" / "alembic.ini"), "-x", f"sqlalchemy.url=sqlite:///{db}", "upgrade", revision]
    return subprocess.run(command, cwd=REPO_ROOT, env=_environment(root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=RUN_SECONDS)


def _database_at_1_2(root: Path) -> Path:
    """A database of release 1.2 holding two accounts on one address, apart from case."""
    for folder in ("data", "data/sqlite", "work", "cache"):
        (root / folder).mkdir(mode=0o700, exist_ok=True)
    db = root / "data" / "sqlite" / "app.db"
    built = _alembic(root, db, RELEASE_1_2)
    assert built.returncode == 0, built.stdout[-4000:]
    with contextlib.closing(sqlite3.connect(db)) as conn:
        for username, email in (("anna", "Anna@example.com"), ("marco", "anna@example.com")):
            conn.execute(
                "INSERT INTO users (username, email, hashed_password, is_active, is_superuser, login_count, donation_popup_logins_since_shown, created_at, updated_at) VALUES (?, ?, 'x', 1, 0, 0, 0, '2026-01-01', '2026-01-01')",
                (username, email),
            )
        conn.commit()
    return db


def _start(root: Path) -> subprocess.CompletedProcess:
    """The container's command, both streams in one, as ``docker compose logs`` shows them."""
    with contextlib.closing(socket.socket()) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    command = [sys.executable, "-m", "backend.app.launcher", "backend.app.main:app", "--host", "127.0.0.1", "--port", str(port)]
    return subprocess.run(command, cwd=REPO_ROOT, env=_environment(root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=RUN_SECONDS)


def _closing_block(output: str) -> list[str]:
    """The lines of the block the output ends on; fails when the output does not end on one."""
    lines = output.rstrip().splitlines()
    assert lines and lines[-1] == RULE, f"the output does not end on the report:\n{output[-3000:]}"
    start = len(lines) - 2
    while start >= 0 and lines[start] != RULE:
        start -= 1
    assert start >= 0, output[-3000:]
    return lines[start + 1 : -1]


def _words(block: list[str]) -> str:
    """The block as one line: the reason is wrapped for a terminal, and reads the same."""
    return " ".join(" ".join(block).split())


def test_a_refused_start_ends_on_why_and_what_to_type(tmp_path):
    _database_at_1_2(tmp_path)

    ran = _start(tmp_path)

    assert ran.returncode != 0
    block = _closing_block(ran.stdout)
    assert block[0] == NOT_STARTED
    words = _words(block)
    assert "#1 'anna', #2 'marco'" in words and "No account was changed." in words
    commands = [line.strip() for line in block]
    assert HOST_COMMAND in commands and DOCKER_COMMAND in commands, block
    assert GUIDE_URL in words
    assert "Failed to apply database migrations" in ran.stdout
    assert "Traceback (most recent call last)" in ran.stdout
    assert "@example.com" not in ran.stdout.lower()


def test_db_upgrade_ends_on_the_same_report(tmp_path):
    db = _database_at_1_2(tmp_path)

    ran = _alembic(tmp_path, db, "head")

    assert ran.returncode != 0
    block = _closing_block(ran.stdout)
    assert block[0] == NOT_UPGRADED
    commands = [line.strip() for line in block]
    assert HOST_COMMAND in commands and DOCKER_COMMAND in commands, block
    assert "@example.com" not in ran.stdout.lower()


@pytest.mark.parametrize("case", ["newer", "locked"])
def test_a_failure_that_is_no_refusal_says_its_reason_and_offers_no_command(tmp_path, case):
    db = _database_at_1_2(tmp_path)
    with contextlib.closing(sqlite3.connect(db, isolation_level=None)) as holder:
        if case == "newer":
            holder.execute("UPDATE alembic_version SET version_num = ?", (NEWER_REVISION,))
            reason = f"Can't locate revision identified by '{NEWER_REVISION}'"
        else:
            holder.execute("BEGIN IMMEDIATE")  # a second writer: released when the connection closes
            reason = "database is locked"

        ran = _start(tmp_path)

    assert ran.returncode != 0
    block = _closing_block(ran.stdout)
    assert block[0] == NOT_STARTED
    words = _words(block)
    assert reason in words
    assert "dev.py" not in words and "docker" not in words, f"no remedy is invented: {block}"
    assert GUIDE_URL in words
    assert "[SQL:" not in words
