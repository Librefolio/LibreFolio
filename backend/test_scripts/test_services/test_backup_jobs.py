"""
Instance backup, the jobs (workstream B, lot B1): one backup at a time, in the background for the API and in the
foreground for the CLI, with the state of each run on disk.

Under test: ``backend/app/services/platform/instance_backup/jobs.py``.

(a) ``start_backup`` returns the first state (running, preparing) and builds in a thread; ``get_job`` follows the run to
    done; ``job_archive`` gives the archive (``BackupJobStateError`` until done, ``BackupJobNotFoundError`` once the
    file is gone); ``delete_job`` removes a finished job (``BackupJobStateError`` while it runs). ``run_backup`` is the
    same run in the calling thread, under the same lock. Since FB-24 a backup that ends ``done`` is a kept backup: its
    folder moves, under the same job id, from ``backups/.jobs/<id>/`` to ``backups/<kept name>/`` (see (m)); everything
    that reads a finished backup of a run (the folder ``run_backup`` returns, the final state at the release of the lock)
    looks there.
(b) One run at a time: while ``backups/.jobs/.lock`` is held (by a run, or by this test through ``_RunLock``), both
    ``start_backup`` and ``run_backup`` raise ``BackupBusyError`` and create nothing.
(c) A state that says running while nobody holds the lock belongs to a run that died with its process: ``get_job``
    reads it as failed/``backup_interrupted`` and writes that down. With the lock held, running stays running.
(d) A build that fails ends the job failed/``backup_failed``, a lack of space failed/``backup_no_space``. Either way
    the work files are removed and the lock released, and in every outcome the final state is on disk before the
    lock is released, so a finished run never reads as interrupted. A lack of space is also a build that stops on a
    full disk or quota after the space check: ``ENOSPC``, ``EDQUOT`` or SQLite's ``SQLITE_FULL``, as the failure or
    as one of its causes (a ``PartialEntryError`` caused by ``ENOSPC``, the database copy finding the disk full, the
    archive's own writes failing); a file that fails while it is being archived for any other reason (a read error)
    is ``backup_failed``. The partial archive such a build leaves is removed: it was in the job's work folder
    (``<work>/jobs/backup-<id>``, CLD-3b) when the run ended, and the whole work folder is gone after it.
(e) ``remove_expired_jobs`` removes what ended more than ``JOB_RETENTION`` (1 h) ago from ``backups/.jobs/``: finished
    jobs (a failed one, or a ``done`` one of a run that was not kept), dead runs, job folders whose state cannot be read
    (by the folder's date). It keeps the rest, a running job whose lock is held included, never follows a link and never
    touches what is not a job folder, nor a kept backup. The next start removes them as well.
    A read (``get_job``, and ``job_archive`` through it) of a job that finished more than an hour ago, done or failed,
    answers ``BackupJobNotFoundError`` and removes its folder, archive included; up to the hour included, the job reads
    as written and its archive is served. The age comes from the ``finished_at`` written in ``state.json`` and a fixed
    ``jobs._now``: never waited for.
(f) A job id is never a path: ``../x``, 31 or 33 hex digits, uppercase hex, the empty string are not found, even when
    a folder of that name holds a finished job.
(g) ``BackupJob.to_json`` / ``from_json`` round trip; unknown keys are ignored, on disk too; a job keeps at most 50
    left-out entries.
(h) Without ``fcntl`` (not POSIX) the run lock is a lock of the process: runs are still serialised within it, and a
    running job must still read as running.
(i) ``out_of_space``: true for an ``OSError`` with ``errno`` ``ENOSPC`` or ``EDQUOT`` and for an ``sqlite3.Error``
    whose ``sqlite_errorcode`` is ``SQLITE_FULL`` (SQLite's own, from a database capped by ``max_page_count``), itself
    or through ``__cause__`` / ``__context__`` up to the eighth exception of the chain; false otherwise: no ``errno``,
    another ``errno``, another SQLite code, SQLite's message without its code, a plain ``RuntimeError``, a ninth
    exception of the chain. A cycle of causes or contexts ends the walk.
(j) ``backup_in_progress`` (workstream Z's idle monitor: never suspend during a backup): true while anyone holds the
    run lock (``backups/.jobs/.lock``) or the lock of the restore checks (``.restore/stage/.stage.lock``), false
    otherwise. Read only: without the lock files it creates nothing; with them free, it leaves them free. Without
    ``fcntl`` it follows the locks of the process. Without ``data_dir``, the configured data directory.
(k) B-8, the running job named by its lock: a run writes its job id into the run lock it holds, right after taking it
    (the content of ``backups/.jobs/.lock``), replacing whatever the file held; the CLI's ``run_backup`` as the API's
    ``start_backup``. While it runs, every start refused (``BackupBusyError``, from ``start_backup`` as from
    ``run_backup``) carries that job as ``running``: its id, its origin, running; neither a read of the job nor a refused
    start erases the record. Another worker knows the run only by the file: a lock held elsewhere (here by the test,
    through ``_RunLock``) whose content is the id of a job whose state says running names that job. Anything else names
    none (``running`` None) though a job's state says running: an empty lock, garbage, bytes that are not text, the id
    in capitals, a path to the running job's folder (the content is never a path, never bent into an id, and no job is
    guessed from a running state), the id of a job that is gone, finished (done, failed, interrupted) or whose state
    cannot be read (not JSON, JSON without its fields, a field of the wrong type), and what a run that ended left there.
    Whatever the lock and the job's state hold, a refused start raises ``BackupBusyError`` (the API's 409
    ``backup_busy``), never another exception, which the API would answer with a 500.
(B-50) A job whose ``state.json`` cannot be read is «not found», never a 500: JSON that is no object (a list, null, a
    number, a string), an empty file, not JSON, ``{}``, a field of the wrong type, a ``created_at`` that is no date,
    bytes that are not UTF-8, a folder, a file the server may not read (mode 000, skipped as root), and a whole state
    whose ``finished_at`` has no time zone. ``get_job``, ``job_archive`` and ``delete_job`` answer
    ``BackupJobNotFoundError`` (caught as that base: the cure raises a subclass) and leave the folder as it is; the read
    logs one warning, ``"A backup job's state cannot be read"``, with ``job_id`` and ``error`` (the class of the error),
    never the content: a canary in the state reaches no logged event, and no traceback is logged. The views of the
    routes (``job_views``, as the Backup tab and the hosting panel call them) answer 404 ``backup_job_not_found``. A
    start, ``remove_expired_jobs`` and ``end_interrupted_jobs`` go on past such folders: the backup is made, an expired
    job removed, a dead run ended ``backup_interrupted``, and the unreadable folder kept until it is an hour old by its
    date, then removed; a lock that names such a job names none. Two guards, green before the cure and after it: a
    missing state is not found without that warning; a transient ``OSError`` (the first read of a state failing with
    ``EIO``) reaches the caller as it is (the API's 500, which the tab retries), is not logged as unreadable, and the
    next read finds the job.
(B-53) A ``state.json`` that is no regular file is never waited on nor followed: a FIFO (without a writer, which a
    plain read waits for, forever) and a link (to a whole state elsewhere, or dangling) are states that cannot be read,
    as in B-50. ``get_job`` answers ``BackupJobNotFoundError`` at once, logs one warning whose ``error`` is
    ``NotRegularFileError`` (by its name: the class comes with the cure), and leaves the folder as it is; a link's
    target is never answered nor touched. With a FIFO there, the views of the routes answer 404
    ``backup_job_not_found``, a start makes its backup and removes the FIFO's folder by its date,
    ``remove_expired_jobs`` and ``end_interrupted_jobs`` do their work on the other folders, and a lock that names that
    job names none. The guard of B-50 against a transient ``OSError`` fails the first open of the state wherever it is
    made: the global ``os.open`` (the cure's ``paths.read_regular_file``) or ``io.open`` (``Path.read_text``'s, before
    the cure).
(L3) Whether a job's archive carries the instance key, ``BackupJob.instance_key_included`` (``False`` by default),
    beside the SHA-256 it already records. A backup without a password, of any origin, never carries the key: its job
    says ``False``, and ``file_sha256`` is the SHA-256 of the archive's exact bytes on disk. The flag is written into
    ``state.json`` and read back by ``get_job``, ``True`` as ``False``; a state written before L3, without the key,
    reads ``False``; ``to_json`` / ``from_json`` keep it. (A secure backup with the key LibreFolio generated, ``True``,
    is ``test_backup_secure.py``'s (j): its sources and keys are set up there.) Before L3 the dataclass has no such
    field, and each case says so (``key_flag``).
(L3-2) The sealed backup's fields of a job (interface §5): ``archive_name(created_at, sealed=True)`` is
    ``librefolio-backup-YYYYMMDD-HHMMSS.tar`` in UTC; ``BackupJob.sealed`` (``False``) and ``sealed_recipients``
    (``()``) by default, ``to_json`` / ``from_json`` keep them, ``get_job`` reads them from ``state.json``; a state
    written before L3-2, without them, reads ``False`` / ``()``. The sealed run itself is ``test_backup_secure.py``'s (k).

(m) FB-24, the kept backups (contract ``B6r-fb24-backend-interface`` §2). A run that ends ``done`` with ``keep=True`` (what
    ``start_backup`` does for every origin but a hosting panel's, see (o), and ``run_backup`` by default) renames its folder to ``backups/<kept name>`` after the
    final state is written and before the lock is released; the job id does not change; ``run_backup`` answers that
    folder. ``get_job``, ``job_archive`` and ``delete_job`` find a job in ``.jobs/<id>`` or in ``backups/``, by the
    name's ending (the first 8 digits of the id) and the ``job_id`` of the state; a kept job never expires, and
    ``remove_expired_jobs``, ``end_interrupted_jobs`` and the next start leave it alone. A move that happens between the
    search and the read is not a 404: the read is tried once more. A run that fails, or ends ``done`` with ``keep=False``
    (the command line with ``--output``), stays in ``.jobs/`` and expires after an hour; since CLD-3b the archive of a
    ``keep=False`` run stays in its work folder, which ``run_backup`` answers and which expires with it. A ``rename`` that fails is logged
    and leaves the job in ``.jobs/``, valid. After each backup that ended ``done`` the clean-up of the kept backups runs
    (``retention.apply_cleanup``); an error there changes nothing in the backup's outcome.
(n) A10 (T-10): a run that ends ``done`` records what its archive holds once restored, from the manifest's sizes
    (``content_bytes``, and the database, the uploads and the broker reports apart); a state written before reads none.
(o) Lot 90 B2, a hosting panel's backup is temporary (the four criteria of librefolio-cloud): ``start_backup`` of an
    origin of ``TEMPORARY_ORIGINS`` (``panel``) does not keep it: it ends done with its state in ``.jobs/<id>/`` and,
    since CLD-3b, its archive in the work folder (never on the volume), never in a kept folder nor in ``list_kept``, so
    the owner's clean-up neither counts it nor keeps it as the latest; its id reads, serves and deletes it (work folder
    included); ``remove_expired_jobs`` removes state and work folder a second past ``JOB_RETENTION`` after its end (a
    minute short of it, both stay); its id then answers not found. Every other origin is still kept. A folder that
    vanishes while the sweep looks at it is skipped.
(p) CLD-3b, the work folder: a run builds in ``<work>/jobs/backup-<id>``, outside the data directory, and removes it at
    its end (done and kept, failed, interrupted, deleted, expired). A kept archive is moved into the job's folder with
    ``move_durably``: across disks (``os.rename`` refused with ``EXDEV`` for the work folder, another ``st_dev`` there,
    in this process only) it is copied whole, ``0600``, no ``.part`` left; the copy is refused first, the job failed
    ``backup_no_space``, when the volume's free space is one byte short of the archive's size plus
    ``disk_reserve_bytes`` (exactly that much passes); a volume that fills up during the copy (``ENOSPC``) is
    ``backup_no_space`` too, nothing partial left.
(q) L6, a volume without room for a kept backup: what the clean-up would take with the new one counted goes first, when
    that is enough (``retention.make_room``), and the volume's need goes with it; otherwise nothing goes. Never the latest
    backup there is, nor the latest sound one, before the new one is there; never for a restore's safety backup, nor for a
    backup that is not kept.
(r) L8, a backup whose database failed its integrity check is not kept: done, downloadable for ``JOB_RETENTION``, never in
    ``backups/``, so the clean-up never prefers it to a sound one. A restore's safety backup is kept all the same.

Pure: every data directory is in ``tmp_path`` and every call is given its ``data_dir``; ``jobs.get_data_dir`` is
replaced by a guard that fails the test, so the lane's data directory is never reached (the cases of the routes' views,
B-50 and B-53, replace it with the test's own). ``LF_APP_VERSION`` is set, so no git process runs. No lane database, no
server, no network. A background run ends before its test does: the test waits for the final state, then joins the
run's thread, and an autouse fixture fails any test that would leave one running. Every wait polls a condition with a
deadline; the cases that need a run in progress hold its build at a gate (an ``Event`` the test opens) instead of
hoping it is slow, or, for the CLI's run in the calling thread, look from its first progress report, while it holds
the lock. A call that may wait on a FIFO (B-53) runs in a thread of the test, with a deadline (``FIFO_DEADLINE_S``):
still running by then, it is blocked, and the test releases it (a writer's open of the FIFO, ``O_NONBLOCK``, as often
as a reader waits) before asserting anything, so a red run never hangs the suite. A failing disk is simulated in this
process only: the ``os`` of ``archive`` is replaced, for one test, by a stand-in that hands out the real files but one,
which reads badly (``EIO`` after its first block) or is on a disk with a few hundred bytes left (``ENOSPC``).
"""

from __future__ import annotations

import errno
import importlib
import io
import json
import os
import shutil
import sqlite3
import stat
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field, fields, replace
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from structlog.testing import capture_logs

from backend.app.api.v1.backup import job_views
from backend.app.services.platform.instance_backup import archive, jobs, snapshot, space_needed
from backend.app.services.platform.instance_backup.archive import PartialEntryError, check_archive
from backend.app.services.platform.instance_backup.jobs import (
    JOB_RETENTION,
    BackupBusyError,
    BackupJob,
    BackupJobNotFoundError,
    BackupJobStateError,
    archive_name,
    backup_in_progress,
    delete_job,
    end_interrupted_jobs,
    get_job,
    job_archive,
    remove_expired_jobs,
    run_backup,
    start_backup,
)
from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY, STAGE_LOCK_FILE, STATE_FILE, backup_work_dir, backups_dir, ensure_backup_work_dir, ensure_private_dir, is_job_id, job_dir, jobs_dir, lock_path, stages_dir, work_jobs_dir
from backend.app.services.platform.instance_backup.snapshot import file_digest
from backend.app.services.platform.storage_limit import disk_reserve_bytes
from backend.app.utils.runtime.version import get_git_version
from backend.test_scripts.test_services import test_backup_retention as retention_cases
from backend.test_scripts.test_utils import print_section, print_success

POSIX = os.name != "nt"
AS_ROOT = POSIX and os.geteuid() == 0
needs_posix_modes = pytest.mark.skipif(not POSIX, reason="file modes are POSIX only")
needs_symlinks = pytest.mark.skipif(not POSIX, reason="symbolic links need a privilege on Windows")
needs_permission_checks = pytest.mark.skipif(not POSIX or AS_ROOT, reason="needs POSIX permissions, which root bypasses")
needs_fifos = pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFOs are POSIX only")

APP_VERSION = "v0.0.0-b1-jobs-test"
#: Seconds. Every wait of this module ends by then; a hung run fails the test instead of the session.
DEADLINE_S = 60
#: Seconds a wait on a run's thread lasts at most between two reads of the job's state (it ends with the thread).
POLL_S = 0.02
#: A fixed "now" for the retention cases, so that no clock decides them.
NOW = datetime(2026, 10, 15, 12, 0, tzinfo=UTC)
VALID_ID = "0123456789abcdef0123456789abcdef"
FILES = {
    "custom-uploads/logo.png": bytes(range(256)) * 4,
    "broker_reports/uploaded/2026-10.csv": b"date,amount\n2026-10-01,10.00\n",
    "scenario_catalog/user-scenarios.json": b'{"scenarios": []}\n',
}


# =============================================================================
# Helpers
# =============================================================================


@pytest.fixture(autouse=True)
def app_version(monkeypatch):
    """The version of every manifest, without a git process; ``get_git_version``'s process-wide cache emptied around the test."""
    monkeypatch.setenv("LF_APP_VERSION", APP_VERSION)
    get_git_version.cache_clear()
    yield
    get_git_version.cache_clear()


@pytest.fixture(autouse=True)
def no_lane_data_dir(monkeypatch) -> None:
    """Every call of this module names its data directory: the configured one is the lane's, never a test's."""

    def lane_data_dir() -> Path:
        raise AssertionError("jobs.get_data_dir() was called: a test of this module must pass data_dir")

    monkeypatch.setattr(jobs, "get_data_dir", lane_data_dir)


@pytest.fixture(autouse=True)
def no_backup_thread_outlives_its_test():
    """A background run started by a test ends within it: joined here, and a failure if it does not end."""
    before = set(threading.enumerate())
    yield
    started = [thread for thread in threading.enumerate() if thread.name.startswith("backup-") and thread not in before]
    deadline = time.monotonic() + DEADLINE_S
    for thread in started:
        thread.join(max(0.0, deadline - time.monotonic()))
    alive = [thread.name for thread in started if thread.is_alive()]
    if alive:
        pytest.fail(f"backup threads still running {DEADLINE_S}s after the end of the test: {alive}")


@pytest.fixture
def data_dir(tmp_path) -> Path:
    """A data directory of this test: a small database and one file in each archived folder."""
    root = tmp_path / "data"
    database = root / DATABASE_ENTRY
    database.parent.mkdir(parents=True)
    with closing(sqlite3.connect(database)) as conn:
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
        conn.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY)")
        with conn:
            conn.executemany("INSERT INTO users (id, name) VALUES (?, ?)", [(1, "ada"), (2, "grace")])
            conn.execute("INSERT INTO alembic_version (version_num) VALUES ('b1a2c3d4e5f6')")
    for entry, content in FILES.items():
        (root / entry).parent.mkdir(parents=True, exist_ok=True)
        (root / entry).write_bytes(content)
    return root


def mode(path: Path) -> int:
    return stat.S_IMODE(path.lstat().st_mode)


@pytest.fixture(autouse=True)
def no_lane_cleanup_policy(monkeypatch):
    """After a backup that ended done the clean-up of the kept backups reads its policy from the settings (FB-24): here it
    is off, so that no run of this module reaches the lane's database. The cases of the clean-up set their own."""
    try:
        module = importlib.import_module(retention_cases.RETENTION)
    except ModuleNotFoundError:
        return
    if hasattr(module, "read_policy") and hasattr(module, "CleanupPolicy"):
        monkeypatch.setattr(module, "read_policy", lambda: module.CleanupPolicy())


def kept_folder(data_dir: Path, job: BackupJob) -> Path:
    """Where a backup that ended done stays (FB-24, contract §2): ``backups/<kept name>``, the contract's string."""
    return backups_dir(data_dir) / retention_cases.kept_name(job.created_at, job.origin, job.job_id)


def kept_folders(data_dir: Path) -> list[str]:
    """The kept backups of ``backups/`` by name."""
    return retention_cases.kept_folders(data_dir)


def job_folders(data_dir: Path) -> list[str]:
    """The entries of the jobs folder but its lock."""
    folder = jobs_dir(data_dir)
    return sorted(path.name for path in folder.iterdir() if path.name != ".lock") if folder.is_dir() else []


def run_thread(job_id: str) -> threading.Thread | None:
    """The thread of a background run, while it lives (``start_backup`` names it after the job)."""
    return next((thread for thread in threading.enumerate() if thread.name == f"backup-{job_id[:8]}"), None)


def wait_until_finished(job_id: str, data_dir: Path) -> BackupJob:
    """The state of a job once it is no longer running, its thread joined, within the deadline.

    The state is read while the run lasts, as the UI reads it; between two reads the wait is on the run's thread, and
    ends as soon as the thread does. The thread exists from ``start_backup``'s return until after the final state is
    written, so a running state without it is a failure, not something to wait for.
    """
    deadline = time.monotonic() + DEADLINE_S
    thread = run_thread(job_id)
    job = get_job(job_id, data_dir=data_dir)
    while job.status == "running":
        if thread is None or time.monotonic() > deadline:
            pytest.fail(f"job {job_id} still running after {DEADLINE_S}s, its thread {'gone' if thread is None else 'alive'}: {job}")
        thread.join(POLL_S)
        job = get_job(job_id, data_dir=data_dir)
    if thread is not None:
        thread.join(max(0.0, deadline - time.monotonic()))
        assert not thread.is_alive(), f"the thread of job {job_id} was still running {DEADLINE_S}s after the job ended"
    return job


@contextmanager
def lock_held(data_dir: Path) -> Iterator[jobs._RunLock]:
    """The run lock, held by this test as a run in another worker or process would hold it."""
    ensure_private_dir(jobs_dir(data_dir), data_dir)
    holder = jobs._RunLock(lock_path(data_dir))
    assert holder.try_acquire(), "precondition: nobody holds the run lock"
    try:
        yield holder
    finally:
        holder.release()


def write_job(data_dir: Path, *, status: str, created: datetime, finished: datetime | None = None, error_code: str | None = None, job_id: str | None = None, origin: str = "ui") -> BackupJob:
    """A job's state as a run of another process left it on disk."""
    job = BackupJob(
        job_id=job_id or uuid.uuid4().hex,
        origin=origin,
        status=status,
        phase="files" if status == "running" else None,
        done_bytes=10,
        total_bytes=100,
        created_at=created,
        finished_at=finished,
        error_code=error_code,
    )
    folder = ensure_private_dir(job_dir(data_dir, job.job_id), data_dir)
    (folder / STATE_FILE).write_text(job.to_json(), encoding="utf-8")
    return job


def date_folder(folder: Path, when: datetime) -> None:
    os.utime(folder, (when.timestamp(), when.timestamp()))


@dataclass
class Gate:
    """Holds a run's build until the test opens it: the run is in progress, for as long as the test needs."""

    entered: threading.Event = field(default_factory=threading.Event)
    opened: threading.Event = field(default_factory=threading.Event)


@pytest.fixture
def gate(monkeypatch):
    held = Gate()
    real_build = jobs.build_archive

    def build_at_the_gate(*args, **kwargs):
        held.entered.set()
        if not held.opened.wait(DEADLINE_S):
            raise TimeoutError("the test never opened the gate")
        return real_build(*args, **kwargs)

    monkeypatch.setattr(jobs, "build_archive", build_at_the_gate)
    yield held
    held.opened.set()


class BrokenBuild:
    """A first build that leaves work files behind and fails; the builds after it are real."""

    def __init__(self, real_build):
        self.real_build = real_build
        self.calls = 0
        #: The folder the first build was given, and what it held when that build failed.
        self.work: Path | None = None
        self.left: list[str] = []

    def __call__(self, data_dir, work_dir, target, **kwargs):
        self.calls += 1
        if self.calls > 1:
            return self.real_build(data_dir, work_dir, target, **kwargs)
        (work_dir / "app.db").write_bytes(b"half a database copy")
        target.with_name(target.name + ".part").write_bytes(b"PK half an archive")
        (work_dir / "scratch").mkdir()
        (work_dir / "scratch" / "piece").write_bytes(b"piece")
        self.work, self.left = work_dir, sorted(os.listdir(work_dir))
        raise RuntimeError("the disk went away")


def no_space(monkeypatch) -> None:
    monkeypatch.setattr(archive.shutil, "disk_usage", lambda path: SimpleNamespace(total=1024, used=1024, free=0))


