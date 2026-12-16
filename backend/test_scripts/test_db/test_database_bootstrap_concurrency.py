"""``ensure_database_exists`` across processes: two uvicorn workers start together on a new database (train 4 of 1.5).

Each worker runs the app's startup, so two processes reach ``ensure_database_exists`` at the same moment. Without a
lock both find no database, both run ``alembic upgrade head``, and the second fails on ``CREATE TABLE alembic_version``
(«table alembic_version already exists»): it exits, and uvicorn stops the whole server a minute later. The contract
pinned here:

(a) Two processes, past a common barrier, each call ``ensure_database_exists()`` on one empty data directory: both end
    without an error, and ``alembic upgrade head`` runs once across the two. The process that takes the lock first
    migrates; the other waits for it, then reads the revision again, finds the head and migrates nothing.
(b) The database holds one revision, the head; the lock the two met at is ``<db file name>.migrate.lock`` beside the
    database, created ``0o600``.

Pure: no lane database, no server, no port, no network. The two processes are real: one script written under
``tmp_path`` and run twice by ``sys.executable``, the project root on ``sys.path``, ``LIBREFOLIO_TEST_MODE`` "0" and
``LIBREFOLIO_DATA_DIR`` a folder of ``tmp_path``, so the database, the lock and the Alembic run are the real ones, all
under ``tmp_path``. In its own memory each process wraps the bootstrap's ``subprocess.run``: the wrapper records the
run in a file the two share, says it is about to migrate, and waits (up to ``RENDEZVOUS_SECONDS``) for the other to
say so too, then runs the real Alembic. Left unserialised, the two decide to migrate together and meet there, so both
runs overlap; serialised, the second never reaches it, and the first goes on alone once the wait expires. Every wait is
the polling of a file or a process against a generous deadline; no assertion depends on a duration. Both processes are
killed and reaped in a ``finally``.

Red until the lock exists: both processes run Alembic (two lines in the record) and one of them exits 1.
"""

from __future__ import annotations

import json
import os
import sqlite3
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

from backend.app.services.platform.readiness import alembic_head_revision
from backend.test_scripts.test_utils import print_section, print_success

REPO_ROOT = Path(__file__).resolve().parents[3]

#: How long a process about to migrate waits for the other to be about to migrate too.
RENDEZVOUS_SECONDS = 8
#: The longest the two processes may take, imports and two Alembic runs included, on a loaded machine.
DEADLINE_SECONDS = 240
#: The lock file beside the database, a literal of the contract.
LOCK_NAME = "app.db.migrate.lock"

CHILD = r"""
import json, sys, time, types
from pathlib import Path

work, me, other, rendezvous = Path(sys.argv[1]), sys.argv[2], sys.argv[3], float(sys.argv[4])

from backend.app.services.platform import database_bootstrap as boot

real_subprocess = boot.subprocess


def recording_run(cmd, *args, **kwargs):
    with open(work / "runs.log", "a", encoding="utf-8") as record:
        record.write(me + "\n")
    (work / f"migrating-{me}").touch()
    deadline = time.monotonic() + rendezvous
    while not (work / f"migrating-{other}").exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    return real_subprocess.run(cmd, *args, **kwargs)


boot.subprocess = types.SimpleNamespace(run=recording_run)
(work / f"ready-{me}").touch()
while not (work / "go").exists():
    time.sleep(0.02)
try:
    boot.ensure_database_exists()
    code = 0
except SystemExit as exit_:
    code = exit_.code if isinstance(exit_.code, int) else 1
(work / f"report-{me}.json").write_text(json.dumps({"exit": code}), encoding="utf-8")
sys.exit(code)
"""


def _wait_for(condition, what: str) -> None:
    deadline = time.monotonic() + DEADLINE_SECONDS
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError(f"timed out waiting for {what}")
        time.sleep(0.05)


@pytest.fixture(scope="module")
def scenario(tmp_path_factory):
    """Run the two processes once for the module: their reports, the record of the Alembic runs, the data directory."""
    root = tmp_path_factory.mktemp("bootstrap_race")
    work = root / "work"
    data_dir = root / "data"
    work.mkdir()
    data_dir.mkdir()
    script = work / "child.py"
    script.write_text(CHILD, encoding="utf-8")

    env = {key: value for key, value in os.environ.items() if not key.startswith(("COVERAGE", "LIBREFOLIO_"))}
    env.update({"LIBREFOLIO_TEST_MODE": "0", "LIBREFOLIO_DATA_DIR": str(data_dir), "PYTHONPATH": str(REPO_ROOT)})

    names = ("a", "b")
    procs: list[subprocess.Popen] = []
    try:
        for me, other in (names, names[::-1]):
            log = open(work / f"child-{me}.log", "w", encoding="utf-8")  # noqa: SIM115 — closed with the process below
            procs.append(subprocess.Popen([sys.executable, str(script), str(work), me, other, str(RENDEZVOUS_SECONDS)], cwd=REPO_ROOT, env=env, stdout=log, stderr=subprocess.STDOUT))
        _wait_for(lambda: all((work / f"ready-{me}").exists() or proc.poll() is not None for me, proc in zip(names, procs, strict=True)), "both processes ready")
        (work / "go").touch()
        _wait_for(lambda: all(proc.poll() is not None for proc in procs), "both processes to end")
        reports = {}
        for me, proc in zip(names, procs, strict=True):
            report_file = work / f"report-{me}.json"
            log_text = (work / f"child-{me}.log").read_text(encoding="utf-8")
            reports[me] = {"returncode": proc.returncode, "report": json.loads(report_file.read_text(encoding="utf-8")) if report_file.exists() else None, "log": log_text}
        runs_file = work / "runs.log"
        runs = runs_file.read_text(encoding="utf-8").split() if runs_file.exists() else []
        return {"reports": reports, "runs": runs, "db_path": data_dir / "sqlite" / "app.db"}
    finally:
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
            proc.wait()


def test_two_processes_both_end_and_alembic_runs_once(scenario):
    print_section("Bootstrap race: two workers on a new database")
    for me, outcome in scenario["reports"].items():
        assert outcome["returncode"] == 0 and outcome["report"] == {"exit": 0}, f"process {me} failed:\n{outcome['log'][-4000:]}"
    assert len(scenario["runs"]) == 1, f"alembic upgrade head ran {len(scenario['runs'])} times ({scenario['runs']}): the second process must wait, then find the head"
    print_success("Both processes ended; Alembic ran once")


def test_the_database_is_at_head_and_the_lock_is_beside_it(scenario):
    db_path: Path = scenario["db_path"]
    with sqlite3.connect(db_path) as conn:
        revisions = [row[0] for row in conn.execute("SELECT version_num FROM alembic_version")]
    assert revisions == [alembic_head_revision()], f"revisions in alembic_version: {revisions}"

    lock = db_path.with_name(LOCK_NAME)
    assert lock.is_file() and not lock.is_symlink(), f"no lock file at {lock}"
    assert stat.S_IMODE(lock.stat().st_mode) == 0o600, oct(stat.S_IMODE(lock.stat().st_mode))
    print_success("One revision, the head; the lock beside the database, 0o600")