@dataclass
class Release:
    """What was on disk when a ``_RunLock`` was released."""

    held: bool
    states: dict[str, dict]
    listing: dict[str, list[str]]
    #: The same for the kept backups of ``backups/`` (FB-24): a backup that ended done is moved there before the release.
    kept_states: dict[str, dict] = field(default_factory=dict)
    kept_listing: dict[str, list[str]] = field(default_factory=dict)


def watch_releases(data_dir: Path, monkeypatch) -> list[Release]:
    """Every release of a run lock from now on, with the job folders and their states as they were at that instant."""
    seen: list[Release] = []
    real_release = jobs._RunLock.release

    def release(self) -> None:
        folders = [path for path in jobs_dir(data_dir).iterdir() if path.is_dir()]
        states = {path.name: json.loads((path / STATE_FILE).read_text(encoding="utf-8")) for path in folders if (path / STATE_FILE).is_file()}
        kept = [path for path in backups_dir(data_dir).iterdir() if path.is_dir() and path.name != ".jobs"]
        kept_states = {path.name: json.loads((path / STATE_FILE).read_text(encoding="utf-8")) for path in kept if (path / STATE_FILE).is_file()}
        seen.append(
            Release(
                held=self._fd is not None or self._local is not None,
                states=states,
                listing={path.name: sorted(os.listdir(path)) for path in folders},
                kept_states=kept_states,
                kept_listing={path.name: sorted(os.listdir(path)) for path in kept},
            )
        )
        real_release(self)

    monkeypatch.setattr(jobs._RunLock, "release", release)
    return seen


def watch_cleanup(monkeypatch) -> list[list[str]]:
    """What a run's work folder (CLD-3b, ``<work>/jobs/backup-<id>``) held each time the run came to its end, before its
    work files were removed: proof of what was removed. ``[]`` for a run whose work folder was already gone."""
    seen: list[list[str]] = []
    real_end_run = jobs._end_run

    def end_run(data_dir: Path, folder: Path, work: Path, *args, **kwargs) -> None:
        seen.append(sorted(os.listdir(work)) if work.is_dir() else [])
        real_end_run(data_dir, folder, work, *args, **kwargs)

    monkeypatch.setattr(jobs, "_end_run", end_run)
    return seen


def work_folder(data_dir: Path, job_id: str) -> Path:
    """Where a job builds its archive (CLD-3b): ``<work>/jobs/backup-<id>``, outside the data directory."""
    folder = backup_work_dir(data_dir, job_id)
    assert not folder.resolve().is_relative_to(data_dir.resolve()), f"precondition: the work folder is outside the data directory: {folder}"
    return folder


def files_under(root: Path, *suffixes: str) -> list[str]:
    """Every file under ``root`` whose name ends with one of ``suffixes``, relative and sorted."""
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*") if path.name.endswith(suffixes))


#: ``EDQUOT`` (quota exceeded) where the platform has it.
EDQUOT = getattr(errno, "EDQUOT", None)
needs_edquot = pytest.mark.skipif(EDQUOT is None, reason="this platform has no EDQUOT")
#: Seconds. The walk of ``out_of_space`` is a handful of steps: a walk still going by then loops.
WALK_DEADLINE_S = 10


def os_error(code: int) -> OSError:
    return OSError(code, os.strerror(code))


def sqlite_full_error() -> sqlite3.Error:
    """SQLite's own ``SQLITE_FULL``, as ``VACUUM INTO`` raises it on a full disk: from a database capped at 3 pages."""
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("PRAGMA max_page_count=3")
        conn.execute("CREATE TABLE filler (data BLOB)")
        try:
            for _ in range(16):
                conn.execute("INSERT INTO filler (data) VALUES (?)", (bytes(4096),))
        except sqlite3.OperationalError as exc:
            assert exc.sqlite_errorcode == sqlite3.SQLITE_FULL, f"precondition: SQLite reports SQLITE_FULL, not {exc.sqlite_errorname}"
            return exc
    pytest.fail("precondition: a database capped at 3 pages never reported itself full")


def sqlite_syntax_error() -> sqlite3.Error:
    """SQLite's own ``SQLITE_ERROR``: an error of SQLite that is not a full disk."""
    with closing(sqlite3.connect(":memory:")) as conn:
        try:
            conn.execute("SELEC 1")
        except sqlite3.OperationalError as exc:
            return exc
    pytest.fail("precondition: SQLite accepted SELEC")


def caused_by(cause: BaseException) -> RuntimeError:
    """A failure raised ``from`` ``cause``."""
    try:
        raise RuntimeError("the build failed") from cause
    except RuntimeError as exc:
        return exc


def raised_while_handling(error: BaseException) -> RuntimeError:
    """A failure raised while ``error`` was being handled: ``error`` is its ``__context__``, not its cause."""
    try:
        try:
            raise error
        except BaseException:
            raise RuntimeError("the cleanup failed too")  # noqa: B904 — on purpose: the context, not a cause, is under test
    except RuntimeError as exc:
        return exc


def partial_entry(cause: OSError) -> PartialEntryError:
    """What ``_add_file`` raises when a file fails once its entry has started."""
    try:
        raise PartialEntryError("custom-uploads/logo.png") from cause
    except PartialEntryError as exc:
        return exc


def chain(length: int, root: BaseException) -> BaseException:
    """``root`` as the ``length``-th exception of a chain: the failure, its cause, the cause of that…"""
    top = root
    for index in range(length - 1):
        wrapper = RuntimeError(f"wrapper {index}")
        wrapper.__cause__ = top
        top = wrapper
    return top


class FailingReads:
    """A file open for reading that gives its first block, then fails as a dying disk does (``EIO``)."""

    def __init__(self, handle):
        self._handle = handle
        self.reads = 0

    def read(self, size: int = -1) -> bytes:
        self.reads += 1
        if self.reads > 1:
            raise os_error(errno.EIO)
        return self._handle.read(size)

    def __getattr__(self, name: str):
        return getattr(self._handle, name)

    def __enter__(self):
        return self

    def __exit__(self, *exc_info) -> bool:
        self._handle.close()
        return False


class FillingDisk:
    """A file open for writing on a disk with ``room`` bytes left: the write that does not fit fails with ``ENOSPC``."""

    def __init__(self, handle, room: int):
        self._handle = handle
        self._room = room

    def write(self, data) -> int:
        if len(data) > self._room:
            raise os_error(errno.ENOSPC)
        self._room -= len(data)
        return self._handle.write(data)

    def __getattr__(self, name: str):
        return getattr(self._handle, name)

    def __enter__(self):
        return self

    def __exit__(self, *exc_info) -> bool:
        self._handle.close()
        return False


class FailingDiskOs:
    """``archive``'s ``os``, every call the real one, but the file opened from ``reads_badly`` reads badly and the
    partial archive (``*.part``) is written to a disk with ``room`` bytes left, when they are given."""

    def __init__(self, *, reads_badly: Path | None = None, room: int | None = None):
        self._reads_badly = reads_badly
        self._room = room
        self._failing: dict[int, str] = {}

    def __getattr__(self, name: str):
        return getattr(os, name)

    def open(self, path, flags, *args, **kwargs) -> int:
        fd = os.open(path, flags, *args, **kwargs)
        if self._reads_badly is not None and Path(path) == self._reads_badly:
            self._failing[fd] = "read"
        elif self._room is not None and str(path).endswith(".part"):
            self._failing[fd] = "write"
        return fd

    def fdopen(self, fd: int, *args, **kwargs):
        handle = os.fdopen(fd, *args, **kwargs)
        failing = self._failing.pop(fd, None)
        if failing == "read":
            return FailingReads(handle)
        if failing == "write":
            return FillingDisk(handle, self._room)
        return handle


# =============================================================================
# (a) a run, in the background and in the foreground
# =============================================================================


def test_a_started_backup_runs_in_the_background_to_done(data_dir):
    """(a) The first state comes back at once; the run ends done, with its archive, 0600, in a 0700 folder of its own: the
    kept folder of ``backups/`` (FB-24), under the same job id, no longer in ``.jobs/``."""
    print_section("start_backup → get_job → job_archive")
    first = start_backup(origin="ui", data_dir=data_dir)
    assert is_job_id(first.job_id), f"the job id must be 32 lowercase hex digits: {first.job_id!r}"
    assert (first.status, first.phase, first.origin, first.done_bytes, first.total_bytes, first.file_name) == ("running", "preparing", "ui", 0, 0, None), f"the first state of a run: {first}"
    job = wait_until_finished(first.job_id, data_dir)
    folder = kept_folder(data_dir, job)
    assert job.job_id == first.job_id, "the job keeps its id when it moves to backups/"
    assert (job.status, job.error_code, job.phase) == ("done", None, None), f"the run must end done: {job}"
    assert job.created_at == first.created_at and job.finished_at >= job.created_at, f"created at the start, finished after: {job.created_at} → {job.finished_at}"
    assert job.file_name == archive_name(job.created_at), f"the archive is named after the run's creation time: {job.file_name}"
    assert (job.file_size, job.file_sha256) == file_digest(folder / job.file_name), "the state gives the archive's size and SHA-256"
    assert job.done_bytes == job.total_bytes > 0, f"a finished run has done all its bytes: {job.done_bytes}/{job.total_bytes}"
    assert (job.warnings, job.skipped) == ((), ()), f"nothing was left out of this data directory: {job.warnings}, {job.skipped}"
    assert sorted(os.listdir(folder)) == sorted([STATE_FILE, job.file_name]), f"the kept folder keeps the state and the archive, nothing else: {sorted(os.listdir(folder)) if folder.is_dir() else 'no such folder'}"
    assert job_folders(data_dir) == [], f"a backup that ended done is no longer in .jobs/: {job_folders(data_dir)}"
    assert kept_folders(data_dir) == [folder.name], f"it is the one kept backup of backups/: {kept_folders(data_dir)}"
    assert BackupJob.from_json((folder / STATE_FILE).read_text(encoding="utf-8")) == job, "get_job reads the state on disk"
    if POSIX:
        assert (mode(folder), mode(folder / job.file_name), mode(folder / STATE_FILE)) == (0o700, 0o600, 0o600), "the job folder is 0700, its archive and state 0600"
    assert job_archive(job.job_id, data_dir=data_dir) == (folder / job.file_name, job.file_name), "job_archive gives the archive's path and file name"
    check = check_archive(folder / job.file_name)
    assert check.ok and check.manifest.origin == "ui", f"the archive checks ok and says it was made from the UI: {check}"
    print_success(f"{job.file_name}: {job.file_size} bytes")


def test_a_done_job_records_what_its_archive_holds_once_restored(data_dir):
    """(n) A10 (T-10): the space the backup's contents take once restored, not compressed, is the sum of the sizes its
    manifest lists (the database first, then the files), with the database, the uploads and the broker reports apart. A
    state written before has none of it: the list then says it is not known."""
    print_section("content_bytes")
    job, folder = run_backup(data_dir=data_dir)
    manifest = check_archive(folder / job.file_name).manifest
    assert job.content_bytes == sum(entry.size for entry in manifest.files) > 0, f"the sum of the manifest's sizes: {job.content_bytes}"
    assert job.content_database_bytes == manifest.files[0].size > 0, "the database, the manifest's first entry"
    assert job.content_uploads_bytes == sum(entry.size for entry in manifest.files if entry.path.startswith("custom-uploads/"))
    assert job.content_broker_reports_bytes == sum(entry.size for entry in manifest.files if entry.path.startswith("broker_reports/"))
    assert get_job(job.job_id, data_dir=data_dir) == job, "written in the state on disk"
    older = {key: value for key, value in json.loads(job.to_json()).items() if not key.startswith("content_")}
    assert BackupJob.from_json(json.dumps(older)).content_bytes is None, "a state written before: not known"
    print_success(f"{job.content_bytes} bytes once restored, {job.file_size} in the archive")


def test_a_deleted_job_is_gone_with_its_archive(data_dir):
    job, folder = run_backup(data_dir=data_dir)
    delete_job(job.job_id, data_dir=data_dir)
    assert not folder.exists(), "delete_job removes the job's folder, its archive with it"
    for call in (get_job, job_archive, delete_job):
        with pytest.raises(BackupJobNotFoundError):
            call(job.job_id, data_dir=data_dir)
    print_success("deleted: get_job, job_archive and delete_job → not found")


def test_run_backup_runs_in_the_calling_thread(data_dir):
    """(a) The CLI's run: no thread, the progress reported to the caller, the lock free once it returns."""
    before = set(threading.enumerate())
    phases: list[str] = []
    job, folder = run_backup(origin="cli", data_dir=data_dir, progress=lambda phase, done, total: phases.append(phase))
    assert [thread.name for thread in threading.enumerate() if thread not in before] == [], "run_backup starts no thread"
    assert (job.status, job.origin, folder) == ("done", "cli", kept_folder(data_dir, job)), f"run_backup returns the end state and the folder where the archive is now, the kept one: {job}, {folder}"
    assert get_job(job.job_id, data_dir=data_dir) == job, "the state on disk is the one returned"
    assert phases[0] == "preparing" and phases[-1] == "finalizing" and {"database", "files"} <= set(phases), f"the caller sees every phase: {sorted(set(phases))}"
    assert not jobs._run_lock_held(data_dir), "the lock is free once run_backup returns"
    print_success(f"done in the calling thread, {len(phases)} progress reports")


def test_the_archive_is_named_after_its_creation_time_in_utc():
    created = datetime(2026, 10, 15, 12, 15, 0, tzinfo=timezone(timedelta(hours=2)))
    assert archive_name(created) == "librefolio-backup-20261015-101500.zip", f"12:15+02:00 is 10:15 UTC: {archive_name(created)}"
    print_success(archive_name(created))


def test_the_archive_of_a_job_whose_file_is_gone_is_not_found(data_dir):
    job, folder = run_backup(data_dir=data_dir)
    (folder / job.file_name).unlink()
    with pytest.raises(BackupJobNotFoundError, match="gone"):
        job_archive(job.job_id, data_dir=data_dir)
    print_success("archive removed → BackupJobNotFoundError")


# =============================================================================
# (b) one run at a time
# =============================================================================


@pytest.mark.parametrize("start", [start_backup, run_backup], ids=["start_backup", "run_backup"])
def test_a_backup_is_refused_while_the_run_lock_is_held(data_dir, start):
    """(b) The lock is held by a run elsewhere: the start is refused, and leaves no job behind."""
    with lock_held(data_dir):
        with pytest.raises(BackupBusyError):
            start(data_dir=data_dir)
        assert job_folders(data_dir) == [], f"a refused start creates no job: {job_folders(data_dir)}"
    job, _ = run_backup(data_dir=data_dir)
    assert job.status == "done", "once the lock is released, a backup runs"
    print_success(f"{start.__name__} refused while the lock was held, a run after it succeeded")


def test_while_a_backup_runs_its_archive_is_not_ready_it_cannot_be_deleted_and_no_other_starts(data_dir, gate):
    """(a)(b) A run in progress, held at the gate: it reads as running, the lock being held by its own thread."""
    print_section("A run in progress")
    job = start_backup(data_dir=data_dir)
    assert gate.entered.wait(DEADLINE_S), "precondition: the run reached its build"
    assert get_job(job.job_id, data_dir=data_dir).status == "running", "a run in progress reads as running"
    with pytest.raises(BackupJobStateError) as not_ready:
        job_archive(job.job_id, data_dir=data_dir)
    with pytest.raises(BackupJobStateError) as running:
        delete_job(job.job_id, data_dir=data_dir)
    assert (not_ready.value.status, running.value.status) == ("running", "running"), "both errors say the job is running"
    for other in (start_backup, run_backup):
        with pytest.raises(BackupBusyError):
            other(data_dir=data_dir)
    assert job_folders(data_dir) == [job.job_id], f"the refused starts created nothing, the running job was not deleted: {job_folders(data_dir)}"
    gate.opened.set()
    assert wait_until_finished(job.job_id, data_dir).status == "done", "once the gate opens, the run ends done"
    print_success("running: not ready, not deletable, busy for others; then done")


# =============================================================================
# (c) a run that died with its process
# =============================================================================


def test_a_running_state_with_a_free_lock_reads_as_interrupted_and_is_written_down(data_dir):
    """(c) The lock is what says running: free, the run is dead. The interruption is persisted, not recomputed."""
    print_section("A dead run")
    created = datetime.now(UTC) - timedelta(minutes=5)
    job = write_job(data_dir, status="running", created=created)
    read = get_job(job.job_id, data_dir=data_dir)
    assert (read.status, read.error_code, read.phase) == ("failed", "backup_interrupted", None), f"a running state nobody holds the lock for is an interrupted run: {read}"
    assert read.finished_at is not None and read.finished_at >= created, f"the interruption is dated: {read.finished_at}"
    stored = BackupJob.from_json((job_dir(data_dir, job.job_id) / STATE_FILE).read_text(encoding="utf-8"))
    assert stored == read, f"the interruption is written down: {stored}"
    assert get_job(job.job_id, data_dir=data_dir) == read, "a second read gives the same state, with the same date"
    with pytest.raises(BackupJobStateError) as raised:
        job_archive(job.job_id, data_dir=data_dir)
    assert raised.value.status == "failed", "an interrupted job has no archive to give"
    delete_job(job.job_id, data_dir=data_dir)
    assert job_folders(data_dir) == [], "an interrupted job can be deleted"
    print_success("running + free lock → failed/backup_interrupted, persisted")


def test_a_running_state_stays_running_while_its_lock_is_held(data_dir):
    job = write_job(data_dir, status="running", created=datetime.now(UTC) - timedelta(minutes=5))
    state = job_dir(data_dir, job.job_id) / STATE_FILE
    before = state.read_bytes()
    with lock_held(data_dir):
        assert get_job(job.job_id, data_dir=data_dir) == job, "with the lock held, the run is alive: it reads as running, unchanged"
    assert state.read_bytes() == before, "reading a live run writes nothing"
    print_success("running + held lock → running")


# =============================================================================
# (d) how a run ends
# =============================================================================


def test_a_failed_build_ends_the_job_failed_with_its_work_files_removed_and_the_lock_free(data_dir, monkeypatch):
    """(d) Any error of the build: failed/backup_failed, only the state left in the folder, the next start runs."""
    broken = BrokenBuild(jobs.build_archive)
    monkeypatch.setattr(jobs, "build_archive", broken)
    job = wait_until_finished(start_backup(data_dir=data_dir).job_id, data_dir)
    assert (job.status, job.error_code, job.phase, job.file_name) == ("failed", "backup_failed", None, None), f"a failed build ends the job failed/backup_failed: {job}"
    assert job.finished_at is not None, "a failed job is dated"
    assert broken.work is not None and broken.left == ["app.db", archive_name(job.created_at) + ".part", "scratch"], f"barrier: the build wrote its work files in the work folder: {broken.left}"
    assert not broken.work.exists(), f"the work folder (copy, partial archive, folders) is removed: {broken.work}"
    assert os.listdir(job_dir(data_dir, job.job_id)) == [STATE_FILE], f"only the state is on the data directory: {os.listdir(job_dir(data_dir, job.job_id))}"
    assert not jobs._run_lock_held(data_dir), "the lock is released after a failure"
    following = wait_until_finished(start_backup(data_dir=data_dir).job_id, data_dir)
    assert (following.status, broken.calls) == ("done", 2), f"the next start runs a real build to done: {following.status}, {broken.calls} builds"
    print_success("failed/backup_failed, work files removed, next run done")


def test_without_enough_space_the_job_fails_with_backup_no_space(data_dir, monkeypatch):
    no_space(monkeypatch)
    job = wait_until_finished(start_backup(data_dir=data_dir).job_id, data_dir)
    assert (job.status, job.error_code, job.file_name) == ("failed", "backup_no_space", None), f"no space: failed/backup_no_space, no archive: {job}"
    assert os.listdir(job_dir(data_dir, job.job_id)) == [STATE_FILE], "nothing but the state in the job folder"
    assert not work_folder(data_dir, job.job_id).exists(), "and the work folder is removed"
    assert not jobs._run_lock_held(data_dir), "the lock is released"
    print_success("failed/backup_no_space")


@pytest.mark.parametrize("outcome", ["done", "backup_failed", "backup_no_space"])
def test_the_final_state_is_on_disk_before_the_lock_is_released(data_dir, monkeypatch, outcome):
    """(d) Released first, the lock would let a reader find a running state with a free lock: an interrupted run."""
    if outcome == "backup_failed":
        monkeypatch.setattr(jobs, "build_archive", BrokenBuild(jobs.build_archive))
    elif outcome == "backup_no_space":
        no_space(monkeypatch)
    releases = watch_releases(data_dir, monkeypatch)
    job, _ = run_backup(data_dir=data_dir)
    assert (job.error_code or job.status) == outcome, f"precondition: the run ended {outcome}: {job}"
    held = [release for release in releases if release.held]
    assert held, "the run released no lock it held"
    at_release = held[-1]
    expected = sorted([STATE_FILE, *([job.file_name] if job.file_name else [])])
    if outcome == "done":
        # FB-24: the final state is written, then the folder moves to backups/, and only then is the lock released.
        name = kept_folder(data_dir, job).name
        assert at_release.states == {} and at_release.listing == {}, f"a backup that ended done has left .jobs/ when the lock is released: {at_release.states}, {at_release.listing}"
        assert at_release.kept_states == {name: json.loads(job.to_json())}, f"when the run released its lock, the kept folder holds the final state: {at_release.kept_states}"
        assert at_release.kept_listing == {name: expected}, f"and the work files already removed: {at_release.kept_listing}"
    else:
        assert at_release.states == {job.job_id: json.loads(job.to_json())}, f"when the run released its lock, the state on disk must already be the final one: {at_release.states}"
        assert at_release.listing == {job.job_id: expected}, f"and the work files already removed: {at_release.listing}"
        assert at_release.kept_states == {}, f"a failed backup is never kept: {at_release.kept_states}"
    print_success(f"{outcome}: final state written, then the lock released")


@pytest.mark.parametrize(
    ("cause", "error_code"),
    [
        pytest.param(errno.ENOSPC, "backup_no_space", id="ENOSPC"),
        pytest.param(EDQUOT, "backup_no_space", id="EDQUOT", marks=needs_edquot),
        pytest.param(errno.EIO, "backup_failed", id="EIO"),
    ],
)
def test_a_file_that_fails_while_archived_ends_the_job_by_its_cause(data_dir, monkeypatch, cause, error_code):
    """(d) ``PartialEntryError``: a full disk or quota behind it is ``backup_no_space``, any other cause ``backup_failed``."""
    print_section("A build that stops after the space check")
    error = os_error(cause)

    def stopped_build(data_dir, work_dir, target, **kwargs):
        target.with_name(target.name + ".part").write_bytes(b"PK part of an archive")
        raise PartialEntryError("custom-uploads/logo.png") from error

    monkeypatch.setattr(jobs, "build_archive", stopped_build)
    cleanup = watch_cleanup(monkeypatch)
    job, folder = run_backup(data_dir=data_dir)
    assert (job.status, job.error_code, job.file_name) == ("failed", error_code, None), f"{errno.errorcode[cause]} behind the failure: failed/{error_code}, no archive: {job}"
    assert cleanup == [[archive_name(job.created_at) + ".part"]], f"the partial archive was in the work folder when the run ended: {cleanup}"
    assert not work_folder(data_dir, job.job_id).exists(), "the work folder is removed, the partial archive with it"
    assert os.listdir(folder) == [STATE_FILE], f"and only the state is left: {os.listdir(folder)}"
    assert not jobs._run_lock_held(data_dir), "the lock is released"
    print_success(f"{errno.errorcode[cause]} → {error_code}, partial archive removed")


def test_a_file_that_fails_while_it_is_read_ends_the_job_failed_and_its_partial_archive_removed(data_dir, monkeypatch):
    """(d) A real build: logo.png reads its first block, then fails (``EIO``). Part of it is in the archive already, so
    the build stops instead of leaving it out; the job ends ``backup_failed`` and the partial archive is removed."""
    monkeypatch.setattr(archive, "_CHUNK", 256)
    monkeypatch.setattr(archive, "os", FailingDiskOs(reads_badly=data_dir / "custom-uploads" / "logo.png"))
    cleanup = watch_cleanup(monkeypatch)
    job, folder = run_backup(data_dir=data_dir)
    assert (job.status, job.error_code, job.file_name, job.skipped) == ("failed", "backup_failed", None, ()), f"a file failing half-way stops the backup, it is not left out: {job}"
    assert len(cleanup) == 1 and archive_name(job.created_at) + ".part" in cleanup[0], f"the build had written part of the archive in the work folder when it stopped: {cleanup}"
    assert not work_folder(data_dir, job.job_id).exists(), "the partial archive is removed with the work folder"
    assert os.listdir(folder) == [STATE_FILE], f"only the state is left: {os.listdir(folder)}"
    print_success("read error half-way → backup_failed, partial archive removed")


def test_a_disk_that_fills_up_while_the_archive_is_written_ends_the_job_with_backup_no_space(data_dir, monkeypatch):
    """(d) A real build on a disk with 256 bytes left once the space was checked: the archive's writes fail with
    ``ENOSPC``, the job ends ``backup_no_space`` (not ``backup_failed``) and the partial archive is removed."""
    monkeypatch.setattr(archive, "os", FailingDiskOs(room=256))
    cleanup = watch_cleanup(monkeypatch)
    job, folder = run_backup(data_dir=data_dir)
    assert (job.status, job.error_code, job.file_name) == ("failed", "backup_no_space", None), f"a disk full during the build is backup_no_space: {job}"
    assert len(cleanup) == 1 and archive_name(job.created_at) + ".part" in cleanup[0], f"the build had started the archive in the work folder when the disk was full: {cleanup}"
    assert not work_folder(data_dir, job.job_id).exists(), "the partial archive and the database copy are removed with the work folder"
    assert os.listdir(folder) == [STATE_FILE], f"only the state is left: {os.listdir(folder)}"
    assert not jobs._run_lock_held(data_dir), "the lock is released"
    print_success("disk full while writing → backup_no_space")


def test_a_database_copy_that_finds_the_disk_full_ends_the_job_with_backup_no_space(data_dir, monkeypatch):
    """(d) ``VACUUM INTO`` on a full disk raises SQLite's ``SQLITE_FULL``: a lack of space, not a failure of the build."""
    full = sqlite_full_error()

    def copy_on_a_full_disk(source: Path, target: Path):
        raise full

    monkeypatch.setattr(archive, "snapshot_database", copy_on_a_full_disk)
    job, folder = run_backup(data_dir=data_dir)
    assert (job.status, job.error_code, job.file_name) == ("failed", "backup_no_space", None), f"SQLITE_FULL from the copy is backup_no_space: {job}"
    assert os.listdir(folder) == [STATE_FILE], f"nothing but the state in the job folder: {os.listdir(folder)}"
    print_success("SQLITE_FULL → backup_no_space")


def spoiled_page(path: Path) -> None:
    """The pages after the first are overwritten: the schema opens, the tables do not read."""
    with path.open("r+b") as handle:
        handle.seek(4096)
        handle.write(b"\xff" * (path.stat().st_size - 4096))


def cut_short(path: Path) -> None:
    os.truncate(path, path.stat().st_size // 2)


def no_database(path: Path) -> None:
    path.write_bytes(b"not a database, whatever its name says. " * 400)


@pytest.mark.parametrize("spoil", [spoiled_page, cut_short, no_database])
def test_a_database_that_cannot_be_read_ends_the_job_with_a_code_of_its_own(data_dir, spoil):
    """(d) The live database is damaged for certain: SQLite says so (``SQLITE_CORRUPT``, ``SQLITE_NOTADB``)."""
    live = data_dir / DATABASE_ENTRY
    for beside in live.parent.glob("app.db-*"):
        beside.unlink()
    spoil(live)
    job, folder = run_backup(data_dir=data_dir)
    assert (job.status, job.error_code, job.file_name) == ("failed", "backup_database_damaged", None), f"{job}"
    assert os.listdir(folder) == [STATE_FILE] and BackupJob.from_json((folder / STATE_FILE).read_text(encoding="utf-8")).error_code == "backup_database_damaged"
    print_success(f"{spoil.__name__} → backup_database_damaged")


def sqlite_error(code: int) -> sqlite3.DatabaseError:
    error = sqlite3.DatabaseError("made up")
    error.sqlite_errorcode = code
    return error


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        pytest.param(sqlite3.SQLITE_CORRUPT, "backup_database_damaged", id="corrupt"),
        pytest.param(sqlite3.SQLITE_CORRUPT_INDEX, "backup_database_damaged", id="corrupt-extended"),
        pytest.param(sqlite3.SQLITE_NOTADB, "backup_database_damaged", id="not-a-database"),
        pytest.param(sqlite3.SQLITE_IOERR, "backup_failed", id="a-read-error-may-pass"),
        pytest.param(sqlite3.SQLITE_IOERR_READ, "backup_failed", id="a-read-error-extended"),
        pytest.param(sqlite3.SQLITE_BUSY, "backup_failed", id="busy"),
        pytest.param(sqlite3.SQLITE_FULL, "backup_no_space", id="full"),
    ],
)
def test_only_a_certain_damage_has_the_code(data_dir, monkeypatch, code, expected):
    """(d) The copy of the live database fails: what may pass by itself stays ``backup_failed``."""

    class Failing:
        def execute(self, statement: str, *_args):
            if statement.startswith("VACUUM"):
                raise sqlite_error(code)

        def close(self) -> None: ...

    monkeypatch.setattr(snapshot, "sqlite3", SimpleNamespace(**{**vars(sqlite3), "connect": lambda *_args, **_kwargs: Failing()}))
    job, _folder = run_backup(data_dir=data_dir)
    assert (job.status, job.error_code) == ("failed", expected), f"{job}"
    print_success(f"{code} → {expected}")


def test_a_damaged_copy_says_nothing_of_the_live_database(data_dir, monkeypatch):
    """(d) The live database was copied whole; the copy, on the disk of the work folder, does not read back."""

    def unreadable(_path: Path):
        raise sqlite_error(sqlite3.SQLITE_CORRUPT)

    monkeypatch.setattr(snapshot, "describe_database", unreadable)
    job, _folder = run_backup(data_dir=data_dir)
    assert (job.status, job.error_code) == ("failed", "backup_failed"), f"{job}"
    print_success("the copy unreadable → backup_failed")


# =============================================================================
# (e) retention
# =============================================================================


def unreadable_job(data_dir: Path, content: bytes | None, dated: datetime) -> str:
    """A job folder whose state cannot be read (``None``: there is none), dated ``dated``."""
    job_id = uuid.uuid4().hex
    folder = ensure_private_dir(job_dir(data_dir, job_id), data_dir)
    if content is not None:
        (folder / STATE_FILE).write_bytes(content)
    date_folder(folder, dated)
    return job_id


def strangers(data_dir: Path, outside: Path) -> list[Path]:
    """What lives in the jobs folder without being a job folder: none of it is ever removed."""
    old = NOW - timedelta(hours=3)
    folder = ensure_private_dir(jobs_dir(data_dir), data_dir)
    finished = BackupJob(job_id=VALID_ID, origin="ui", status="done", phase=None, done_bytes=1, total_bytes=1, created_at=old, finished_at=old)
    places = [folder / "notes", folder / ("ABCDEF" * 5 + "AB"), outside]
    for place in places:
        place.mkdir()
        (place / STATE_FILE).write_text(finished.to_json(), encoding="utf-8")
        date_folder(place, old)
    plain_file = folder / uuid.uuid4().hex
    plain_file.write_bytes(b"a file named like a job")
    link = folder / uuid.uuid4().hex
    link.symlink_to(outside, target_is_directory=True)
    return [*places, plain_file, link, outside / STATE_FILE]


@needs_symlinks
def test_retention_removes_what_ended_more_than_an_hour_ago_and_nothing_else(data_dir, tmp_path):
    """(e) Finished more than 1 h ago, dead runs started more than 1 h ago, unreadable folders dated more than 1 h ago."""
    print_section("Retention")
    assert timedelta(hours=1) == JOB_RETENTION, f"a finished job is kept one hour, not {JOB_RETENTION}"
    with lock_held(data_dir):
        pass  # the lock file exists, free: as after any run
    hour = JOB_RETENTION
    removed = {
        "done 61 min ago": write_job(data_dir, status="done", created=NOW - 2 * hour, finished=NOW - hour - timedelta(minutes=1)).job_id,
        "failed 1 h and 1 µs ago": write_job(data_dir, status="failed", error_code="backup_failed", created=NOW - 2 * hour, finished=NOW - hour - timedelta(microseconds=1)).job_id,
        "dead run started 2 h ago": write_job(data_dir, status="running", created=NOW - 2 * hour).job_id,
        "unreadable state, folder 2 h old": unreadable_job(data_dir, b"{not json", NOW - 2 * hour),
        "no state, folder 2 h old": unreadable_job(data_dir, None, NOW - 2 * hour),
    }
    kept = {
        "done 59 min ago": write_job(data_dir, status="done", created=NOW - 2 * hour, finished=NOW - hour + timedelta(minutes=1)).job_id,
        "failed exactly 1 h ago": write_job(data_dir, status="failed", error_code="backup_no_space", created=NOW - 2 * hour, finished=NOW - hour).job_id,
        "dead run started 10 min ago": write_job(data_dir, status="running", created=NOW - timedelta(minutes=10)).job_id,
        "unreadable state, folder 5 min old": unreadable_job(data_dir, b"{not json", NOW - timedelta(minutes=5)),
    }
    others = strangers(data_dir, tmp_path / "outside")
    count = remove_expired_jobs(data_dir, now=NOW)
    left = [label for label, job_id in removed.items() if job_dir(data_dir, job_id).exists()]
    lost = [label for label, job_id in kept.items() if not job_dir(data_dir, job_id).exists()]
    assert not left, f"jobs that ended more than an hour ago must be removed: {left}"
    assert not lost, f"jobs that ended an hour ago or less must be kept: {lost}"
    assert count == len(removed), f"remove_expired_jobs says how many it removed: {count}, expected {len(removed)}"
    assert all(os.path.lexists(path) for path in others), f"what is not a job folder is never touched: {[str(path) for path in others if not os.path.lexists(path)]}"
    assert lock_path(data_dir).exists(), "the lock file stays"
    print_success(f"{count} removed, {len(kept)} kept, {len(others)} strangers untouched")


def test_retention_keeps_a_running_job_whose_lock_is_held(data_dir):
    running = write_job(data_dir, status="running", created=NOW - 2 * JOB_RETENTION)
    finished = write_job(data_dir, status="done", created=NOW - 3 * JOB_RETENTION, finished=NOW - 2 * JOB_RETENTION)
    with lock_held(data_dir):
        count = remove_expired_jobs(data_dir, now=NOW)
    assert job_dir(data_dir, running.job_id).exists(), "a run that holds the lock is alive, however long it has run: kept"
    assert not job_dir(data_dir, finished.job_id).exists(), "a job finished two hours ago is removed meanwhile"
    assert count == 1, f"one job removed: {count}"
    print_success("running with its lock held: kept")


def test_the_next_backup_removes_the_jobs_that_expired(data_dir):
    real_now = datetime.now(UTC)
    expired = write_job(data_dir, status="done", created=real_now - 3 * JOB_RETENTION, finished=real_now - 2 * JOB_RETENTION)
    job, folder = run_backup(data_dir=data_dir)
    assert job_folders(data_dir) == [], f"the next start removed the job that finished two hours ago ({expired.job_id}), and the new backup is kept elsewhere: {job_folders(data_dir)}"
    assert kept_folders(data_dir) == [folder.name], f"the new backup is in backups/: {kept_folders(data_dir)}"
    print_success("expired job removed by the next start")


@pytest.fixture
def frozen_now(monkeypatch) -> datetime:
    """``jobs._now`` fixed at ``NOW``: a job's age is the one its state was written with, never one waited for."""
    monkeypatch.setattr(jobs, "_now", lambda: NOW)
    return NOW


def finished_job(data_dir: Path, *, finished: datetime, status: str = "done", error_code: str | None = None) -> tuple[BackupJob, Path]:
    """A job that finished at ``finished``, as its run left it on disk: its ``state.json`` and, when done, its archive."""
    job_id = uuid.uuid4().hex
    folder = ensure_private_dir(job_dir(data_dir, job_id), data_dir)
    created = finished - timedelta(minutes=1)
    file_name = file_size = file_sha256 = None
    if status == "done":
        file_name = archive_name(created)
        (folder / file_name).write_bytes(b"PK the archive of job " + job_id.encode("ascii"))
        file_size, file_sha256 = file_digest(folder / file_name)
    job = BackupJob(
        job_id=job_id,
        origin="ui",
        status=status,
        phase=None,
        done_bytes=100,
        total_bytes=100,
        created_at=created,
        finished_at=finished,
        file_name=file_name,
        file_size=file_size,
        file_sha256=file_sha256,
        error_code=error_code,
    )
    (folder / STATE_FILE).write_text(job.to_json(), encoding="utf-8")
    return job, folder


def expect_not_found(read, job_id: str, data_dir: Path) -> None:
    """``read`` of a job past its retention must answer ``BackupJobNotFoundError``, whatever the job held."""
    try:
        answer = read(job_id, data_dir=data_dir)
    except BackupJobNotFoundError:
        return
    pytest.fail(f"{read.__name__} of a job that finished more than {JOB_RETENTION} ago must answer BackupJobNotFoundError, it answered {answer!r}")


FINISHED = [
    pytest.param("done", None, id="done"),
    pytest.param("failed", "backup_failed", id="failed"),
    pytest.param("failed", "backup_no_space", id="no-space"),
    pytest.param("failed", "backup_interrupted", id="interrupted"),
]


@pytest.mark.parametrize(("status", "error_code"), FINISHED)
def test_a_finished_job_read_after_the_retention_is_not_found_and_its_folder_is_gone(data_dir, frozen_now, status, error_code):
    """(e) One microsecond past the hour, a read answers that there is no such job and removes its folder.

    The age is the one ``finished_at`` gives, whatever the outcome: a failure, or an interruption an earlier read wrote
    down, expires like an archive. The job that finished exactly an hour ago, beside it, still reads and is left alone.
    """
    print_section(f"Retention on read: {status} {error_code or ''}".strip())
    expired, folder = finished_job(data_dir, finished=frozen_now - JOB_RETENTION - timedelta(microseconds=1), status=status, error_code=error_code)
    kept, kept_folder = finished_job(data_dir, finished=frozen_now - JOB_RETENTION, status=status, error_code=error_code)
    kept_files = sorted(os.listdir(kept_folder))
    expect_not_found(get_job, expired.job_id, data_dir)
    assert not os.path.lexists(folder), f"the read must remove the folder of the expired job, state and archive included; it still holds {sorted(os.listdir(folder))}"
    expect_not_found(get_job, expired.job_id, data_dir)
    assert get_job(kept.job_id, data_dir=data_dir) == kept, "a job that finished exactly an hour ago is within the retention: it must read as written"
    assert sorted(os.listdir(kept_folder)) == kept_files, f"the read of the expired job must leave the other jobs alone: {sorted(os.listdir(kept_folder))} != {kept_files}"
    print_success(f"{status} {error_code or ''}: 1 h + 1 µs → not found, folder removed; exactly 1 h → read")


def test_the_archive_of_a_job_past_its_retention_is_never_served(data_dir, frozen_now):
    """(e) The download reads the job first: one microsecond past the hour there is no archive to serve, and it is removed."""
    expired, folder = finished_job(data_dir, finished=frozen_now - JOB_RETENTION - timedelta(microseconds=1))
    assert (folder / expired.file_name).is_file(), "precondition: the expired job's archive is on disk"
    expect_not_found(job_archive, expired.job_id, data_dir)
    assert not os.path.lexists(folder), "the read must remove the expired job's folder, its archive with it"
    print_success("archive 1 h + 1 µs after the end: not served, removed")


@pytest.mark.parametrize("age", [pytest.param(timedelta(0), id="just-finished"), pytest.param(timedelta(minutes=59), id="59-min"), pytest.param(JOB_RETENTION, id="exactly-1-h")])
def test_a_finished_job_within_the_retention_still_reads_and_serves_its_archive(data_dir, frozen_now, age):
    """(e) Up to the hour included, the job reads as written, its archive is served, and reading it changes nothing."""
    job, folder = finished_job(data_dir, finished=frozen_now - age)
    state = (folder / STATE_FILE).read_bytes()
    assert get_job(job.job_id, data_dir=data_dir) == job, f"a job that finished {age} ago is within the retention: it must read as written"
    assert job_archive(job.job_id, data_dir=data_dir) == (folder / job.file_name, job.file_name), f"the archive of a job that finished {age} ago must still be served"
    assert (folder / STATE_FILE).read_bytes() == state, "reading a finished job within the retention must write nothing"
    assert sorted(os.listdir(folder)) == sorted([STATE_FILE, job.file_name]), f"its folder must keep its state and its archive: {sorted(os.listdir(folder))}"
    print_success(f"finished {age} ago: read, archive served")


# =============================================================================
# (f) a job id is never a path
# =============================================================================


NOT_JOB_IDS = [
    pytest.param("../x", id="parent-folder"),
    pytest.param("a" * 31, id="31-hex"),
    pytest.param("a" * 33, id="33-hex"),
    pytest.param(VALID_ID.upper(), id="uppercase-hex"),
    pytest.param("", id="empty"),
    pytest.param(VALID_ID + "\n", id="trailing-newline"),
    pytest.param("../" + VALID_ID[3:], id="parent-folder-32-chars"),
]


def plant_decoy(data_dir: Path, value: str) -> Path | None:
    """A finished job, with its archive, where a path built from ``value`` below the jobs folder would land."""
    if not value:
        return None
    folder = jobs_dir(data_dir) / value
    os.makedirs(folder)
    created = datetime.now(UTC) - timedelta(minutes=1)
    decoy = BackupJob(job_id=value, origin="ui", status="done", phase=None, done_bytes=1, total_bytes=1, created_at=created, finished_at=created, file_name="decoy.zip", file_size=5, file_sha256="0" * 64)
    (folder / STATE_FILE).write_text(decoy.to_json(), encoding="utf-8")
    (folder / "decoy.zip").write_bytes(b"decoy")
    return folder


@pytest.mark.parametrize("value", NOT_JOB_IDS)
def test_a_job_id_is_never_a_path(data_dir, value):
    """(f) Even with a finished job where the path would land, what is not a job id is not found and nothing is removed."""
    ensure_private_dir(jobs_dir(data_dir), data_dir)
    decoy = plant_decoy(data_dir, value)
    for call in (get_job, job_archive, delete_job):
        with pytest.raises(BackupJobNotFoundError):
            call(value, data_dir=data_dir)
    if decoy is not None:
        assert sorted(os.listdir(decoy)) == sorted([STATE_FILE, "decoy.zip"]), f"the folder at {decoy} must be left as it was: {sorted(os.listdir(decoy))}"
    print_success(f"{value!r}: not found, nothing touched")


def test_an_uppercase_id_never_reaches_the_job_it_spells(data_dir):
    """(f) On a case-insensitive file system the uppercase id would open the real job's folder: it is refused first."""
    job, folder = run_backup(data_dir=data_dir)
    for call in (get_job, job_archive, delete_job):
        with pytest.raises(BackupJobNotFoundError):
            call(job.job_id.upper(), data_dir=data_dir)
    assert get_job(job.job_id, data_dir=data_dir) == job and (folder / job.file_name).is_file(), "the real job is untouched"
    print_success("uppercase id refused, real job untouched")


# =============================================================================
# (g) the state file
# =============================================================================


def test_a_job_state_reads_back_as_written_and_ignores_what_it_does_not_know():
    job = BackupJob(
        job_id=VALID_ID,
        origin="cli",
        status="done",
        phase=None,
        done_bytes=10,
        total_bytes=10,
        created_at=datetime(2026, 10, 15, 10, 15, tzinfo=UTC),
        finished_at=datetime(2026, 10, 15, 10, 16, tzinfo=UTC),
        file_name="librefolio-backup-20261015-101500.zip",
        file_size=10,
        file_sha256="a" * 64,
        warnings=("files_skipped",),
        skipped=("custom-uploads/link",),
    )
    assert BackupJob.from_json(job.to_json()) == job, "to_json then from_json gives the same job"
    data = json.loads(job.to_json())
    data.update(added_by_a_later_version=True, eta_seconds=12)
    assert BackupJob.from_json(json.dumps(data)) == job, "unknown keys are ignored"
    older = {key: value for key, value in json.loads(job.to_json()).items() if key not in ("warnings", "skipped", "error_code")}
    assert BackupJob.from_json(json.dumps(older)) == replace(job, warnings=(), skipped=(), error_code=None), "a state without the optional keys reads with their defaults"
    print_success("round trip; unknown keys ignored; missing optional keys defaulted")


def test_a_state_file_with_unknown_keys_is_read_from_disk(data_dir):
    job, folder = run_backup(data_dir=data_dir)
    data = json.loads((folder / STATE_FILE).read_text(encoding="utf-8"))
    data["written_by_a_newer_version"] = {"anything": [1, 2, 3]}
    (folder / STATE_FILE).write_text(json.dumps(data), encoding="utf-8")
    assert get_job(job.job_id, data_dir=data_dir) == job, "get_job ignores the keys it does not know"
    print_success("state with an unknown key read")


@needs_symlinks
def test_a_job_keeps_at_most_50_left_out_entries(data_dir):
    links = [f"custom-uploads/link-{index:02d}" for index in range(60)]
    for entry in links:
        (data_dir / entry).symlink_to("nowhere")
    job, _ = run_backup(data_dir=data_dir)
    assert (job.status, job.warnings) == ("done", ("files_skipped",)), f"links left out: done, with the warning files_skipped: {job}"
    assert len(job.skipped) == len(set(job.skipped)) == 50, f"the state keeps 50 distinct left-out entries of the 60, not {len(job.skipped)}"
    assert set(job.skipped) <= set(links), f"every kept entry is one of the links: {sorted(set(job.skipped) - set(links))}"
    print_success("60 left out → 50 kept")


# =============================================================================
# (h) without fcntl
# =============================================================================


@pytest.fixture
def without_fcntl(monkeypatch) -> None:
    """Not POSIX: the run lock is a lock of the process, from a registry of this test only."""
    monkeypatch.setattr(jobs, "fcntl", None)
    monkeypatch.setattr(jobs, "_PROCESS_LOCKS", {})


def test_without_fcntl_runs_are_still_one_at_a_time_within_the_process(data_dir, without_fcntl):
    ensure_private_dir(jobs_dir(data_dir), data_dir)
    first, second = jobs._RunLock(lock_path(data_dir)), jobs._RunLock(lock_path(data_dir))
    assert first.try_acquire(), "precondition: the lock is free"
    try:
        assert not second.try_acquire(), "a second holder is refused while the first holds the lock"
        for start in (start_backup, run_backup):
            with pytest.raises(BackupBusyError):
                start(data_dir=data_dir)
        assert job_folders(data_dir) == [], "the refused starts created nothing"
    finally:
        first.release()
    assert second.try_acquire(), "once released, the lock can be taken again"
    second.release()
    job, _ = run_backup(data_dir=data_dir)
    assert job.status == "done", f"a run under the process lock ends done: {job}"
    print_success("process-local lock: one run at a time")


def test_without_fcntl_a_running_job_still_reads_as_running(data_dir, without_fcntl, gate):
    """(h) The process lock serialises the runs; the job state must still tell a live run from a dead one."""
    job = start_backup(data_dir=data_dir)
    assert gate.entered.wait(DEADLINE_S), "precondition: the run reached its build"
    during = get_job(job.job_id, data_dir=data_dir)
    gate.opened.set()
    wait_until_finished(job.job_id, data_dir)
    final = get_job(job.job_id, data_dir=data_dir)
    assert during.status == "running", f"a run in progress read as {during.status}/{during.error_code} (written down, then overwritten: it ended {final.status}): _run_lock_held returns False when backups/.jobs/.lock does not exist, and the process-local lock never creates that file"
    print_success("running job reads as running without fcntl")


# =============================================================================
# (i) what counts as a lack of space
# =============================================================================


OUT_OF_SPACE = [
    pytest.param(lambda: os_error(errno.ENOSPC), id="ENOSPC"),
    pytest.param(lambda: os_error(EDQUOT), id="EDQUOT", marks=needs_edquot),
    pytest.param(sqlite_full_error, id="SQLITE_FULL"),
    pytest.param(lambda: partial_entry(os_error(errno.ENOSPC)), id="partial-entry-caused-by-ENOSPC"),
    pytest.param(lambda: caused_by(sqlite_full_error()), id="caused-by-SQLITE_FULL"),
    pytest.param(lambda: raised_while_handling(os_error(errno.ENOSPC)), id="raised-while-handling-ENOSPC"),
    pytest.param(lambda: caused_by(raised_while_handling(os_error(EDQUOT))), id="context-of-a-cause", marks=needs_edquot),
    pytest.param(lambda: chain(8, os_error(errno.ENOSPC)), id="eighth-of-the-chain"),
]

NOT_OUT_OF_SPACE = [
    pytest.param(lambda: OSError("an error without errno"), id="errno-None"),
    pytest.param(lambda: os_error(errno.EIO), id="EIO"),
    pytest.param(lambda: PermissionError(errno.EACCES, os.strerror(errno.EACCES)), id="EACCES"),
    pytest.param(lambda: RuntimeError("the build failed"), id="RuntimeError"),
    pytest.param(sqlite_syntax_error, id="SQLITE_ERROR"),
    pytest.param(lambda: sqlite3.OperationalError("database or disk is full"), id="SQLite-message-without-its-code"),
    pytest.param(lambda: partial_entry(os_error(errno.EIO)), id="partial-entry-caused-by-EIO"),
    pytest.param(lambda: chain(9, os_error(errno.ENOSPC)), id="ninth-of-the-chain"),
]


@pytest.mark.parametrize("make", OUT_OF_SPACE)
def test_a_full_disk_or_quota_is_a_lack_of_space_itself_or_as_a_cause(make):
    """(i) The file system's full disk or quota, or SQLite's SQLITE_FULL, as the failure or among its 8 first links."""
    error = make()
    assert jobs.out_of_space(error) is True, f"{type(error).__name__}: {error} must count as a lack of space"
    print_success(f"{type(error).__name__} → lack of space")


@pytest.mark.parametrize("make", NOT_OUT_OF_SPACE)
def test_any_other_failure_is_not_a_lack_of_space(make):
    """(i) Neither another errno nor SQLite's words without its code: those end as backup_failed, with the cause logged."""
    error = make()
    assert jobs.out_of_space(error) is False, f"{type(error).__name__}: {error} must not count as a lack of space"
    print_success(f"{type(error).__name__} → not a lack of space")


@pytest.mark.parametrize("link", ["__cause__", "__context__"])
def test_a_cycle_of_causes_ends_the_walk(link):
    """(i) Two failures that are each other's cause (or context): the walk ends, and finds no lack of space."""
    first, second = RuntimeError("first"), RuntimeError("second")
    setattr(first, link, second)
    setattr(second, link, first)
    answers: list[bool] = []
    walker = threading.Thread(target=lambda: answers.append(jobs.out_of_space(first)), name="out-of-space-walk", daemon=True)
    walker.start()
    walker.join(WALK_DEADLINE_S)
    assert not walker.is_alive(), f"out_of_space was still walking a cycle of {link} after {WALK_DEADLINE_S}s: the walk must be bounded"
    assert answers == [False], f"a cycle without a full disk is no lack of space: {answers}"
    print_success(f"cycle of {link} → walk ended, False")


# =============================================================================
# (j) backup_in_progress
# =============================================================================


def check_lock_path(data_dir: Path) -> Path:
    """The lock of the restore checks (lot B2b): held while an archive is checked, in its request's thread or after."""
    return stages_dir(data_dir) / STAGE_LOCK_FILE


#: The two locks ``backup_in_progress`` asks about, by what holds them.
LOCKS = {"a-backup": lock_path, "a-restore-check": check_lock_path}


def everything_below(root: Path) -> list[str]:
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*"))


def free_lock_files(data_dir: Path) -> None:
    """Both lock files on disk, as runs that ended leave them: taken once, released."""
    for path in (lock_path(data_dir), check_lock_path(data_dir)):
        ensure_private_dir(path.parent, data_dir)
        holder = jobs._RunLock(path)
        assert holder.try_acquire(), f"precondition: nobody holds {path.name}"
        holder.release()


def test_without_lock_files_nothing_is_in_progress_and_nothing_is_created(data_dir):
    """(j) A data directory where no backup ever ran nor archive was checked: false, and no file or folder created."""
    print_section("backup_in_progress")
    before = everything_below(data_dir)
    assert backup_in_progress(data_dir=data_dir) is False, "no lock file: nothing in progress"
    assert everything_below(data_dir) == before, f"read only: nothing created: {sorted(set(everything_below(data_dir)) - set(before))}"


def test_free_lock_files_are_not_in_progress_and_stay_free(data_dir):
    """(j) Both lock files there, nobody holding them: false, and both can still be taken afterwards."""
    free_lock_files(data_dir)
    before = everything_below(data_dir)
    assert backup_in_progress(data_dir=data_dir) is False, "free locks: nothing in progress"
    assert everything_below(data_dir) == before, "nothing created"
    for path in (lock_path(data_dir), check_lock_path(data_dir)):
        again = jobs._RunLock(path)
        assert again.try_acquire(), f"the probe left {path.name} free"
        again.release()


@pytest.mark.parametrize("holder", sorted(LOCKS))
def test_a_held_lock_is_work_in_progress(data_dir, monkeypatch, holder):
    """(j) Either lock held (here by this test, as by a backup or a check in another worker), the other free: true; the
    configured data directory is the one asked about without ``data_dir``. Released: false again."""
    free_lock_files(data_dir)
    lock = jobs._RunLock(LOCKS[holder](data_dir))
    assert lock.try_acquire(), "precondition: nobody holds it"
    try:
        given = backup_in_progress(data_dir=data_dir)
        monkeypatch.setattr(jobs, "get_data_dir", lambda: data_dir)
        configured = backup_in_progress()
    finally:
        lock.release()
    assert (given, configured, backup_in_progress(data_dir=data_dir)) == (True, True, False), f"{holder}: (held, held without data_dir, released): {(given, configured)}"
    print_success(f"{holder}: in progress while held")


@pytest.mark.parametrize("holder", sorted(LOCKS))
def test_without_fcntl_backup_in_progress_follows_the_locks_of_the_process(data_dir, without_fcntl, holder):
    """(j) Not POSIX: the locks are the process's own, and no file: false, then true while one is held, false once it is
    released, and nothing created on disk."""
    before = everything_below(data_dir)
    lock = jobs._RunLock(LOCKS[holder](data_dir))
    idle = backup_in_progress(data_dir=data_dir)
    assert lock.try_acquire(), "precondition: nobody holds it"
    try:
        held = backup_in_progress(data_dir=data_dir)
    finally:
        lock.release()
    assert (idle, held, backup_in_progress(data_dir=data_dir)) == (False, True, False), f"{holder}: (before, held, released): {(idle, held)}"
    assert everything_below(data_dir) == before, "the locks of the process are no files: nothing created"


# =============================================================================
# (k) the running job, named by its lock (B-8)
# =============================================================================


def lock_record(data_dir: Path) -> str:
    """What the run lock holds (B-8: the job id of the run that holds it), read as another worker reads it: from the
    file, never from its holder. The spaces and line breaks around it are not part of the record."""
    return lock_path(data_dir).read_bytes().decode("ascii", errors="replace").strip()


def named_job(error: BackupBusyError) -> tuple[str, str, str] | str | None:
    """What a refusal says of the running job (``BackupBusyError.running``, B-8): ``(job_id, origin, status)`` of the job
    it carries, None when it carries none, and a sentence when it has no ``running`` at all (before B-8) or holds
    something else than a job."""
    if not hasattr(error, "running"):
        return "BackupBusyError has no running: the refusal names no job"
    running = error.running
    if running is None:
        return None
    if not isinstance(running, BackupJob):
        return f"BackupBusyError.running is not a BackupJob: {running!r}"
    return (running.job_id, running.origin, running.status)


def refusals(data_dir: Path) -> dict[str, tuple[str, str, str] | str | None]:
    """Both starts while the run lock is held, the API's (``start_backup``) and the CLI's (``run_backup``): each must be
    refused, with ``BackupBusyError`` (the API's 409 ``backup_busy``); what each refusal says of the running job. A start
    that raises anything else instead is no refusal but a crash, which the API would answer with a 500: it is kept as a
    sentence naming the exception, for the caller's assertion to show, and the other start is still tried."""
    named: dict[str, tuple[str, str, str] | str | None] = {}
    for start in (start_backup, run_backup):
        try:
            start(data_dir=data_dir)
        except BackupBusyError as refused:
            named[start.__name__] = named_job(refused)
        except Exception as exc:  # noqa: BLE001 — kept and asserted by the caller: raised from here, it would hide what the other start does
            named[start.__name__] = f"raised {type(exc).__name__} ({exc}) instead of BackupBusyError: a crash, not a refusal (the API would answer 500, not 409 backup_busy)"
        else:
            pytest.fail(f"{start.__name__} was not refused while the run lock was held")
    return named


def running_elsewhere(data_dir: Path, origin: str = "ui") -> BackupJob:
    """The state of a job in progress, as the run that holds the lock in another worker or process wrote it."""
    return write_job(data_dir, status="running", created=datetime.now(UTC) - timedelta(minutes=1), origin=origin)


def ended_a_minute_ago(data_dir: Path, status: str, error_code: str | None = None) -> str:
    """The id of a job that ended a minute ago, as its run left it on disk: well within the retention."""
    now = datetime.now(UTC)
    return write_job(data_dir, status=status, error_code=error_code, created=now - timedelta(minutes=2), finished=now - timedelta(minutes=1)).job_id


#: What a run lock may hold that is no job id, while a job's state says running and the lock is held. The spellings and
#: the paths are built from that running job: each would reach it, were it taken for an id.
NOT_A_JOB_ID: dict[str, Callable[[Path, BackupJob], bytes]] = {
    "empty": lambda data_dir, running: b"",
    "garbage": lambda data_dir, running: b"not a job id",
    "bytes-not-text": lambda data_dir, running: b"\xff\xfe\x00\x9c",
    "the-id-in-capitals": lambda data_dir, running: running.job_id.upper().encode("ascii"),
    "relative-path-to-the-job": lambda data_dir, running: f"../{jobs_dir(data_dir).name}/{running.job_id}".encode("ascii"),
    "absolute-path-to-the-job": lambda data_dir, running: os.fsencode(job_dir(data_dir, running.job_id)),
}

#: Job ids a run lock may still hold once their job no longer runs, by what became of the job: built in ``data_dir``.
#: The ``state-*`` jobs have a state that cannot be read as a job, each in its own way, so that every exception such a
#: read raises (``ValueError``, ``KeyError``, ``TypeError``) is met once by a refused start.
NO_LONGER_RUNNING: dict[str, Callable[[Path], str]] = {
    "gone": lambda data_dir: uuid.uuid4().hex,
    "done": lambda data_dir: ended_a_minute_ago(data_dir, "done"),
    "failed": lambda data_dir: ended_a_minute_ago(data_dir, "failed", "backup_failed"),
    "interrupted": lambda data_dir: ended_a_minute_ago(data_dir, "failed", "backup_interrupted"),
    "state-unreadable": lambda data_dir: unreadable_job(data_dir, b"{not json", datetime.now(UTC)),
    "state-without-fields": lambda data_dir: unreadable_job(data_dir, b"{}", datetime.now(UTC)),
    "state-of-wrong-types": lambda data_dir: unreadable_job(data_dir, b'{"created_at": 5}', datetime.now(UTC)),
}


@pytest.mark.parametrize("origin", ["ui", "panel"])
def test_while_a_run_holds_the_lock_the_lock_holds_its_id_and_each_refused_start_names_its_job(data_dir, gate, origin):
    """(k) B-8: a run in progress, held at the gate (its lock taken by its own thread): the lock holds its job id, and each
    start refused meanwhile names that job (its id, its origin, running). A read of the job (a probe of the lock) and the
    refused starts leave the record as it was, and create nothing."""
    print_section(f"B-8: the running job named by its lock (origin {origin})")
    job = start_backup(origin=origin, data_dir=data_dir)
    assert gate.entered.wait(DEADLINE_S), "precondition: the run reached its build"
    assert get_job(job.job_id, data_dir=data_dir).status == "running", "precondition: the run reads as running"
    recorded = lock_record(data_dir)
    named = refusals(data_dir)
    kept, created = lock_record(data_dir), job_folders(data_dir)
    gate.opened.set()
    assert wait_until_finished(job.job_id, data_dir).status == "done", "once the gate opens, the run ends done"
    assert recorded == job.job_id, f"while the run holds the lock, the lock must hold its job id {job.job_id}: {recorded!r}"
    assert named == dict.fromkeys(named, (job.job_id, origin, "running")), f"each start refused while the run holds the lock must name its job (id, origin, running): {named}"
    assert kept == job.job_id, f"a read of the job and the refused starts must leave the record as it was: {kept!r}"
    assert created == [job.job_id], f"the refused starts created nothing: {created}"
    print_success(f"the lock holds the run's id; both refusals name its job, origin {origin}")


def test_the_cli_run_records_its_id_too_and_a_start_refused_meanwhile_names_it(data_dir):
    """(k) B-8: the CLI's run (``run_backup`` in the calling thread, as ``scripts/backup_cli.py`` runs it) takes the lock
    as the API's runs do. Seen from its first progress report, while it holds the lock: the lock holds its id, and a start
    of the Backup tab refused meanwhile names it, origin ``cli``."""
    seen: dict[str, object] = {}

    def progress(phase: str, done: int, total: int) -> None:
        if seen:
            return
        try:
            seen["record"] = lock_record(data_dir)
            start_backup(origin="ui", data_dir=data_dir)
        except BackupBusyError as refused:
            seen["named"] = named_job(refused)
        except Exception as exc:  # noqa: BLE001 — kept and asserted below: raised from here, it would fail the run, not the test
            seen["named"] = f"the probe raised {type(exc).__name__}: {exc}"
        else:
            seen["named"] = "start_backup was not refused while the CLI's run held the lock"

    job, _ = run_backup(origin="cli", data_dir=data_dir, progress=progress)
    assert job.status == "done", f"precondition: the CLI's run ends done: {job}"
    assert seen, "precondition: the CLI's run reported its progress"
    assert seen.get("record") == job.job_id, f"while the CLI's run holds the lock, the lock must hold its job id {job.job_id}: {seen.get('record')!r}"
    assert seen["named"] == (job.job_id, "cli", "running"), f"a start refused while the CLI's run holds the lock must name it (id, origin cli, running): {seen['named']}"
    print_success("the CLI's run: its id in the lock, named by a refused start")


@pytest.mark.parametrize("origin", ["ui", "panel", "cli"])
def test_a_lock_held_elsewhere_names_the_running_job_whose_id_it_holds(data_dir, origin):
    """(k) B-8, across workers: the run that holds the lock runs in another worker or process (here the test holds it),
    and the file is all this process can know of it. The lock holds the id of a job whose state says running: both
    starts refused name that job, with its origin, and create nothing."""
    running = running_elsewhere(data_dir, origin)
    with lock_held(data_dir):
        lock_path(data_dir).write_bytes(running.job_id.encode("ascii"))
        named = refusals(data_dir)
    assert named == dict.fromkeys(named, (running.job_id, origin, "running")), f"a lock held elsewhere, holding the id of a running job of origin {origin}, must name that job: {named}"
    assert job_folders(data_dir) == [running.job_id], f"the refused starts created nothing: {job_folders(data_dir)}"
    print_success(f"lock held elsewhere: both refusals name the running job of origin {origin}")


@pytest.mark.parametrize("content", sorted(NOT_A_JOB_ID))
def test_a_lock_that_holds_no_job_id_names_no_job_though_one_runs(data_dir, content):
    """(k) B-8: the lock is held and a job's state says running, but the lock holds no job id (``NOT_A_JOB_ID``): empty,
    as in the instant before a run records its id; garbage; bytes that are not text; the running job's id in capitals; a
    path, relative or absolute, to the running job's folder. Both starts are refused naming no job, ``running`` None: the
    content is never taken as a path nor bent into an id, and no job is guessed from a running state."""
    running = running_elsewhere(data_dir)
    with lock_held(data_dir):
        lock_path(data_dir).write_bytes(NOT_A_JOB_ID[content](data_dir, running))
        named = refusals(data_dir)
    assert named == dict.fromkeys(named, None), f"a lock holding {content} must name no job, though the state of {running.job_id} says running: {named}"
    print_success(f"{content}: refused, no job named")


@pytest.mark.parametrize("stale", sorted(NO_LONGER_RUNNING))
def test_a_lock_that_holds_the_id_of_a_job_no_longer_running_names_no_job(data_dir, stale):
    """(k) B-8: the lock is held and a job's state says running, but the lock holds the id of another job, one that no
    longer runs (``NO_LONGER_RUNNING``), as a run that ended may leave the lock:

    - ``gone``: there is no such job;
    - ``done``, ``failed``, ``interrupted``: it ended a minute ago;
    - ``state-unreadable``: its state is not JSON (``ValueError``);
    - ``state-without-fields``: its state is ``{}``, JSON without a field (``KeyError`` in ``BackupJob.from_json``);
    - ``state-of-wrong-types``: its state's ``created_at`` is a number (``TypeError`` in ``BackupJob.from_json``).

    Both starts are refused naming no job, ``running`` None. A refusal reads the job its lock names, so the three states
    that cannot be read matter: whatever their read raises, a refused start must still raise ``BackupBusyError``, the
    API's 409 ``backup_busy``; any other exception would reach the API as a 500, for a start that only had to wait."""
    running = running_elsewhere(data_dir)
    stale_id = NO_LONGER_RUNNING[stale](data_dir)
    assert is_job_id(stale_id) and stale_id != running.job_id, f"precondition: the lock holds a job id, not the running job's: {stale_id!r}"
    with lock_held(data_dir):
        lock_path(data_dir).write_bytes(stale_id.encode("ascii"))
        named = refusals(data_dir)
    assert named == dict.fromkeys(named, None), f"a lock holding the id of a job {stale} must name no job, though the state of {running.job_id} says running: {named}"
    print_success(f"{stale}: refused, no job named")


def test_what_a_run_that_ended_left_in_the_lock_names_no_job_to_the_next_holder(data_dir):
    """(k) B-8: a run ends and frees the lock, leaving in the file whatever it leaves there; the next holder (here the
    test, as a run in the instant before it records its own id) is named by none of it: both starts refused name no
    job, the job of the run that ended being done."""
    ended, _ = run_backup(data_dir=data_dir)
    assert ended.status == "done", f"precondition: the first run ended done: {ended}"
    with lock_held(data_dir):
        named = refusals(data_dir)
    assert named == dict.fromkeys(named, None), f"what the run {ended.job_id} left in the lock must not name its job, done, to the refusals of the next holder: {named}"
    print_success("what a run that ended left: no job named")


def test_the_record_of_a_run_replaces_whatever_the_lock_held(data_dir, gate):
    """(k) B-8: a lock file that already holds more than an id (three ids, one per line) is rewritten whole by the run
    that takes it: while it runs, the lock holds its id and nothing of the old text, and a refused start names its job."""
    ensure_private_dir(jobs_dir(data_dir), data_dir)
    lock_path(data_dir).write_bytes(f"{VALID_ID}\n".encode("ascii") * 3)
    job = start_backup(data_dir=data_dir)
    assert gate.entered.wait(DEADLINE_S), "precondition: the run reached its build"
    recorded = lock_record(data_dir)
    named = refusals(data_dir)
    gate.opened.set()
    assert wait_until_finished(job.job_id, data_dir).status == "done", "once the gate opens, the run ends done"
    assert recorded == job.job_id, f"the run's record must replace the lock's old text whole: {recorded!r}"
    assert named == dict.fromkeys(named, (job.job_id, "ui", "running")), f"each start refused while the run holds the lock must name its job: {named}"
    print_success("the lock's old text replaced by the run's id")


# =============================================================================
# (B-50) an unreadable state is «not found», never a 500
# =============================================================================
# The defect (measured 19/10 and 20/10): a job's state.json that is JSON but no object ([], null, 5, "x") raises
# AttributeError from get_job, remove_expired_jobs, end_interrupted_jobs and every start (_prepare runs
# remove_expired_jobs first): a 500 for the Backup tab and the hosting panel, a traceback for the CLI, until someone
# removes the folder by hand. A whole state whose finished_at has no time zone does the same with a TypeError (the
# retention subtracts it from an aware now, outside the loops' try), end_interrupted_jobs excepted. The other unreadable
# contents (empty, not JSON, {}, a field of the wrong type, a date that is no date, bytes that are not UTF-8) break
# get_job only: the job's GET, file and DELETE are 500s. A state.json that is a folder (IsADirectoryError), or that the
# server may not read (PermissionError), escapes everywhere as an OSError: every start fails (500 backup_failed, the
# CLI's exit 1).
# The decision (coordinator, 19/10 17:37 and 20/10 09:06), verbatim: «B-50: sì, la cura in 2 file, con il 404
# `backup_job_not_found` per uno stato illeggibile, sia nel backup sia nel ripristino» and «Il perimetro di B-50: approvo
# la tua proposta. Contano come «illeggibile» (cioè 404) anche lo `state.json` che è una cartella e quello senza
# permessi di lettura. Gli altri `OSError`, quelli transitori, restano un 500 che la scheda riprova.» Added 20/10: a
# finished_at without a time zone is unreadable too (the cure's from_json refuses it, a ValueError).
# Red today: every case below but the two guards, green today and after the cure: a missing state (not found, no
# warning) and a transient OSError (EIO: the caller gets that very error).


#: The warning a read logs for a job whose state cannot be read, verbatim (B-50).
UNREADABLE_WARNING = "A backup job's state cannot be read"
#: Written into the states that are readable text but no job: it must reach no logged event. ``fromisoformat``'s own
#: message quotes it (``Invalid isoformat string: 'CANARY…'``), so a log of the error's message would leak it.
CANARY = "CANARY-B50-a-state-s-content-is-never-logged"
#: A warning through the jobs' own logger, before each capture: it must reach the capture, or «no such warning» would
#: prove nothing either way.
LOG_BARRIER = "b50 jobs test: a barrier through the jobs' own logger"
#: Added 20/10, measured with a probe: a whole state whose ``finished_at`` has no time zone. Today it blocks every start
#: as the non-objects do (a ``TypeError``); the cure's ``from_json`` refuses it (a ``ValueError``). Pinned where the
#: coordinator asked: the reads and their warning, a start, the removal of the expired jobs.
WITHOUT_TIME_ZONE = "finished-at-without-time-zone"


@contextmanager
def jobs_logs() -> Iterator[list[dict]]:
    """What is logged inside the block, behind a barrier: a warning through the jobs' own logger reaches the capture."""
    with capture_logs() as events:
        jobs.logger.warning(LOG_BARRIER)
        assert any(event.get("event") == LOG_BARRIER for event in events), f"barrier: the jobs' logger does not reach capture_logs: {events}"
        yield events


def unreadable_warnings(events: list[dict]) -> list[dict]:
    """The warnings of a state that cannot be read, among ``events``."""
    return [event for event in events if event.get("event") == UNREADABLE_WARNING]


def a_job_state(folder: Path, now: datetime, **changes: object) -> None:
    """In ``folder``, a job that finished a minute before ``now``, its archive beside its state, as its run left them;
    ``changes`` written over the state."""
    created = now - timedelta(minutes=2)
    name = archive_name(created)
    (folder / name).write_bytes(b"PK the archive of job " + folder.name.encode("ascii"))
    size, sha256 = file_digest(folder / name)
    job = BackupJob(job_id=folder.name, origin="ui", status="done", phase=None, done_bytes=100, total_bytes=100, created_at=created, finished_at=now - timedelta(minutes=1), file_name=name, file_size=size, file_sha256=sha256)
    (folder / STATE_FILE).write_text(json.dumps({**json.loads(job.to_json()), **changes}), encoding="utf-8")


def holding(content: bytes) -> Callable[[Path, datetime], None]:
    """A state of these bytes."""

    def plant(folder: Path, now: datetime) -> None:
        (folder / STATE_FILE).write_bytes(content)

    return plant


def changed(**changes: object) -> Callable[[Path, datetime], None]:
    """A whole job's state, but for ``changes``."""

    def plant(folder: Path, now: datetime) -> None:
        a_job_state(folder, now, **changes)

    return plant


def without_time_zone(folder: Path, now: datetime) -> None:
    """A whole job's state, but for its ``finished_at``: a minute before ``now`` in UTC, written without a time zone.
    Read as UTC it would be a job within its retention, read as a local time one past it or not yet ended: no zone may
    be guessed."""
    a_job_state(folder, now, finished_at=(now - timedelta(minutes=1)).replace(tzinfo=None).isoformat())


def a_folder(folder: Path, now: datetime) -> None:
    """A ``state.json`` that is a folder."""
    (folder / STATE_FILE).mkdir()


def not_readable(folder: Path, now: datetime) -> None:
    """A whole job's state that the server may not read: mode 000."""
    a_job_state(folder, now)
    (folder / STATE_FILE).chmod(0)


#: How each shape of a state that cannot be read is planted in a job's folder, given the time the test reads at.
PLANTS: dict[str, Callable[[Path, datetime], None]] = {
    "json-list": holding(json.dumps([CANARY]).encode("utf-8")),
    "json-null": holding(b"null"),
    "json-number": holding(b"5"),
    "json-string": holding(json.dumps(CANARY).encode("utf-8")),
    "empty-file": holding(b""),
    "not-json": holding(b"{not json"),
    "empty-object": holding(b"{}"),
    "created-at-a-number": holding(b'{"created_at": 5}'),
    "created-at-not-a-date": changed(created_at=CANARY),
    "not-utf-8": holding(b"\xff\xfe{"),
    "a-folder": a_folder,
    "mode-000": not_readable,
    WITHOUT_TIME_ZONE: without_time_zone,
}
#: Every shape (``PLANTS``) with the class of the error its read meets, which the warning names: the shapes the
#: decision names (19/10 17:37, 20/10 09:06), then the date without a time zone (20/10). JSON that is no object and
#: that date meet the ``ValueError`` of the cure's ``from_json`` (today: an ``AttributeError``; for the date, no error
#: from the read, the ``TypeError`` coming after it, from the retention's subtraction).
DECIDED: dict[str, str] = {
    "json-list": "ValueError",
    "json-null": "ValueError",
    "json-number": "ValueError",
    "json-string": "ValueError",
    "empty-file": "JSONDecodeError",
    "not-json": "JSONDecodeError",
    "empty-object": "KeyError",
    "created-at-a-number": "TypeError",
    "created-at-not-a-date": "ValueError",
    "not-utf-8": "UnicodeDecodeError",
    "a-folder": "IsADirectoryError",
    "mode-000": "PermissionError",
    WITHOUT_TIME_ZONE: "ValueError",
}
#: The shapes that stop, besides ``get_job``, every loop over the jobs today: JSON that is no object, a folder, mode 000.
BLOCKING = ("json-list", "json-null", "json-number", "json-string", "a-folder", "mode-000")
#: The shapes whose state is text holding ``CANARY``.
HOLDS_THE_CANARY = ("json-list", "json-string", "created-at-not-a-date")


def shapes(*names: str) -> list:
    """The parameters of the shapes ``names``, each its own id; ``mode-000`` skipped as root, who reads it all the same,
    and off POSIX."""
    return [pytest.param(name, id=name, marks=needs_permission_checks if name == "mode-000" else ()) for name in names]


def job_whose_state_cannot_be_read(data_dir: Path, shape: str, *, now: datetime, dated: datetime) -> str:
    """The id of a new job folder whose ``state.json`` has ``shape`` (``PLANTS``), planted as of ``now``; the folder
    dated ``dated`` once planted, its date being all ``remove_expired_jobs`` can go by."""
    job_id = uuid.uuid4().hex
    folder = ensure_private_dir(job_dir(data_dir, job_id), data_dir)
    PLANTS[shape](folder, now)
    date_folder(folder, dated)
    return job_id


@pytest.fixture
def plant_unreadable(data_dir) -> Iterator[Callable[..., str]]:
    """``job_whose_state_cannot_be_read`` in the test's data directory. Afterwards every state left at mode 000 gets its
    mode back, so that ``tmp_path`` can be removed whatever the test left."""

    def plant(shape: str, *, now: datetime, dated: datetime) -> str:
        return job_whose_state_cannot_be_read(data_dir, shape, now=now, dated=dated)

    yield plant
    for state in data_dir.rglob(STATE_FILE):
        if state.is_file() and not state.is_symlink() and mode(state) == 0:
            state.chmod(0o600)


def job_answer(call: Callable[..., object], job_id: str, data_dir: Path) -> str:
    """What ``call`` of the job answers: ``not found`` for ``BackupJobNotFoundError`` (the cure's subclass included),
    otherwise what it returned or raised instead; any other exception reaches the API as a 500."""
    try:
        value = call(job_id, data_dir=data_dir)
    except BackupJobNotFoundError:
        return "not found"
    except Exception as exc:  # noqa: BLE001 — named by the caller's assertion: the API would answer it with a 500
        return f"raised {type(exc).__name__} ({exc})"
    return f"returned {value!r}"


def returned_or_raised(call: Callable[..., object], *args: object, **kwargs: object) -> object:
    """What ``call`` returns, or a sentence naming what it raised instead, for the caller's assertion to show."""
    try:
        return call(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001 — named by the caller's assertion, beside what was expected
        return f"{call.__name__} raised {type(exc).__name__} ({exc})"


def route_answer(view: Callable[..., object], job_id: str, origin: str | None) -> tuple[int, object] | str:
    """What the route of ``view`` answers for the job: the status and the ``code`` of the ``HTTPException`` the view
    raises, or what it returned or raised instead (any other exception reaches the client as a 500)."""
    try:
        value = view(job_id, origin=origin)
    except HTTPException as exc:
        code = exc.detail.get("code") if isinstance(exc.detail, dict) else exc.detail
        return exc.status_code, code
    except Exception as exc:  # noqa: BLE001 — named by the caller's assertion: the API would answer it with a 500
        return f"raised {type(exc).__name__} ({exc})"
    return f"returned {value!r}"


def backup_made(start: Callable[..., object], data_dir: Path) -> BackupJob | str:
    """The end state of the backup ``start`` makes (``start_backup``'s run followed to its end), or a sentence naming
    what the start raised instead: the API's 500 (``start_job``), the CLI's traceback or exit 1."""
    try:
        started = start(data_dir=data_dir)
    except Exception as exc:  # noqa: BLE001 — named by the caller's assertion
        return f"{start.__name__} raised {type(exc).__name__} ({exc})"
    return started[0] if isinstance(started, tuple) else wait_until_finished(started.job_id, data_dir)


def a_disk_that_fails_once(monkeypatch, state: Path, error: OSError) -> list[str]:
    """The first open of ``state`` fails with ``error``, as a disk fails for an instant; every other file, and ``state``
    after that, opens as it is. The open is caught for that path only, wherever a state is opened: the global
    ``os.open`` (B-53: ``paths.read_regular_file`` opens with it) and ``io.open`` (``Path.read_text``, how a state was
    read before B-53, opens through it, never through ``os.open``). Which of the two failed, kept: an empty list is an
    open that never came this way."""
    failed: list[str] = []
    real_os_open, real_io_open = os.open, io.open

    def is_the_state(file: object) -> bool:
        return not isinstance(file, int) and Path(os.fsdecode(file)) == state

    def os_open(path, *args, **kwargs):
        if is_the_state(path) and not failed:
            failed.append("os.open")
            raise error
        return real_os_open(path, *args, **kwargs)

    def io_open(file, *args, **kwargs):
        if is_the_state(file) and not failed:
            failed.append("io.open")
            raise error
        return real_io_open(file, *args, **kwargs)

    monkeypatch.setattr(os, "open", os_open)
    monkeypatch.setattr(io, "open", io_open)
    return failed


@pytest.mark.parametrize("shape", shapes(*DECIDED))
def test_a_job_whose_state_cannot_be_read_is_not_found_and_left_as_it_is(data_dir, plant_unreadable, shape):
    """(B-50) ``get_job``, ``job_archive`` and ``delete_job`` of a job whose state cannot be read answer
    ``BackupJobNotFoundError`` (the API's 404 ``backup_job_not_found``) whatever the state holds, never another
    exception (the API's 500); and its folder is left as it is, by ``delete_job`` too: it expires by its date."""
    print_section(f"B-50: a job whose state cannot be read ({shape})")
    now = datetime.now(UTC)
    job_id = plant_unreadable(shape, now=now, dated=now)
    folder = job_dir(data_dir, job_id)
    before = everything_below(folder)
    answers = {call.__name__: job_answer(call, job_id, data_dir) for call in (get_job, job_archive, delete_job)}
    assert answers == dict.fromkeys(answers, "not found"), f"a job whose state is {shape} must be not found (the API's 404), never a crash (the API's 500): {answers}"
    assert folder.is_dir() and everything_below(folder) == before, f"its folder must be left as it is, by delete_job too: {everything_below(folder) if folder.is_dir() else 'removed'}, before {before}"
    print_success(f"{shape}: not found three times, its folder left as it is")


@pytest.mark.parametrize("shape", shapes(*DECIDED))
def test_reading_a_state_that_cannot_be_read_logs_one_warning_with_the_job_id_and_the_error_class(data_dir, plant_unreadable, shape):
    """(B-50) The read (``get_job``) of a job whose state cannot be read logs one warning,
    ``"A backup job's state cannot be read"``, with the job's id (``job_id``) and the class of the error its read met
    (``error``), never the file's content: no traceback (the error's message may quote the file), and the canary a
    readable state holds reaches no logged event."""
    now = datetime.now(UTC)
    job_id = plant_unreadable(shape, now=now, dated=now)
    if shape in HOLDS_THE_CANARY:
        assert CANARY.encode("ascii") in (job_dir(data_dir, job_id) / STATE_FILE).read_bytes(), "precondition: the state holds the canary"
    with jobs_logs() as events:
        read = job_answer(get_job, job_id, data_dir)
    warned = unreadable_warnings(events)
    assert [(event.get("log_level"), event.get("job_id"), event.get("error")) for event in warned] == [("warning", job_id, DECIDED[shape])], f"the read of a job whose state is {shape} must log one warning {UNREADABLE_WARNING!r} with its id and {DECIDED[shape]}: {warned} (get_job {read})"
    assert not [event for event in warned if {"exc_info", "exception"} & set(event)], f"the warning names the error's class, never its message nor a traceback, which may quote the file: {warned}"
    assert CANARY not in repr(events), f"the content of the state must reach no logged event: {[event for event in events if CANARY in repr(event)]}"
    print_success(f"{shape}: one warning, error {DECIDED[shape]}, no content")


@pytest.mark.parametrize("missing", ["no-state", "no-folder"])
def test_a_job_whose_state_is_missing_is_not_found_and_not_logged_as_unreadable(data_dir, missing):
    """(B-50) Guard, green before the cure and after it: a job folder without a state, or no folder at all, is not
    found, as it always was, and is not logged as a state that cannot be read: there was nothing to read."""
    job_id = unreadable_job(data_dir, None, datetime.now(UTC)) if missing == "no-state" else uuid.uuid4().hex
    with jobs_logs() as events:
        answers = {call.__name__: job_answer(call, job_id, data_dir) for call in (get_job, job_archive, delete_job)}
    assert answers == dict.fromkeys(answers, "not found"), f"a job with {missing} must be not found: {answers}"
    assert unreadable_warnings(events) == [], f"a missing state is no state that cannot be read: {unreadable_warnings(events)}"
    print_success(f"{missing}: not found, no warning")


def test_a_transient_error_reading_a_state_reaches_the_caller_as_it_is_never_as_not_found(data_dir, monkeypatch):
    """(B-50, B-53) Guard, green before the cure and after it: a read of a job's state that fails for an instant
    (``EIO``) is no state that cannot be read. ``get_job`` lets that very ``OSError`` through (the API's 500, which the
    Backup tab retries: «not found» would make the tab forget a job that runs), logs no warning of an unreadable state,
    and the next read finds the job as it was written. The open of the state fails wherever it is made
    (``a_disk_that_fails_once``): B-53 moves it from ``io.open`` to the global ``os.open``."""
    job, folder = finished_job(data_dir, finished=datetime.now(UTC) - timedelta(minutes=1))
    eio = OSError(errno.EIO, os.strerror(errno.EIO))
    failed = a_disk_that_fails_once(monkeypatch, folder / STATE_FILE, eio)
    with jobs_logs() as events:
        try:
            first = get_job(job.job_id, data_dir=data_dir)
        except Exception as exc:  # noqa: BLE001 — asserted below: that very OSError, nothing else
            first = exc
    assert failed in (["os.open"], ["io.open"]), f"precondition: get_job opened the state through the global os.open (B-53's read_regular_file) or io.open (Path.read_text, before it), and that open failed: {failed}"
    assert first is eio, f"an EIO reading the state must reach the caller as that very OSError, never as not found: {first!r}"
    assert unreadable_warnings(events) == [], f"a transient error is no state that cannot be read: {unreadable_warnings(events)}"
    assert get_job(job.job_id, data_dir=data_dir) == job, "the next read (the tab retries) finds the job as it was written"
    print_success("EIO: the OSError itself, no warning, the job read again")


@pytest.mark.parametrize("origin", [pytest.param(None, id="backup-tab"), pytest.param("panel", id="hosting-panel")])
@pytest.mark.parametrize("shape", shapes("json-list", "a-folder", "empty-object"))
def test_the_routes_of_a_job_whose_state_cannot_be_read_answer_404_backup_job_not_found(data_dir, monkeypatch, plant_unreadable, shape, origin):
    """(B-50) The views of a job's routes (``job_views``: its state, its file, its deletion), as the Backup tab
    (``origin`` None) and the hosting panel (``origin`` panel) call them, each answer 404 ``backup_job_not_found`` for a
    job whose state cannot be read, never a 500; the deletion removes nothing. Called as functions, no server: the jobs'
    data directory (``jobs.get_data_dir``) is this test's."""
    assert job_views.jobs is jobs, "precondition: the views call the very module whose data directory is replaced here"
    monkeypatch.setattr(jobs, "get_data_dir", lambda: data_dir)
    now = datetime.now(UTC)
    job_id = plant_unreadable(shape, now=now, dated=now)
    folder = job_dir(data_dir, job_id)
    before = everything_below(folder)
    answers = {view.__name__: route_answer(view, job_id, origin) for view in (job_views.read_job, job_views.job_file, job_views.remove_job)}
    assert answers == dict.fromkeys(answers, (404, "backup_job_not_found")), f"each route of a job whose state is {shape} must answer 404 backup_job_not_found, never a 500: {answers}"
    assert folder.is_dir() and everything_below(folder) == before, "the deletion must remove nothing of it"
    print_success(f"{shape}, {origin or 'ui'}: 404 backup_job_not_found three times")


@pytest.mark.parametrize("start", [start_backup, run_backup], ids=["start_backup", "run_backup"])
@pytest.mark.parametrize("shape", shapes("json-list", "a-folder", "mode-000", WITHOUT_TIME_ZONE))
def test_a_backup_starts_past_a_job_whose_state_cannot_be_read_and_its_folder_expires_by_its_date(data_dir, plant_unreadable, shape, start):
    """(B-50) Every start removes the expired jobs first (``_prepare`` → ``remove_expired_jobs``): two job folders whose
    state cannot be read, one dated 5 minutes ago and one 2 hours ago, stop it no more. The backup is made, done; the
    younger folder is kept, the older removed, by its date: a state that cannot be read has no end to go by."""
    now = datetime.now(UTC)
    young = plant_unreadable(shape, now=now, dated=now - timedelta(minutes=5))
    old = plant_unreadable(shape, now=now, dated=now - 2 * JOB_RETENTION)
    made = backup_made(start, data_dir)
    assert isinstance(made, BackupJob) and made.status == "done", f"{start.__name__} must make a backup past a job whose state is {shape}: {made}"
    assert job_folders(data_dir) == [young], f"the start keeps the unreadable folder dated 5 min ago ({young}) and removes the one dated 2 h ago ({old}); the new backup is a kept one: {job_folders(data_dir)}"
    assert kept_folders(data_dir) == [kept_folder(data_dir, made).name], f"the new backup is in backups/: {kept_folders(data_dir)}"
    print_success(f"{shape}, {start.__name__}: done; the unreadable folder kept until it is an hour old")


@pytest.mark.parametrize("shape", shapes(*BLOCKING, WITHOUT_TIME_ZONE))
def test_the_removal_of_expired_jobs_goes_on_past_a_state_it_cannot_read(data_dir, plant_unreadable, shape):
    """(B-50) ``remove_expired_jobs`` raises nothing for folders whose state cannot be read, and does its work on the
    others: the job that finished 2 hours ago is removed, the one that finished 5 minutes ago kept; the unreadable
    folders go by their date, the one dated 2 hours ago removed, the one dated 5 minutes ago kept."""
    hour = JOB_RETENTION
    expired = write_job(data_dir, status="done", created=NOW - 3 * hour, finished=NOW - 2 * hour).job_id
    kept = write_job(data_dir, status="done", created=NOW - timedelta(minutes=10), finished=NOW - timedelta(minutes=5)).job_id
    young = plant_unreadable(shape, now=NOW, dated=NOW - timedelta(minutes=5))
    old = plant_unreadable(shape, now=NOW, dated=NOW - 2 * hour)
    removed = returned_or_raised(remove_expired_jobs, data_dir, now=NOW)
    assert removed == 2, f"remove_expired_jobs must go past the folders whose state is {shape} and remove two (the job finished 2 h ago, the unreadable folder dated 2 h ago): {removed}"
    assert job_folders(data_dir) == sorted([kept, young]), f"left: the job finished 5 min ago ({kept}) and the unreadable folder dated 5 min ago ({young}); gone: {expired}, {old}: {job_folders(data_dir)}"
    print_success(f"{shape}: 2 removed, 2 kept")


@pytest.mark.parametrize("shape", shapes(*BLOCKING))
def test_the_end_of_dead_runs_goes_on_past_a_state_it_cannot_read(data_dir, plant_unreadable, shape):
    """(B-50) ``end_interrupted_jobs`` (the sweep at the application's start) raises nothing for a folder whose state
    cannot be read, and still ends the dead run beside it: failed, ``backup_interrupted``, written down. The unreadable
    folder is left as it is, to ``remove_expired_jobs``."""
    now = datetime.now(UTC)
    dead = write_job(data_dir, status="running", created=now - timedelta(minutes=5))
    job_id = plant_unreadable(shape, now=now, dated=now)
    folder = job_dir(data_dir, job_id)
    before = everything_below(folder)
    ended = returned_or_raised(end_interrupted_jobs, data_dir)
    stored = BackupJob.from_json((job_dir(data_dir, dead.job_id) / STATE_FILE).read_text(encoding="utf-8"))
    assert ended == 1, f"end_interrupted_jobs must go past the folder whose state is {shape} and end the one dead run: {ended}"
    assert (stored.status, stored.error_code) == ("failed", "backup_interrupted"), f"the dead run is ended, and that is written down: {stored}"
    assert folder.is_dir() and everything_below(folder) == before, "the folder whose state cannot be read is left as it is"
    print_success(f"{shape}: the dead run ended, the unreadable folder left")


@pytest.mark.parametrize("shape", shapes("json-list", "a-folder", "mode-000"))
def test_a_lock_that_holds_the_id_of_a_job_whose_state_cannot_be_read_names_no_job(data_dir, plant_unreadable, shape):
    """(B-50, after B-8) The lock is held and a job's state says running, but the lock holds the id of a job whose state
    cannot be read: JSON that is no object, a folder, a file the server may not read. Both starts are refused with
    ``BackupBusyError`` (the API's 409 ``backup_busy``) naming no job: neither their removal of the expired jobs nor the
    read of the job the lock names may turn the refusal into a crash (the API's 500)."""
    running = running_elsewhere(data_dir)
    now = datetime.now(UTC)
    stale_id = plant_unreadable(shape, now=now, dated=now)
    with lock_held(data_dir):
        lock_path(data_dir).write_bytes(stale_id.encode("ascii"))
        named = refusals(data_dir)
    assert named == dict.fromkeys(named, None), f"a lock holding the id of a job whose state is {shape} must name no job, though the state of {running.job_id} says running: {named}"
    print_success(f"{shape}: refused, no job named")


# =============================================================================
# (B-53) a state that is no regular file: never waited on, never followed
# =============================================================================
# The defect (measured 20/10, b53_probe_jobs_fifo): a FIFO in place of a job's state.json blocks get_job and
# remove_expired_jobs forever, a plain read of a FIFO without a writer waiting for one: every start (_prepare removes
# the expired jobs first), the reads of the Backup tab and of the hosting panel, and the sweep at startup wait with it.
# A link in place of state.json is followed: a state elsewhere is answered as the job's own.
# The decision (coordinator, 20/10 10:10), verbatim: «sì, l'aiuto unico per aprire in lettura; chiude il descrittore
# perso e il 500 di `read_report`»; the jobs' reader through the same helper (point 7 of the contract): yes, 10:39.
# _read_state reads through paths.read_regular_file: opened with O_NOFOLLOW and O_NONBLOCK, its type checked on the
# descriptor, which is always closed. A link or a special file there raises NotRegularFileError, one more state that
# cannot be read (B-50): not found, 404 backup_job_not_found, one warning naming it, the folder left to its date.
# Red today: every case below. The guard of B-50 against a transient OSError, whose helper (a_disk_that_fails_once) now
# fails the open wherever it is made, stays green before the cure and after it.


#: The class the cure raises for a link or a special file in place of a state (``paths.NotRegularFileError``), by its
#: name: it does not exist before the cure, and an import would fail every case of this module instead of these.
NOT_REGULAR = "NotRegularFileError"
#: Seconds. A read of a job's state, or a start up to the end of its preparation, takes far less when it does not wait
#: on a FIFO: a call still running by then is blocked on one.
FIFO_DEADLINE_S = 10
#: Seconds a blocked call has to end once the test releases the FIFOs it waits on. Each wait ends at the next writer's
#: open, so only a call that never ends reaches it: it fails the test, and the suite goes on.
RELEASE_DEADLINE_S = 2 * DEADLINE_S
#: What ``unblocked`` answers for a call still running at ``FIFO_DEADLINE_S``.
BLOCKED = f"blocked: still waiting after {FIFO_DEADLINE_S}s on a FIFO without a writer (released by the test since)"


@dataclass
class Fifos:
    """The FIFOs a test puts in place of job states, each without a writer: a plain read of one waits for a writer,
    forever. In ``data_dir``; the fixture ``fifos`` removes them after the test."""

    data_dir: Path
    paths: list[Path] = field(default_factory=list)

    def job(self, *, dated: datetime) -> str:
        """The id of a new job folder whose ``state.json`` is a FIFO, the folder dated ``dated`` once made: all
        ``remove_expired_jobs`` can go by."""
        job_id = uuid.uuid4().hex
        folder = ensure_private_dir(job_dir(self.data_dir, job_id), self.data_dir)
        os.mkfifo(folder / STATE_FILE, 0o600)
        date_folder(folder, dated)
        self.paths.append(folder / STATE_FILE)
        return job_id

    def release(self) -> None:
        """A writer's open of each FIFO, closed at once: a reader waiting on one in its ``open`` goes on, and reads the
        end of the file. ``O_NONBLOCK``: the writer never waits itself; without a reader its open fails (``ENXIO``), as
        it does for a FIFO gone with its expired folder (``ENOENT``). ``O_NOFOLLOW``: nothing is opened through a
        link."""
        for path in self.paths:
            try:
                fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
            except OSError:
                continue
            os.close(fd)

    def release_until_ended(self, thread: threading.Thread) -> None:
        """Release the readers of these FIFOs until ``thread`` ends, as often as one waits: a call may read several, or
        one twice (a refused start reads the job its lock names after removing the expired jobs). A thread that has
        ended is left alone: no writer ever opens a FIFO then. Still running after ``RELEASE_DEADLINE_S``, it fails the
        test."""
        deadline = time.monotonic() + RELEASE_DEADLINE_S
        while thread.is_alive() and time.monotonic() < deadline:
            self.release()
            thread.join(POLL_S)
        if thread.is_alive():
            pytest.fail(f"a call still ran {RELEASE_DEADLINE_S}s after the test began to release the FIFOs it waits on: {[str(path) for path in self.paths]}")


@pytest.fixture
def fifos(data_dir) -> Iterator[Fifos]:
    """``Fifos`` in the test's data directory. Afterwards a reader still waiting on one is released, and each FIFO is
    removed: nothing may wait on it once the test is over."""
    made = Fifos(data_dir)
    yield made
    made.release()
    for path in made.paths:
        path.unlink(missing_ok=True)


def unblocked(call: Callable[[], object], fifos: Fifos, *, passed: threading.Event | None = None) -> object:
    """What ``call()`` returns, made in a thread of its own; ``BLOCKED`` when it has neither returned nor set ``passed``
    within ``FIFO_DEADLINE_S``. ``passed``: set by a start once past its preparation, where it removes the expired jobs;
    the backup it then makes has ``2 * DEADLINE_S`` to end. Whatever the verdict, the thread has ended when this returns
    (``Fifos.release_until_ended``, in ``finally``). An exception the call raised is raised here, unless it was blocked:
    what a blocked call does once released is not its answer."""
    values: list[object] = []
    errors: list[BaseException] = []

    def run() -> None:
        try:
            values.append(call())
        except BaseException as exc:  # noqa: BLE001 — raised again in the test's thread, below
            errors.append(exc)

    thread = threading.Thread(target=run, name="b53-call", daemon=True)
    thread.start()
    blocked = True
    try:
        deadline = time.monotonic() + FIFO_DEADLINE_S
        while thread.is_alive() and not (passed is not None and passed.is_set()) and time.monotonic() < deadline:
            thread.join(POLL_S)
        if passed is not None and passed.is_set():
            thread.join(2 * DEADLINE_S)
        blocked = thread.is_alive()
    finally:
        fifos.release_until_ended(thread)
    if blocked:
        return BLOCKED
    if errors:
        raise errors[0]
    return values[0]


def backup_past_fifos(start: Callable[..., object], data_dir: Path, passed: threading.Event) -> BackupJob | str:
    """The end state of the backup ``start`` makes, ``passed`` set as soon as the start is past its preparation, where
    it removes the expired jobs: when ``start_backup`` returns its first state, at the first progress report of
    ``run_backup``. A sentence naming what the start raised instead."""
    try:
        if start is run_backup:
            return run_backup(data_dir=data_dir, progress=lambda phase, done, total: passed.set())[0]
        first = start_backup(data_dir=data_dir)
    except Exception as exc:  # noqa: BLE001 — named by the caller's assertion
        return f"{start.__name__} raised {type(exc).__name__} ({exc})"
    passed.set()
    return wait_until_finished(first.job_id, data_dir)


def entries_of(folder: Path) -> dict[str, str]:
    """What ``folder`` holds, each entry by its kind, read without opening a FIFO nor following a link: a folder, a
    FIFO, a link with its target, a regular file with its size and SHA-256."""
    kinds: dict[str, str] = {}
    for path in sorted(folder.rglob("*")):
        kind = path.lstat().st_mode
        name = path.relative_to(folder).as_posix()
        if stat.S_ISLNK(kind):
            kinds[name] = f"link to {os.readlink(path)}"
        elif stat.S_ISFIFO(kind):
            kinds[name] = "FIFO"
        elif stat.S_ISDIR(kind):
            kinds[name] = "folder"
        elif stat.S_ISREG(kind):
            kinds[name] = f"file {file_digest(path)}"
        else:
            kinds[name] = f"special file {stat.filemode(kind)}"
    return kinds


def one_warning_naming(events: list[dict], job_id: str) -> bool:
    """Whether ``events`` hold exactly one warning of a state that cannot be read: of ``job_id``, naming
    ``NOT_REGULAR``."""
    return [(event.get("log_level"), event.get("job_id"), event.get("error")) for event in unreadable_warnings(events)] == [("warning", job_id, NOT_REGULAR)]


@needs_fifos
def test_a_job_whose_state_is_a_fifo_is_not_found_at_once_with_one_warning_and_left_as_it_is(data_dir, fifos):
    """(B-53) A FIFO without a writer in place of a job's ``state.json``: ``get_job`` answers ``BackupJobNotFoundError``
    (the API's 404) within ``FIFO_DEADLINE_S``, never waiting for a writer; it logs one warning naming
    ``NotRegularFileError``, with the job's id, and leaves the folder as it is, the FIFO in it."""
    print_section("B-53: a FIFO in place of a job's state")
    job_id = fifos.job(dated=datetime.now(UTC))
    folder = job_dir(data_dir, job_id)
    before = entries_of(folder)
    with jobs_logs() as events:
        answer = unblocked(lambda: job_answer(get_job, job_id, data_dir), fifos)
    assert answer == "not found", f"get_job of a job whose state is a FIFO must answer not found within {FIFO_DEADLINE_S}s, never wait for a writer (every start, the reads of the tab and of the panel, the sweep at startup would wait with it): {answer}"
    assert one_warning_naming(events, job_id), f"the read must log one warning {UNREADABLE_WARNING!r} with the job's id and {NOT_REGULAR}: {unreadable_warnings(events)}"
    assert entries_of(folder) == before, f"the folder must be left as it is, the FIFO in it: {entries_of(folder)}, before {before}"
    print_success(f"FIFO: not found at once, one warning {NOT_REGULAR}, the folder left as it is")


@needs_fifos
def test_the_routes_of_a_job_whose_state_is_a_fifo_answer_404_backup_job_not_found_at_once(data_dir, monkeypatch, fifos):
    """(B-53) The views of a job's routes (``job_views``: its state, its file, its deletion), as the Backup tab calls
    them, each answer 404 ``backup_job_not_found`` within ``FIFO_DEADLINE_S`` for a job whose state is a FIFO, never
    wait on it; the deletion removes nothing. Called as functions, no server: the jobs' data directory
    (``jobs.get_data_dir``) is this test's."""
    assert job_views.jobs is jobs, "precondition: the views call the very module whose data directory is replaced here"
    monkeypatch.setattr(jobs, "get_data_dir", lambda: data_dir)
    job_id = fifos.job(dated=datetime.now(UTC))
    folder = job_dir(data_dir, job_id)
    before = entries_of(folder)
    answers: dict[str, object] = {}
    for view in (job_views.read_job, job_views.job_file, job_views.remove_job):
        # Once a view has blocked, the next would only cost FIFO_DEADLINE_S more for the same verdict.
        answers[view.__name__] = "not called: a view before it blocked" if BLOCKED in answers.values() else unblocked(lambda view=view: route_answer(view, job_id, None), fifos)
    assert answers == dict.fromkeys(answers, (404, "backup_job_not_found")), f"each route of a job whose state is a FIFO must answer 404 backup_job_not_found within {FIFO_DEADLINE_S}s, never wait on it: {answers}"
    assert entries_of(folder) == before, f"the deletion must remove nothing of it: {entries_of(folder)}, before {before}"
    print_success("FIFO: 404 backup_job_not_found three times, at once")


@needs_fifos
@pytest.mark.parametrize("start", [start_backup, run_backup], ids=["start_backup", "run_backup"])
def test_a_backup_starts_past_a_job_whose_state_is_a_fifo_and_its_folder_expires_by_its_date(data_dir, fifos, start):
    """(B-53) Every start removes the expired jobs first (``_prepare`` → ``remove_expired_jobs``): two job folders whose
    state is a FIFO, one dated 5 minutes ago and one 2 hours ago, hold it up no more. The start is past its preparation
    within ``FIFO_DEADLINE_S`` and makes its backup, done; the younger folder is kept, the older removed, by its
    date."""
    now = datetime.now(UTC)
    young = fifos.job(dated=now - timedelta(minutes=5))
    old = fifos.job(dated=now - 2 * JOB_RETENTION)
    passed = threading.Event()
    made = unblocked(lambda: backup_past_fifos(start, data_dir, passed), fifos, passed=passed)
    assert isinstance(made, BackupJob) and made.status == "done", f"{start.__name__} must go past the job folders whose state is a FIFO within {FIFO_DEADLINE_S}s and make its backup: {made}"
    assert job_folders(data_dir) == [young], f"the start keeps the FIFO's folder dated 5 min ago ({young}) and removes the one dated 2 h ago ({old}); the new backup is a kept one: {job_folders(data_dir)}"
    assert kept_folders(data_dir) == [kept_folder(data_dir, made).name], f"the new backup is in backups/: {kept_folders(data_dir)}"
    print_success(f"{start.__name__}: past the FIFOs, done; the FIFO's folder kept until it is an hour old")


@needs_fifos
def test_the_removal_of_expired_jobs_goes_on_past_a_state_that_is_a_fifo(data_dir, fifos):
    """(B-53) ``remove_expired_jobs`` (every start, the sweep at startup) waits on no FIFO: within ``FIFO_DEADLINE_S``
    it removes the job that finished 2 hours ago and keeps the one that finished 5 minutes ago; the folders whose state
    is a FIFO go by their date, the one dated 2 hours ago removed, the one dated 5 minutes ago kept."""
    hour = JOB_RETENTION
    expired = write_job(data_dir, status="done", created=NOW - 3 * hour, finished=NOW - 2 * hour).job_id
    kept = write_job(data_dir, status="done", created=NOW - timedelta(minutes=10), finished=NOW - timedelta(minutes=5)).job_id
    young = fifos.job(dated=NOW - timedelta(minutes=5))
    old = fifos.job(dated=NOW - 2 * hour)
    removed = unblocked(lambda: returned_or_raised(remove_expired_jobs, data_dir, now=NOW), fifos)
    assert removed == 2, f"remove_expired_jobs must go past the folders whose state is a FIFO within {FIFO_DEADLINE_S}s and remove two (the job finished 2 h ago, the FIFO's folder dated 2 h ago): {removed}"
    assert job_folders(data_dir) == sorted([kept, young]), f"left: the job finished 5 min ago ({kept}) and the FIFO's folder dated 5 min ago ({young}); gone: {expired}, {old}: {job_folders(data_dir)}"
    print_success("FIFO: 2 removed, 2 kept, at once")


@needs_fifos
def test_the_end_of_dead_runs_goes_on_past_a_state_that_is_a_fifo(data_dir, fifos):
    """(B-53) ``end_interrupted_jobs`` (the sweep at startup) waits on no FIFO: within ``FIFO_DEADLINE_S`` it ends the
    dead run beside it (failed, ``backup_interrupted``, written down) and leaves the FIFO's folder as it is."""
    now = datetime.now(UTC)
    dead = write_job(data_dir, status="running", created=now - timedelta(minutes=5))
    job_id = fifos.job(dated=now)
    folder = job_dir(data_dir, job_id)
    before = entries_of(folder)
    ended = unblocked(lambda: returned_or_raised(end_interrupted_jobs, data_dir), fifos)
    stored = BackupJob.from_json((job_dir(data_dir, dead.job_id) / STATE_FILE).read_text(encoding="utf-8"))
    assert ended == 1, f"end_interrupted_jobs must go past the folder whose state is a FIFO within {FIFO_DEADLINE_S}s and end the one dead run: {ended}"
    assert (stored.status, stored.error_code) == ("failed", "backup_interrupted"), f"the dead run is ended, and that is written down: {stored}"
    assert entries_of(folder) == before, f"the FIFO's folder is left as it is: {entries_of(folder)}, before {before}"
    print_success("FIFO: the dead run ended at once, the FIFO's folder left")


@needs_fifos
def test_a_lock_that_holds_the_id_of_a_job_whose_state_is_a_fifo_names_no_job(data_dir, fifos):
    """(B-53, after B-8) The lock is held and a job's state says running, but the lock holds the id of a job whose state
    is a FIFO: both starts are refused within ``FIFO_DEADLINE_S`` with ``BackupBusyError`` (the API's 409
    ``backup_busy``) naming no job. Neither their removal of the expired jobs nor the read of the job the lock names
    waits on the FIFO."""
    running = running_elsewhere(data_dir)
    stale_id = fifos.job(dated=datetime.now(UTC))
    with lock_held(data_dir):
        lock_path(data_dir).write_bytes(stale_id.encode("ascii"))
        named = unblocked(lambda: refusals(data_dir), fifos)
    assert named == {"start_backup": None, "run_backup": None}, f"a lock holding the id of a job whose state is a FIFO must have both starts refused within {FIFO_DEADLINE_S}s, naming no job, though the state of {running.job_id} says running: {named}"
    print_success("FIFO named by the lock: both refused at once, no job named")


@needs_symlinks
@pytest.mark.parametrize("valid", [pytest.param(True, id="link-to-a-valid-state"), pytest.param(False, id="dangling-link")])
def test_a_job_whose_state_is_a_link_is_not_found_with_one_warning_and_its_target_never_answered(data_dir, tmp_path, valid):
    """(B-53) A link in place of a job's ``state.json`` is never followed, whatever it points to: a whole state of that
    very job outside the data directory, finished a minute ago (a state any read would answer), or nothing. ``get_job``
    answers ``BackupJobNotFoundError``, never the target's job; it logs one warning naming ``NotRegularFileError``, with
    the job's id, and leaves the folder and the target as they are."""
    now = datetime.now(UTC)
    job_id = uuid.uuid4().hex
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    target = elsewhere / STATE_FILE
    if valid:
        pointed = BackupJob(job_id=job_id, origin="ui", status="done", phase=None, done_bytes=100, total_bytes=100, created_at=now - timedelta(minutes=2), finished_at=now - timedelta(minutes=1))
        target.write_text(pointed.to_json(), encoding="utf-8")
    folder = ensure_private_dir(job_dir(data_dir, job_id), data_dir)
    (folder / STATE_FILE).symlink_to(target)
    before, outside = entries_of(folder), entries_of(elsewhere)
    with jobs_logs() as events:
        answer = job_answer(get_job, job_id, data_dir)
    assert answer == "not found", f"get_job of a job whose state is a link must answer not found, never follow it to a state elsewhere and answer that: {answer}"
    assert one_warning_naming(events, job_id), f"the read must log one warning {UNREADABLE_WARNING!r} with the job's id and {NOT_REGULAR}: {unreadable_warnings(events)}"
    assert (entries_of(folder), entries_of(elsewhere)) == (before, outside), f"the folder, its link, and what the link points to must be left as they are: {entries_of(folder)}, {entries_of(elsewhere)}"
    print_success(f"{'link to a valid state' if valid else 'dangling link'}: not found, one warning {NOT_REGULAR}, nothing followed")


# =============================================================================
# (L3) instance_key_included: whether a job's archive carries the instance key
# =============================================================================

#: The field lot L3 adds to ``BackupJob`` (and to the API's ``InstanceBackupJob``).
KEY_FLAG = "instance_key_included"


def key_flag(job: BackupJob) -> bool:
    """``job.instance_key_included``; before L3, a failure that says the field is missing."""
    if KEY_FLAG not in {item.name for item in fields(BackupJob)}:
        pytest.fail(f"red until L3: BackupJob has no field {KEY_FLAG}", pytrace=False)
    return getattr(job, KEY_FLAG)


@pytest.mark.parametrize("origin", ["ui", "cli", "panel"])
def test_a_backup_without_a_password_says_it_carries_no_instance_key_and_the_sha256_of_its_bytes(data_dir, origin):
    """(L3) A backup without a password, of any origin: done, ``instance_key_included`` ``False``, ``file_sha256`` the
    SHA-256 of the archive's exact bytes; ``state.json`` holds the flag, and ``get_job`` reads it back."""
    print_section(f"instance_key_included, a backup of origin {origin} without a password")
    job, folder = run_backup(origin=origin, data_dir=data_dir)
    assert (job.status, job.error_code) == ("done", None), f"precondition: the backup is done: {job}"
    assert (job.file_size, job.file_sha256) == file_digest(folder / job.file_name), "the state gives the archive's size and SHA-256, those of the bytes on disk"
    assert key_flag(job) is False, f"no password: the archive never carries the key: {job}"
    written = json.loads((folder / STATE_FILE).read_text(encoding="utf-8"))
    assert written.get(KEY_FLAG, "<missing>") is False, f"state.json records the flag: {written.get(KEY_FLAG, '<missing>')!r}"
    assert key_flag(get_job(job.job_id, data_dir=data_dir)) is False, "get_job reads the flag back"
    print_success(f"{origin}: no key, sha256 {job.file_sha256[:12]}…")


def test_a_state_written_before_l3_reads_instance_key_included_false(data_dir):
    """(L3) A ``state.json`` written before L3, without the key: ``from_json`` and ``get_job`` read ``False``, everything
    else as written."""
    job, folder = run_backup(data_dir=data_dir)
    key_flag(job)
    older = {name: value for name, value in json.loads(job.to_json()).items() if name != KEY_FLAG}
    (folder / STATE_FILE).write_text(json.dumps(older), encoding="utf-8")
    assert key_flag(BackupJob.from_json(json.dumps(older))) is False, "a state without the key reads False"
    read = get_job(job.job_id, data_dir=data_dir)
    assert (key_flag(read), read) == (False, job), f"get_job of such a state: the job as written, the flag False: {read}"
    print_success("a state of before L3 reads instance_key_included False")


def test_instance_key_included_true_is_written_and_read_back(data_dir):
    """(L3) ``True`` round-trips: ``to_json`` / ``from_json`` keep it, and ``get_job`` reads it from ``state.json``."""
    job, folder = run_backup(data_dir=data_dir)
    key_flag(job)
    carried = replace(job, **{KEY_FLAG: True})
    assert BackupJob.from_json(carried.to_json()) == carried, "to_json then from_json keeps True"
    (folder / STATE_FILE).write_text(carried.to_json(), encoding="utf-8")
    read = get_job(job.job_id, data_dir=data_dir)
    assert (key_flag(read), read) == (True, carried), f"get_job reads True back from state.json: {read}"
    print_success("instance_key_included True written and read back")


# =============================================================================
# (L3-2) The sealed backup's fields of a job
# =============================================================================

#: The fields lot L3-2 adds to ``BackupJob`` (interface §5).
SEAL_FIELDS = ("sealed", "sealed_recipients")
#: A recipient as the state records it: a public key, not a secret (an age X25519 recipient of the L3 test vectors).
RECIPIENT = "age1r7hr6nule5dwh69r76kn65y70dudk6xuyf2vel5g5kv8mvlszf8qrdp3av"


def seal_fields(job: BackupJob) -> tuple[bool, tuple[str, ...]]:
    """``(job.sealed, job.sealed_recipients)``; before L3-2, a failure that says the fields are missing."""
    missing = [name for name in SEAL_FIELDS if name not in {item.name for item in fields(BackupJob)}]
    if missing:
        pytest.fail(f"red until L3-2: BackupJob has no field {', '.join(missing)}", pytrace=False)
    return job.sealed, tuple(job.sealed_recipients)


def test_a_sealed_archive_is_named_after_its_creation_time_in_utc_with_tar():
    """(L3-2) ``archive_name(created, sealed=True)``: the same name in UTC, ``.tar``."""
    created = datetime(2026, 10, 23, 5, 0, 12, tzinfo=timezone(timedelta(hours=2)))
    try:
        name = archive_name(created, sealed=True)
    except TypeError as exc:
        pytest.fail(f"red until L3-2: archive_name takes no sealed= yet ({exc})", pytrace=False)
    assert name == "librefolio-backup-20261023-030012.tar", f"05:00:12+02:00 is 03:00:12 UTC, .tar: {name}"
    print_success(name)


def test_a_backup_without_recipients_is_not_sealed_and_says_so_in_its_state(data_dir):
    """(L3-2) A backup of today: ``sealed`` ``False``, ``sealed_recipients`` empty, in ``state.json`` too."""
    job, folder = run_backup(data_dir=data_dir)
    assert seal_fields(job) == (False, ()), f"no recipients, no seal: {job}"
    written = json.loads((folder / STATE_FILE).read_text(encoding="utf-8"))
    assert (written.get("sealed", "<missing>"), written.get("sealed_recipients", "<missing>")) == (False, []), f"state.json records the fields: {written}"
    print_success("not sealed: False, []")


def test_a_state_written_before_l3_2_reads_not_sealed(data_dir):
    """(L3-2) A ``state.json`` without the seal's keys: ``from_json`` and ``get_job`` read ``False`` / ``()``, the rest
    as written."""
    job, folder = run_backup(data_dir=data_dir)
    seal_fields(job)
    older = {name: value for name, value in json.loads(job.to_json()).items() if name not in SEAL_FIELDS}
    (folder / STATE_FILE).write_text(json.dumps(older), encoding="utf-8")
    assert seal_fields(BackupJob.from_json(json.dumps(older))) == (False, ()), "a state without the keys reads not sealed"
    read = get_job(job.job_id, data_dir=data_dir)
    assert (seal_fields(read), read) == ((False, ()), job), f"get_job of such a state: the job as written, not sealed: {read}"
    print_success("a state of before L3-2 reads sealed False, ()")


def test_a_sealed_state_is_written_and_read_back(data_dir):
    """(L3-2) ``sealed`` ``True`` and its recipients round-trip through ``to_json`` / ``from_json`` and ``state.json``,
    the recipients as a tuple."""
    job, folder = run_backup(data_dir=data_dir)
    seal_fields(job)
    sealed = replace(job, sealed=True, sealed_recipients=(RECIPIENT,), encrypted=True)
    assert BackupJob.from_json(sealed.to_json()) == sealed, "to_json then from_json keeps the seal"
    assert json.loads(sealed.to_json())["sealed_recipients"] == [RECIPIENT], "state.json writes the recipients as a list"
    (folder / STATE_FILE).write_text(sealed.to_json(), encoding="utf-8")
    read = get_job(job.job_id, data_dir=data_dir)
    assert (seal_fields(read), read) == ((True, (RECIPIENT,)), sealed), f"get_job reads the seal back: {read}"
    print_success("sealed True and its recipient written and read back")


# =============================================================================
# (m) FB-24: the kept backups
# =============================================================================

DAY = timedelta(days=1)


@pytest.mark.parametrize("origin", ["ui", "cli", "panel"])
def test_a_backup_that_ended_done_is_a_kept_folder_named_by_its_origin_and_its_job_id(data_dir, origin):
    """(m) ``backups/librefolio-backup-<UTC date>-<origin>-<8 digits of the id>``, the job id unchanged, the archive inside
    under the name it always had; the product's ``kept_folder_name`` says the same."""
    print_section(f"A kept backup, origin {origin}")
    job, folder = run_backup(origin=origin, data_dir=data_dir)
    assert job.status == "done" and folder == kept_folder(data_dir, job), f"the folder the run answers is the kept one: {folder}"
    assert folder.name == f"librefolio-backup-{job.created_at.astimezone(UTC):%Y%m%d-%H%M%S}-{origin}-{job.job_id[:8]}", f"the contract's name: {folder.name}"
    assert (folder / job.file_name).is_file() and job.file_name == archive_name(job.created_at), "the archive keeps its name"
    assert not job_dir(data_dir, job.job_id).exists(), "and the job's folder of .jobs/ is gone"
    named = retention_cases.new_attr(retention_cases.paths_module(), "kept_folder_name")(job.created_at, origin, job.job_id)
    assert named == folder.name, f"kept_folder_name gives the same name: {named}"
    print_success(folder.name)


def test_a_kept_job_is_found_by_its_id_by_the_three_readers_and_deleting_it_touches_no_other(data_dir):
    """(m) ``get_job``, ``job_archive`` and ``delete_job`` look in ``.jobs/`` and in ``backups/``; ``delete_job`` removes the
    kept folder, archive included, and only that one."""
    first, first_folder = run_backup(data_dir=data_dir)
    second, second_folder = run_backup(data_dir=data_dir)
    assert first.job_id != second.job_id and first_folder != second_folder, "precondition: two kept backups"
    assert get_job(first.job_id, data_dir=data_dir) == first and get_job(second.job_id, data_dir=data_dir) == second
    assert job_archive(first.job_id, data_dir=data_dir) == (first_folder / first.file_name, first.file_name), "the archive is served from the kept folder"
    second_before = sorted(os.listdir(second_folder))
    delete_job(first.job_id, data_dir=data_dir)
    assert not first_folder.exists(), "the kept folder is removed, archive with it"
    for call in (get_job, job_archive, delete_job):
        with pytest.raises(BackupJobNotFoundError):
            call(first.job_id, data_dir=data_dir)
    assert sorted(os.listdir(second_folder)) == second_before and get_job(second.job_id, data_dir=data_dir) == second, "the other kept backup is untouched"
    print_success("found by id, deleted alone")


def test_a_kept_job_never_expires_by_age(data_dir, monkeypatch):
    """(m) Ten days on, a kept job still reads and serves its archive; neither ``remove_expired_jobs``, nor
    ``end_interrupted_jobs``, nor the next start touches it."""
    job, folder = run_backup(data_dir=data_dir)
    later = datetime.now(UTC) + 10 * DAY
    monkeypatch.setattr(jobs, "_now", lambda: later)
    assert get_job(job.job_id, data_dir=data_dir) == job, "ten days on, the kept job reads as written"
    assert job_archive(job.job_id, data_dir=data_dir) == (folder / job.file_name, job.file_name), "and its archive is served"
    assert remove_expired_jobs(data_dir, now=later) == 0, "the removal of expired jobs counts and removes nothing"
    assert end_interrupted_jobs(data_dir) == 0
    following, following_folder = run_backup(data_dir=data_dir)
    assert folder.is_dir() and following_folder.is_dir() and following_folder != folder, "the next start leaves it alone"
    print_success("a kept job does not expire")


def test_a_kept_job_written_by_hand_with_an_old_end_reads_and_serves(data_dir, frozen_now):
    """(m) Not only what this process kept: a state two days old in ``backups/`` is a job."""
    planted = retention_cases.plant_kept(data_dir, created=frozen_now - 2 * DAY, size=300)
    assert get_job(planted.job.job_id, data_dir=data_dir) == planted.job, "two days after its end, the job reads as written"
    assert job_archive(planted.job.job_id, data_dir=data_dir) == (planted.archive, planted.job.file_name)


def test_the_job_is_found_by_the_id_of_its_state_not_by_the_start_of_it(data_dir):
    """(m) Two kept backups whose ids begin with the same 8 digits: each id finds its own, and an id that is nobody's, with
    the same start, is not found."""
    first_id, second_id, stranger_id = ("1a2b3c4d" + tail * 24 for tail in ("0", "f", "7"))
    first = retention_cases.plant_kept(data_dir, created=datetime(2026, 10, 1, 8, 0, tzinfo=UTC), job_id=first_id)
    second = retention_cases.plant_kept(data_dir, created=datetime(2026, 10, 2, 8, 0, tzinfo=UTC), job_id=second_id)
    assert first.folder.name.endswith("-1a2b3c4d") and second.folder.name.endswith("-1a2b3c4d"), "precondition: the two names end alike"
    assert get_job(first_id, data_dir=data_dir) == first.job and get_job(second_id, data_dir=data_dir) == second.job
    assert job_archive(second_id, data_dir=data_dir)[0] == second.archive, "the archive of the second is the second's"
    for call in (get_job, job_archive, delete_job):
        with pytest.raises(BackupJobNotFoundError):
            call(stranger_id, data_dir=data_dir)
    delete_job(second_id, data_dir=data_dir)
    assert not second.folder.exists() and first.folder.is_dir(), "deleting the second leaves the first"


def test_a_failed_backup_stays_in_jobs_and_expires_after_an_hour(data_dir, monkeypatch):
    """(m) Nothing failed is kept: it stays in ``.jobs/<id>`` as today."""
    monkeypatch.setattr(jobs, "build_archive", BrokenBuild(jobs.build_archive))
    job, _folder = run_backup(data_dir=data_dir)
    assert job.status == "failed" and job_folders(data_dir) == [job.job_id], f"the failed job is in .jobs/: {job_folders(data_dir)}"
    assert kept_folders(data_dir) == [], "and nothing is kept"
    monkeypatch.setattr(jobs, "_now", lambda: job.finished_at + JOB_RETENTION - timedelta(minutes=1))
    assert get_job(job.job_id, data_dir=data_dir) == job, "59 minutes on, it still reads"
    monkeypatch.setattr(jobs, "_now", lambda: job.finished_at + JOB_RETENTION + timedelta(minutes=1))
    expect_not_found(get_job, job.job_id, data_dir)
    assert job_folders(data_dir) == [], "an hour and a minute on, it is gone"


def test_a_finished_backup_not_kept_whose_archive_a_restart_swept_answers_not_found_and_can_be_deleted(data_dir):
    """(m) CLD-3b: the start empties the work folder of every backup not running (``sweep_work_folder``), so the archive
    of a finished backup that was not kept (a hosting panel's, ``--output``) is gone after a restart while its state
    still says done. The job reads done, its archive is ``BackupJobNotFoundError`` (the route's 404
    ``backup_job_not_found``), never a traceback, and the job can be deleted."""
    from backend.app.services.platform.instance_backup.leftovers import sweep_work_folder  # noqa: PLC0415

    job, folder = run_backup(data_dir=data_dir, keep=False)
    assert job.status == "done" and (folder / job.file_name).is_file(), "precondition: the archive in the work folder"
    assert sweep_work_folder(data_dir) >= 1 and not folder.exists(), "the start's sweep removes the finished job's work folder"
    assert jobs.get_job(job.job_id, data_dir=data_dir).status == "done", "the state on the volume still reads done"
    expect_not_found(job_archive, job.job_id, data_dir)
    jobs.delete_job(job.job_id, data_dir=data_dir)
    assert not job_dir(data_dir, job.job_id).exists(), "the job is deleted"
    print_success("archive swept at start → not found, job deletable")


def test_a_backup_run_without_keeping_stays_in_jobs_is_served_for_an_hour_and_expires(data_dir, monkeypatch):
    """(m) ``run_backup(keep=False)`` (the command line with ``--output``): done, its state in ``.jobs/<id>``, its archive
    left in the work folder (CLD-3b), which is the folder answered; no kept folder. Served for an hour, then the read
    removes both."""
    job, folder = run_backup(data_dir=data_dir, keep=False)
    work = work_folder(data_dir, job.job_id)
    assert job.status == "done" and folder == work, f"the folder answered is the job's work folder: {folder}"
    assert sorted(os.listdir(work)) == [job.file_name], f"the archive alone stays in the work folder: {sorted(os.listdir(work))}"
    assert os.listdir(job_dir(data_dir, job.job_id)) == [STATE_FILE] and kept_folders(data_dir) == [], "the state alone is in .jobs/ and nothing is kept"
    monkeypatch.setattr(jobs, "_now", lambda: job.finished_at + JOB_RETENTION - timedelta(minutes=1))
    assert job_archive(job.job_id, data_dir=data_dir) == (work / job.file_name, job.file_name), "59 minutes on, the archive is served from the work folder"
    monkeypatch.setattr(jobs, "_now", lambda: job.finished_at + JOB_RETENTION + timedelta(minutes=1))
    expect_not_found(job_archive, job.job_id, data_dir)
    assert not job_dir(data_dir, job.job_id).exists() and not work.exists(), "an hour and a minute on, the state and the work folder are gone"


def refuse_the_move_into_backups(monkeypatch, data_dir: Path) -> list[str]:
    """Every way to move a folder into ``backups/`` (``os.rename``, ``os.replace``, ``shutil.move``, which ``Path.rename``
    and ``Path.replace`` go through) fails with ``EACCES``; any other move is the real one. The names refused, in order."""
    refused: list[str] = []
    backups = backups_dir(data_dir)

    def wrap(owner, name: str) -> None:
        real = getattr(owner, name)

        def wrapper(source, destination, *args, **kwargs):
            try:
                into_backups = Path(os.fspath(destination)).parent == backups
            except TypeError:
                into_backups = False
            if into_backups:
                refused.append(name)
                raise os_error(errno.EACCES)
            return real(source, destination, *args, **kwargs)

        monkeypatch.setattr(owner, name, wrapper)

    for owner, name in ((os, "rename"), (os, "replace"), (jobs.shutil, "move")):
        wrap(owner, name)
    return refused


def test_a_move_that_fails_leaves_the_job_in_jobs_valid_and_is_logged(data_dir, monkeypatch):
    """(m) The ``rename`` fails: the run still ends ``done``, its folder stays in ``.jobs/`` as before FB-24, readable and
    served, the lock is released, and one error is logged for it."""
    print_section("A move that fails")
    refused = refuse_the_move_into_backups(monkeypatch, data_dir)
    with jobs_logs() as events:
        job, folder = run_backup(data_dir=data_dir)
    assert refused, "barrier: the run tried to move its folder into backups/"
    assert job.status == "done", f"a move that fails does not fail the backup: {job}"
    assert folder == job_dir(data_dir, job.job_id) and sorted(os.listdir(folder)) == sorted([STATE_FILE, job.file_name]), f"the folder stays in .jobs/ with its state and archive: {folder}"
    assert kept_folders(data_dir) == [], "nothing was moved"
    assert get_job(job.job_id, data_dir=data_dir) == job and job_archive(job.job_id, data_dir=data_dir)[0] == folder / job.file_name, "the job is valid: it reads and serves"
    assert not jobs._run_lock_held(data_dir), "the lock is released"
    assert [event for event in events if event.get("log_level") in ("error", "critical") and event.get("job_id") == job.job_id], f"one error names the job: {[(event.get('log_level'), event.get('event')) for event in events]}"
    print_success("move refused: done, valid, in .jobs/")


@pytest.mark.parametrize("reader", [get_job, job_archive, delete_job], ids=lambda reader: reader.__name__)
def test_a_move_between_the_search_and_the_read_is_not_a_404(data_dir, monkeypatch, reader):
    """(m) The run's ``rename`` lands just as the reader opens ``.jobs/<id>``: the read is tried once more, in
    ``backups/``, and finds the job."""
    job, folder = finished_job(data_dir, finished=datetime.now(UTC) - timedelta(minutes=1))
    moved_to = kept_folder(data_dir, job)
    real_read = jobs._read_state
    moved: list[bool] = []

    def read_as_the_move_lands(path: Path) -> BackupJob:
        if path == folder and not moved:
            moved.append(True)
            moved_to.parent.mkdir(exist_ok=True)
            os.rename(folder, moved_to)
            raise BackupJobNotFoundError("No such backup job")
        return real_read(path)

    monkeypatch.setattr(jobs, "_read_state", read_as_the_move_lands)
    answer = reader(job.job_id, data_dir=data_dir)
    assert moved, "barrier: the reader opened the state in .jobs/ and the move landed"
    if reader is get_job:
        assert answer == job
    elif reader is job_archive:
        assert answer == (moved_to / job.file_name, job.file_name)
    else:
        assert not moved_to.exists(), "delete_job removed the folder the move brought"


class CleanupSpy:
    """``apply_cleanup`` in place of the product's, set on ``retention`` and on any module that bound it (``raising=False``):
    what it saw when called, and, when asked, the error it raises."""

    def __init__(self, data_dir: Path, error: BaseException | None = None) -> None:
        self.data_dir = data_dir
        self.error = error
        self.calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
        self.seen: list[dict[str, Any]] = []

    def __call__(self, *args: Any, **kwargs: Any) -> tuple[str, ...]:
        self.calls.append((args, kwargs))
        self.seen.append({"kept": kept_folders(self.data_dir), "jobs": job_folders(self.data_dir), "lock_held": jobs._run_lock_held(self.data_dir)})
        if self.error is not None:
            raise self.error
        return ()


def spy_on_cleanup(monkeypatch, data_dir: Path, error: BaseException | None = None) -> CleanupSpy:
    module = retention_cases.retention_module()
    retention_cases.new_attr(module, "apply_cleanup")
    spy = CleanupSpy(data_dir, error=error)
    monkeypatch.setattr(module, "apply_cleanup", spy)
    monkeypatch.setattr(jobs, "apply_cleanup", spy, raising=False)
    return spy


@pytest.mark.parametrize("start", [start_backup, run_backup], ids=["start_backup", "run_backup"])
def test_after_a_backup_that_ended_done_the_cleanup_runs_once_when_the_folder_is_kept(data_dir, monkeypatch, start):
    """(m) Called for this data directory, after the move (the kept folder is there, ``.jobs/`` holds none); not for a
    backup that failed."""
    spy = spy_on_cleanup(monkeypatch, data_dir)
    made = backup_made(start, data_dir)
    assert isinstance(made, BackupJob) and made.status == "done", f"precondition: {made}"
    assert len(spy.calls) == 1, f"one clean-up after one backup: {spy.calls}"
    args, kwargs = spy.calls[0]
    assert data_dir in args or kwargs.get("data_dir") == data_dir, f"for the data directory of the run: {args} {kwargs}"
    assert spy.seen[0]["kept"] == [kept_folder(data_dir, made).name] and spy.seen[0]["jobs"] == [], f"after the move: {spy.seen[0]}"
    monkeypatch.setattr(jobs, "build_archive", BrokenBuild(jobs.build_archive))
    failed = backup_made(start, data_dir)
    assert isinstance(failed, BackupJob) and failed.status == "failed", f"precondition: the next build fails: {failed}"
    assert len(spy.calls) == 1, "and none after a failed backup"


@pytest.mark.parametrize("start", [start_backup, run_backup], ids=["start_backup", "run_backup"])
def test_a_cleanup_that_raises_changes_nothing_in_the_outcome_of_the_backup(data_dir, monkeypatch, start):
    """(m) An error there is logged and swallowed: the backup is done and kept, the lock is free."""
    spy = spy_on_cleanup(monkeypatch, data_dir, error=RuntimeError("the clean-up broke"))
    with jobs_logs() as events:
        made = backup_made(start, data_dir)
    assert spy.calls, "barrier: the clean-up ran"
    assert isinstance(made, BackupJob) and made.status == "done" and made.error_code is None, f"the outcome is the backup's own: {made}"
    assert kept_folders(data_dir) == [kept_folder(data_dir, made).name], "the backup is kept"
    assert get_job(made.job_id, data_dir=data_dir) == made and not jobs._run_lock_held(data_dir), "it reads, and the lock is free"
    assert {str(event.get("log_level")) for event in events} & {"warning", "error", "critical"}, f"the error is logged: {[(event.get('log_level'), event.get('event')) for event in events]}"


@pytest.mark.parametrize("start", [start_backup, run_backup], ids=["start_backup", "run_backup"])
def test_the_cleanup_after_a_backup_removes_the_kept_backups_the_policy_names_and_never_the_new_one(data_dir, monkeypatch, start):
    """(m) With a policy of one day, a kept backup ten days old goes after the next backup; the new one stays."""
    module = retention_cases.retention_module()
    retention_cases.new_attr(module, "read_policy")
    monkeypatch.setattr(module, "read_policy", lambda: retention_cases.cleanup_policy(0, 1))
    old = retention_cases.plant_kept(data_dir, created=datetime.now(UTC) - 10 * DAY, size=500)
    made = backup_made(start, data_dir)
    assert isinstance(made, BackupJob) and made.status == "done", f"precondition: {made}"
    assert not old.folder.exists(), "the old kept backup was removed by the clean-up of the run"
    assert kept_folders(data_dir) == [kept_folder(data_dir, made).name], f"the new backup stays: {kept_folders(data_dir)}"


# =============================================================================
# (o) Lot 90 B2: a hosting panel's backup is temporary
# =============================================================================


def test_a_panel_backup_started_in_the_background_stays_a_job_of_jobs_and_is_never_kept(data_dir):
    """(o) Criterion 2 of the cloud: ``start_backup(origin="panel")`` ends done, its state in ``backups/.jobs/<id>/`` and
    its archive in the work folder (CLD-3b), never a kept folder, never in ``list_kept``; the job id finds it (state,
    archive) and deletes it, work folder and all."""
    first = start_backup(origin="panel", data_dir=data_dir)
    job = wait_until_finished(first.job_id, data_dir)
    assert job.status == "done", f"the panel's backup ends done: {job}"
    folder = job_dir(data_dir, job.job_id)
    work = work_folder(data_dir, job.job_id)
    assert os.listdir(folder) == [STATE_FILE], f"the state alone stays in .jobs/<id>: {sorted(os.listdir(folder))}"
    assert os.listdir(work) == [job.file_name], f"the archive alone stays in the work folder: {sorted(os.listdir(work))}"
    assert kept_folders(data_dir) == [], f"no kept folder: {kept_folders(data_dir)}"
    assert [item.job.job_id for item in retention_cases.retention_module().list_kept(data_dir)] == [], "never among the owner's kept backups"
    assert get_job(job.job_id, data_dir=data_dir) == job, "its id still reads it"
    path, name = job_archive(job.job_id, data_dir=data_dir)
    assert path == work / job.file_name and name == job.file_name, f"and serves its archive from the work folder: {path}"
    delete_job(job.job_id, data_dir=data_dir)
    assert not folder.exists() and not work.exists(), "the panel's DELETE removes it: state, work folder and archive"
    with pytest.raises(BackupJobNotFoundError):
        get_job(job.job_id, data_dir=data_dir)
    print_success("panel: state in .jobs/<id>, archive in the work folder, not kept, read, served, deleted")


@pytest.mark.parametrize("origin", ["ui", "cli"])
def test_a_backup_of_any_other_origin_started_in_the_background_is_still_kept(data_dir, origin):
    """(o) Barrier: only the hosting panel's backups are temporary (``jobs.TEMPORARY_ORIGINS``)."""
    assert jobs.TEMPORARY_ORIGINS == frozenset({"panel"}), f"the temporary origins: {jobs.TEMPORARY_ORIGINS}"
    first = start_backup(origin=origin, data_dir=data_dir)
    job = wait_until_finished(first.job_id, data_dir)
    assert job.status == "done" and kept_folders(data_dir) == [kept_folder(data_dir, job).name], f"{origin}: kept as before: {kept_folders(data_dir)}"
    assert not job_dir(data_dir, job.job_id).exists(), f"{origin}: nothing left in .jobs/"


def test_a_panel_job_leaves_only_its_state_on_the_volume_and_any_sweep_removes_its_archive_past_its_hour(data_dir):
    """(o) Criteria 1 and 3 of the cloud, since CLD-3b: the panel's archive never reaches the volume. The data directory
    holds the job's state only, the archive is in the work folder; a minute short of ``JOB_RETENTION`` after its end the
    sweep keeps both, a second past it the sweep removes both, and the id then answers not found, its deletion too (the
    panel's ``DELETE`` 404 ``backup_job_not_found``)."""
    first = start_backup(origin="panel", data_dir=data_dir)
    job = wait_until_finished(first.job_id, data_dir)
    folder = job_dir(data_dir, job.job_id)
    work = work_folder(data_dir, job.job_id)
    assert files_under(data_dir, ".zip", ".part") == [], f"no archive anywhere on the data directory: {files_under(data_dir, '.zip', '.part')}"
    assert os.listdir(folder) == [STATE_FILE], f"the volume holds the job's state only: {os.listdir(folder)}"
    assert (work / job.file_name).stat().st_size == job.file_size, "the archive is whole, in the work folder"
    assert remove_expired_jobs(data_dir, now=job.finished_at + JOB_RETENTION - timedelta(minutes=1)) == 0 and folder.is_dir() and work.is_dir(), "within its hour both stay"
    assert remove_expired_jobs(data_dir, now=job.finished_at + JOB_RETENTION + timedelta(seconds=1)) == 1, "past its hour the sweep removes it"
    assert not folder.exists() and not work.exists(), "state and archive gone, the work folder with it"
    for read in (get_job, delete_job):
        with pytest.raises(BackupJobNotFoundError):
            read(job.job_id, data_dir=data_dir)
    print_success(f"state on the volume, archive ({job.file_size} B) in the work folder for JOB_RETENTION, then both removed by the sweep")


def test_a_folder_removed_while_the_sweep_looks_at_it_is_skipped(data_dir, monkeypatch):
    """(o) The sweep runs in every scheduler run of every process, beside the reads that remove an expired job: a folder
    whose state vanished and that is gone by the time its date is read is skipped, never an error."""
    old = datetime.now(UTC) - JOB_RETENTION - timedelta(hours=1)
    job = write_job(data_dir, status="done", created=old, finished=old, origin="panel")
    folder = job_dir(data_dir, job.job_id)
    real_read = jobs._read_state

    def read_then_vanish(path: Path) -> BackupJob:
        if path == folder:
            for entry in folder.iterdir():
                entry.unlink()
            folder.rmdir()
        return real_read(path)

    monkeypatch.setattr(jobs, "_read_state", read_then_vanish)
    assert remove_expired_jobs(data_dir) == 0, "a folder another remover took is not counted"
    assert not folder.exists()


def test_the_owners_cleanup_never_sees_a_panel_backup(data_dir):
    """(o) Criterion 2 of the cloud: the clean-up of the kept backups keeps the owner's latest backup whatever the panel
    did after it; the panel's job is neither «the latest» nor removed by it."""
    retention = retention_cases.retention_module()
    older, _ = run_backup(origin="ui", data_dir=data_dir)
    latest, _ = run_backup(origin="ui", data_dir=data_dir)
    first = start_backup(origin="panel", data_dir=data_dir)
    panel = wait_until_finished(first.job_id, data_dir)
    removed = retention.apply_cleanup(data_dir, retention.CleanupPolicy(max_days=1), now=datetime.now(UTC) + timedelta(days=30))
    assert removed == (older.job_id,), f"only the owner's older backup goes, the owner's latest stays: {removed}"
    assert kept_folders(data_dir) == [kept_folder(data_dir, latest).name], f"the owner's latest is kept: {kept_folders(data_dir)}"
    assert job_dir(data_dir, panel.job_id).is_dir(), "and the panel's job is untouched, left to its own expiry"
    print_success("owner's latest kept, older removed, panel's job untouched")


# =============================================================================
# (p) CLD-3b: the work folder outside the data directory, and a kept archive moved across disks
# =============================================================================


@dataclass
class AcrossDisks:
    """The work folder on another disk than the data directory, in this process only: ``os.rename`` of anything under
    the work folder's ``jobs/`` fails with ``EXDEV`` (as it does between two file systems; every other rename, the move
    of a job folder to its kept folder included, is the real one), and ``Path.stat`` of a path there answers another
    ``st_dev``. ``refused``: the renames refused, as (source, target)."""

    work_jobs: Path
    refused: list[tuple[Path, Path]] = field(default_factory=list)


@pytest.fixture
def across_disks(data_dir, monkeypatch) -> AcrossDisks:
    world = AcrossDisks(work_jobs=work_jobs_dir(data_dir).resolve())
    real_rename = os.rename
    real_stat = Path.stat

    def under_work(path) -> bool:
        return Path(os.fspath(path)).resolve().is_relative_to(world.work_jobs)

    def rename(source, target, *args, **kwargs):
        if under_work(source):
            world.refused.append((Path(os.fspath(source)), Path(os.fspath(target))))
            raise os_error(errno.EXDEV)
        return real_rename(source, target, *args, **kwargs)

    def stat_on_its_disk(self, *args, **kwargs):
        info = real_stat(self, *args, **kwargs)
        if not under_work(self):
            return info
        return os.stat_result((info.st_mode, info.st_ino, info.st_dev + 1, info.st_nlink, info.st_uid, info.st_gid, info.st_size, int(info.st_atime), int(info.st_mtime), int(info.st_ctime)))

    monkeypatch.setattr(os, "rename", rename)
    monkeypatch.setattr(Path, "stat", stat_on_its_disk)
    return world


def volume_free(monkeypatch, data_dir: Path, *, past_the_reserve: int) -> list[int]:
    """``shutil.disk_usage`` of a job folder on the data directory answering, as free, the size of the archive waiting
    in its work folder plus the reserve plus ``past_the_reserve`` (negative: short of it); every other path the real
    disk. The free bytes answered for the job folder, in order."""
    real = shutil.disk_usage
    jobs_folder = jobs_dir(data_dir).resolve()
    answered: list[int] = []

    def disk_usage(path):
        folder = Path(os.fspath(path)).resolve()
        if folder.parent != jobs_folder or not is_job_id(folder.name):
            return real(path)
        waiting = [entry for entry in backup_work_dir(data_dir, folder.name).iterdir() if entry.suffix == ".zip"]
        assert len(waiting) == 1, f"precondition: one archive waits in the work folder when the volume is asked: {waiting}"
        free = waiting[0].stat().st_size + disk_reserve_bytes() + past_the_reserve
        answered.append(free)
        return SimpleNamespace(total=1 << 40, used=(1 << 40) - free, free=free)

    monkeypatch.setattr(shutil, "disk_usage", disk_usage)
    return answered


def test_a_backup_builds_in_the_work_folder_outside_the_data_directory_and_removes_it_once_kept(data_dir, monkeypatch):
    """(p) The build is given the job's work folder, ``<work>/jobs/backup-<id>``, outside the data directory; once the
    backup is kept, the work folder is gone and the kept folder holds its state and its archive."""
    given: list[Path] = []
    real_build = jobs.build_archive

    def build(data_dir, work_dir, target, **kwargs):
        given.append(work_dir)
        return real_build(data_dir, work_dir, target, **kwargs)

    monkeypatch.setattr(jobs, "build_archive", build)
    job, folder = run_backup(data_dir=data_dir)
    assert job.status == "done" and folder == kept_folder(data_dir, job), f"precondition: kept: {job}, {folder}"
    assert given == [work_folder(data_dir, job.job_id)], f"the build was given the job's work folder: {given}"
    assert not given[0].exists(), "the work folder is removed once the backup is kept"
    assert sorted(os.listdir(folder)) == sorted([STATE_FILE, job.file_name]), f"the kept folder: state and archive: {sorted(os.listdir(folder))}"
    assert file_digest(folder / job.file_name) == (job.file_size, job.file_sha256), "the archive kept is the one built"
    print_success("built in the work folder, kept on the volume, work folder removed")


def test_a_kept_backup_built_on_another_disk_lands_whole_in_its_kept_folder(data_dir, across_disks):
    """(p) The archive cannot be renamed across disks: it is copied (``move_durably``), readable by its owner only, whole,
    into the job's folder, which then becomes the kept folder; no ``.part`` anywhere, the work folder removed."""
    job, folder = run_backup(data_dir=data_dir)
    assert (job.status, job.error_code) == ("done", None), f"the backup is done: {job}"
    assert [(source.name, target.name) for source, target in across_disks.refused] == [(job.file_name, job.file_name)], f"barrier: the rename of the archive across disks was refused, once: {across_disks.refused}"
    assert folder == kept_folder(data_dir, job), f"the backup is kept: {folder}"
    archive_path = folder / job.file_name
    assert sorted(os.listdir(folder)) == sorted([STATE_FILE, job.file_name]), f"state and archive in the kept folder: {sorted(os.listdir(folder))}"
    assert file_digest(archive_path) == (job.file_size, job.file_sha256), "the copy is whole: its size and SHA-256 are the job's"
    if POSIX:
        assert mode(archive_path) == 0o600, f"the copy is readable by its owner only: {oct(mode(archive_path))}"
    assert check_archive(archive_path).ok, "and it is an archive that checks ok"
    assert files_under(data_dir, ".part") == [], f"no partial copy on the volume: {files_under(data_dir, '.part')}"
    assert not work_folder(data_dir, job.job_id).exists(), "the work folder is removed"
    print_success(f"{job.file_name}: copied across disks, whole, 0600")


@pytest.mark.parametrize(("past_the_reserve", "kept"), [pytest.param(-1, False, id="one-byte-short"), pytest.param(0, True, id="exactly-enough")])
def test_a_kept_backup_moved_across_disks_needs_its_size_and_the_reserve_free_on_the_volume(data_dir, monkeypatch, across_disks, past_the_reserve, kept):
    """(p) Before the copy across disks the volume must keep ``disk_reserve_bytes`` (64 MiB) free after it: one byte short,
    the job fails ``backup_no_space`` with nothing on the volume but its state (no ``.part``) and the work folder removed;
    exactly enough, the backup is kept."""
    answered = volume_free(monkeypatch, data_dir, past_the_reserve=past_the_reserve)
    job, folder = run_backup(data_dir=data_dir)
    assert len(answered) == 1, f"barrier: the free space of the volume was asked once, for the job folder: {answered}"
    work = work_folder(data_dir, job.job_id)
    assert files_under(data_dir, ".part") == [], f"no partial copy on the volume: {files_under(data_dir, '.part')}"
    assert not work.exists(), "the work folder is removed"
    if kept:
        assert (job.status, folder) == ("done", kept_folder(data_dir, job)), f"exactly the size and the reserve free: kept: {job}"
        assert file_digest(folder / job.file_name) == (job.file_size, job.file_sha256), "whole"
    else:
        assert (job.status, job.error_code, job.file_name) == ("failed", "backup_no_space", None), f"one byte short of the reserve: backup_no_space: {job}"
        assert across_disks.refused == [], f"refused before any copy began: {across_disks.refused}"
        assert os.listdir(job_dir(data_dir, job.job_id)) == [STATE_FILE] and kept_folders(data_dir) == [], f"only the state on the volume, nothing kept: {os.listdir(job_dir(data_dir, job.job_id))}"
        assert not jobs._run_lock_held(data_dir), "the lock is released"
    print_success(f"{past_the_reserve:+d} bytes past the reserve: {'kept' if kept else 'backup_no_space'}")


def test_a_volume_that_fills_up_during_the_copy_across_disks_ends_the_job_with_backup_no_space(data_dir, monkeypatch, across_disks):
    """(p) The copy finds the volume full half way (``ENOSPC``): the job fails ``backup_no_space``, the partial copy is
    removed, only the state is on the volume, and the work folder is removed."""
    real_copy = shutil.copyfileobj
    stopped: list[str] = []

    def copy_until_full(source, target, *args, **kwargs):
        if not Path(getattr(source, "name", "")).resolve().is_relative_to(across_disks.work_jobs):
            return real_copy(source, target, *args, **kwargs)
        target.write(source.read(64))
        target.flush()
        stopped.append(Path(source.name).name)
        raise os_error(errno.ENOSPC)

    monkeypatch.setattr(shutil, "copyfileobj", copy_until_full)
    job, _folder = run_backup(data_dir=data_dir)
    assert stopped, f"barrier: the copy across disks began: {job}"
    assert (job.status, job.error_code, job.file_name) == ("failed", "backup_no_space", None), f"a full volume during the copy: backup_no_space: {job}"
    assert files_under(data_dir, ".part", ".zip") == [], f"no partial copy nor archive on the volume: {files_under(data_dir, '.part', '.zip')}"
    assert os.listdir(job_dir(data_dir, job.job_id)) == [STATE_FILE] and kept_folders(data_dir) == [], "only the state on the volume"
    assert not work_folder(data_dir, job.job_id).exists(), "the work folder is removed"
    print_success("ENOSPC during the copy → backup_no_space, nothing partial left")


@pytest.mark.parametrize("read", ["get_job", "end_interrupted_jobs"])
def test_a_run_that_died_with_its_process_has_its_work_folder_removed(data_dir, read):
    """(p) A state that says running while nobody holds the lock is ended ``backup_interrupted``: its work folder, with the
    database copy and the partial archive the dead run left there, is removed; only the state stays."""
    job = write_job(data_dir, status="running", created=datetime.now(UTC) - timedelta(minutes=5))
    work = ensure_backup_work_dir(data_dir, job.job_id)
    (work / "app.db").write_bytes(b"a database copy")
    (work / (archive_name(job.created_at) + ".part")).write_bytes(b"PK part of an archive")
    if read == "get_job":
        ended = get_job(job.job_id, data_dir=data_dir)
    else:
        assert end_interrupted_jobs(data_dir) == 1, "the dead run is ended"
        ended = get_job(job.job_id, data_dir=data_dir)
    assert (ended.status, ended.error_code) == ("failed", "backup_interrupted"), f"the dead run reads interrupted: {ended}"
    assert not work.exists(), f"its work folder is removed: {sorted(os.listdir(work)) if work.exists() else None}"
    assert os.listdir(job_dir(data_dir, job.job_id)) == [STATE_FILE], "only the state stays"
    print_success(f"{read}: interrupted, work folder removed")


def test_deleting_a_finished_job_removes_its_work_folder(data_dir):
    """(p) ``delete_job`` of a backup not kept (``keep=False``): its state on the volume and its work folder, archive
    included, both removed."""
    job, folder = run_backup(data_dir=data_dir, keep=False)
    assert job.status == "done" and (folder / job.file_name).is_file(), f"precondition: the archive waits in the work folder: {folder}"
    delete_job(job.job_id, data_dir=data_dir)
    assert not folder.exists() and not job_dir(data_dir, job.job_id).exists(), "state and work folder removed"
    expect_not_found(job_archive, job.job_id, data_dir)


# =============================================================================
# (q) L6: room for a kept backup, by the rules of the clean-up
# =============================================================================


@dataclass
class ShortVolume:
    """The volume of the data directory, as ``shutil.disk_usage`` answers of a job folder there: ``short`` bytes less than
    the archive waiting and the reserve, plus what the planted backups that are gone weighed."""

    short: int
    planted: list[retention_cases.Planted]
    asked: list[int] = field(default_factory=list)


def short_volume(monkeypatch, data_dir: Path, planted: list[retention_cases.Planted], *, short: int) -> ShortVolume:
    world = ShortVolume(short=short, planted=planted)
    real = shutil.disk_usage
    jobs_folder = jobs_dir(data_dir).resolve()

    def disk_usage(path):
        folder = Path(os.fspath(path)).resolve()
        if folder.parent != jobs_folder or not is_job_id(folder.name):
            return real(path)
        [waiting] = [entry for entry in backup_work_dir(data_dir, folder.name).iterdir() if entry.suffix == ".zip"]
        gone = sum(item.job.file_size for item in world.planted if not item.folder.exists())
        free = waiting.stat().st_size + disk_reserve_bytes() - world.short + gone
        world.asked.append(free)
        return SimpleNamespace(total=1 << 40, used=0, free=free)

    monkeypatch.setattr(shutil, "disk_usage", disk_usage)
    return world


def rules(monkeypatch, *, max_mb: int = 0, max_days: int = 0) -> None:
    module = retention_cases.retention_module()
    monkeypatch.setattr(module, "read_policy", lambda: module.CleanupPolicy(max_mb=max_mb, max_days=max_days))


def three_kept(data_dir: Path) -> list[retention_cases.Planted]:
    """The latest, and two older than 30 days of 1000 bytes each."""
    now = datetime.now(UTC)
    return [retention_cases.plant_kept(data_dir, created=now - timedelta(days=days), size=1000) for days in (1, 40, 50)]


def test_a_backup_without_room_takes_the_place_of_those_the_rules_would_remove(data_dir, monkeypatch, across_disks):
    """(q) 1500 bytes short, two backups of 1000 older than 30 days: both go, as they would once the new one is there, and it
    is kept. The room it lacked is no longer asked for."""
    latest, *old = three_kept(data_dir)
    rules(monkeypatch, max_days=30)
    space_needed.record(data_dir, "backup", "volume", 1500)
    world = short_volume(monkeypatch, data_dir, [latest, *old], short=1500)
    job, folder = run_backup(data_dir=data_dir)
    assert len(world.asked) == 2, f"barrier: the volume was asked again after the clean-up: {world.asked}"
    assert (job.status, folder) == ("done", kept_folder(data_dir, job)), f"kept: {job}"
    assert file_digest(folder / job.file_name) == (job.file_size, job.file_sha256), "whole"
    assert [item.folder.exists() for item in (latest, *old)] == [True, False, False], "the two the rules take are gone, the latest of before stays"
    assert space_needed.read(data_dir) is None, "no room is asked for any more"
    print_success("two old ones gone, the new one kept")


@pytest.mark.parametrize(("short", "fits"), [pytest.param(1500, True, id="the-others-are-enough"), pytest.param(2001, False, id="it-would-take-the-safety-backup")])
def test_a_protected_safety_backup_never_makes_room(data_dir, monkeypatch, across_disks, short, fits):
    """(q) A restore's safety backup that may be the only way back (no state of a restore says otherwise) is older than the
    rule allows and stays, and its size is not counted on: when only it would make the room, nothing goes."""
    planted = three_kept(data_dir)
    safety = retention_cases.plant_kept(data_dir, created=datetime.now(UTC) - timedelta(days=60), size=1000, origin="pre-restore")
    rules(monkeypatch, max_days=30)
    short_volume(monkeypatch, data_dir, [*planted, safety], short=short)
    job, _folder = run_backup(data_dir=data_dir)
    assert job.status == ("done" if fits else "failed"), f"{job}"
    assert safety.archive.is_file(), "the safety backup stays"
    assert [item.folder.exists() for item in planted] == ([True, False, False] if fits else [True, True, True]), "the others go only when they are enough"
    print_success(f"{short} bytes short: {'room made without it' if fits else 'nothing removed'}")


def test_the_new_backup_counts_in_the_size_the_rules_allow(data_dir, monkeypatch, across_disks):
    """(q) The kept ones alone are within 1 MiB, by 100 bytes: only with the new one counted does the rule take the oldest,
    as it would right after."""
    now = datetime.now(UTC)
    half = 512 * 1024
    planted = [retention_cases.plant_kept(data_dir, created=now - timedelta(days=days), size=size) for days, size in ((1, half), (2, half - 100))]
    rules(monkeypatch, max_mb=1)
    short_volume(monkeypatch, data_dir, planted, short=1500)
    job, _folder = run_backup(data_dir=data_dir)
    assert job.status == "done" and job.file_size > 100, f"kept, and it passes the limit: {job}"
    assert [item.folder.exists() for item in planted] == [True, False], "the oldest left its place"
    print_success("the new one counted: the oldest goes")


@pytest.mark.parametrize(
    ("max_days", "short"),
    [pytest.param(30, 2001, id="not-enough-even-so"), pytest.param(0, 1500, id="no-rule"), pytest.param(45, 1500, id="the-rules-take-too-little")],
)
def test_when_the_rules_cannot_make_the_room_nothing_is_removed(data_dir, monkeypatch, across_disks, max_days, short):
    """(q) The sizes are counted first: a backup that would not fit anyway costs none of the others."""
    planted = three_kept(data_dir)
    rules(monkeypatch, max_days=max_days)
    world = short_volume(monkeypatch, data_dir, planted, short=short)
    before = kept_folders(data_dir)
    job, _folder = run_backup(data_dir=data_dir)
    assert len(world.asked) == 1, f"barrier: the volume was asked, and only once: {world.asked}"
    assert (job.status, job.error_code) == ("failed", "backup_no_space"), f"{job}"
    assert kept_folders(data_dir) == before, f"nothing removed: {kept_folders(data_dir)}"
    assert not work_folder(data_dir, job.job_id).exists(), "the work folder is removed"
    print_success(f"{short} bytes short, {max_days} days: refused, nothing removed")


@pytest.mark.parametrize("the_latest", ["sound", "damaged"])
def test_the_latest_backup_and_the_latest_sound_one_stay_until_the_new_one_is_there(data_dir, monkeypatch, across_disks, the_latest):
    """(q) A total of 1 MiB that only the new backup fits: once it is there the rules take every other one, but until then
    those are the way back. Refused, they are all there."""
    now = datetime.now(UTC)
    sound = retention_cases.plant_kept(data_dir, created=now - timedelta(days=9), size=2 * 1024 * 1024)
    planted = [sound]
    if the_latest == "damaged":
        newer = retention_cases.plant_kept(data_dir, created=now - timedelta(days=2), size=2 * 1024 * 1024)
        (newer.folder / STATE_FILE).write_text(replace(newer.job, warnings=("database_integrity",)).to_json(), encoding="utf-8")
        planted.append(newer)
    rules(monkeypatch, max_mb=1)
    world = short_volume(monkeypatch, data_dir, planted, short=1500)
    job, _folder = run_backup(data_dir=data_dir)
    assert world.asked and job.error_code == "backup_no_space", f"refused: {job}"
    assert all(item.archive.is_file() for item in planted), "each of them is still there"
    print_success(f"latest {the_latest}: nothing removed before the new one is there")


@pytest.mark.parametrize("run", ["pre-restore", "not-kept"])
def test_a_safety_backup_and_one_not_kept_never_make_room(data_dir, monkeypatch, across_disks, run):
    """(q) A restore's safety backup without room leaves the restore waiting, as it was; a backup not kept needs no room."""
    planted = three_kept(data_dir)
    rules(monkeypatch, max_days=30)
    world = short_volume(monkeypatch, data_dir, planted, short=1500)
    before = kept_folders(data_dir)
    job, _folder = run_backup(data_dir=data_dir, origin="pre-restore") if run == "pre-restore" else run_backup(data_dir=data_dir, keep=False)
    assert (job.status, len(world.asked)) == (("failed", 1) if run == "pre-restore" else ("done", 0)), f"{job}, {world.asked}"
    assert kept_folders(data_dir) == before, "nothing removed"
    print_success(f"{run}: nothing removed")


@pytest.mark.parametrize("origin", ["ui", "cli"])
def test_a_build_without_room_removes_no_kept_backup(data_dir, monkeypatch, origin):
    """(q) The work folder's disk lacks room while the archive is built, as it does first when that disk is also the data's:
    its weight is not known yet, so no old backup goes for it, from the app as from the command line."""
    planted = three_kept(data_dir)
    rules(monkeypatch, max_days=30)
    before = kept_folders(data_dir)

    def short(*args, **kwargs):
        raise jobs.BackupNoSpaceError(3000, 1500)

    monkeypatch.setattr(jobs, "build_archive", short)
    job, _folder = run_backup(data_dir=data_dir, origin=origin)
    assert (job.status, job.error_code) == ("failed", "backup_no_space"), f"{job}"
    assert kept_folders(data_dir) == before and len(before) == len(planted), "the two the rules would take are still there"
    print_success(f"{origin}: refused while built, nothing removed")


# =============================================================================
# (r) L8: a backup of a damaged database is not kept
# =============================================================================


def damaged_from_now_on(monkeypatch) -> None:
    """Every build from now on ends with the warning of a damaged database, its archive whole."""
    real = jobs.build_archive
    monkeypatch.setattr(jobs, "build_archive", lambda *args, **kwargs: replace(real(*args, **kwargs), warnings=("database_integrity",)))


@pytest.mark.parametrize("origin", ["ui", "cli"])
def test_a_backup_of_a_damaged_database_is_not_kept_but_can_be_downloaded_for_an_hour(data_dir, monkeypatch, origin):
    """(r) It never enters ``backups/``: the clean-up after it has nothing to weigh against the sound ones. Its id serves the
    archive until ``JOB_RETENTION`` after its end."""
    retention = retention_cases.retention_module()
    good, good_folder = run_backup(data_dir=data_dir)
    rules(monkeypatch, max_mb=1)
    damaged_from_now_on(monkeypatch)
    job = wait_until_finished(start_backup(origin=origin, data_dir=data_dir).job_id, data_dir) if origin == "ui" else run_backup(origin=origin, data_dir=data_dir)[0]
    assert (job.status, job.warnings) == ("done", ("database_integrity",)), f"done, with its warning: {job}"
    assert [item.job.job_id for item in retention.list_kept(data_dir)] == [good.job_id] and good_folder.is_dir(), "only the sound one is kept"
    path, name = job_archive(job.job_id, data_dir=data_dir)
    assert (path.parent, name) == (work_folder(data_dir, job.job_id), job.file_name) and file_digest(path) == (job.file_size, job.file_sha256), f"downloadable from the work folder, whole: {path}"
    assert remove_expired_jobs(data_dir, now=job.finished_at + JOB_RETENTION - timedelta(minutes=1)) == 0 and path.is_file(), "within its hour it stays"
    assert remove_expired_jobs(data_dir, now=job.finished_at + JOB_RETENTION + timedelta(seconds=1)) == 1 and not path.exists(), "then it goes"
    print_success(f"{origin}: not kept, an hour to download it")


def test_the_safety_backup_of_a_damaged_database_is_kept(data_dir, monkeypatch):
    """(r) No restore starts without one: a damaged instance must still be able to go back to a sound backup."""
    damaged_from_now_on(monkeypatch)
    job, folder = run_backup(origin="pre-restore", data_dir=data_dir)
    assert (job.status, job.warnings, folder) == ("done", ("database_integrity",), kept_folder(data_dir, job)), f"kept, warned: {job}, {folder}"
    assert (folder / job.file_name).is_file()
    print_success("pre-restore: kept")
