"""
Instance backup, the state files written durably (H-5, the D0 duplicates).

Under test: ``backend/app/services/platform/instance_backup/jobs.py`` (``_write_state``, the state of a backup run),
``restore_jobs.py`` (``_write_state``, the state of a restore check) and ``paths.py`` (``fsync_dir``).

A state file is written beside its target as ``.part`` and renamed over it, so a reader sees the old state or the new
one. The rename alone is not durable: after a power cut the file system may keep the rename and lose the data, and the
next start reads an empty or half state. The restore's own state (``apply.py``) already does it in full; these two
writers did not.

(a) Each writer fsyncs the partial file before ``os.replace`` puts it in place, then fsyncs the folder that holds it,
    so the rename survives too. The order is read from spies on ``os.fsync`` and ``os.replace``, which call through:
    the state on disk is the one written.
(b) ``fsync_dir`` fsyncs the folder and closes what it opened; where the file system refuses to (an ``OSError``),
    nothing is raised: a folder that cannot be synced never stops a write.

PURE: every folder under tmp_path; no lane DB, no server, no network.
"""

from __future__ import annotations

import json
import os
import stat
from datetime import UTC, datetime
from pathlib import Path

import pytest

from backend.app.services.platform.instance_backup import jobs, paths, restore_jobs
from backend.app.services.platform.instance_backup.paths import STATE_FILE, check_state_path, checks_dir, ensure_private_dir
from backend.app.services.platform.instance_backup.staging import new_stage_id
from backend.test_scripts.test_utils import print_section, print_success

JOB_ID = "0" * 32


@pytest.fixture
def calls(monkeypatch) -> list[tuple[str, str]]:
    """The fsyncs (of a file or of a folder) and the renames, in order; both still done."""
    recorded: list[tuple[str, str]] = []
    real_fsync, real_replace = os.fsync, os.replace

    def fsync(fd: int) -> None:
        recorded.append(("fsync", "folder" if stat.S_ISDIR(os.fstat(fd).st_mode) else "file"))
        real_fsync(fd)

    def replace(src, dst, *args, **kwargs) -> None:
        recorded.append(("replace", Path(dst).name))
        real_replace(src, dst, *args, **kwargs)

    monkeypatch.setattr(os, "fsync", fsync)
    monkeypatch.setattr(os, "replace", replace)
    return recorded


def test_a_backup_job_state_is_synced_before_and_after_its_rename(tmp_path, calls):
    """(a) ``jobs._write_state``: file fsync, rename, folder fsync. Red before H-5: only the rename."""
    print_section("H-5: a backup job's state written durably")
    folder = tmp_path / "job"
    folder.mkdir()
    job = jobs.BackupJob(job_id=JOB_ID, origin="ui", status="running", phase=None, done_bytes=0, total_bytes=0, created_at=datetime(2026, 1, 2, tzinfo=UTC))

    jobs._write_state(folder, job)

    assert calls == [("fsync", "file"), ("replace", STATE_FILE), ("fsync", "folder")], f"the file synced, renamed, then its folder: {calls}"
    assert jobs.BackupJob.from_json((folder / STATE_FILE).read_text("utf-8")) == job, "the state on disk is the one written"
    assert not (folder / (STATE_FILE + ".part")).exists(), "no partial file left"
    print_success("backup job state: fsync file → replace → fsync folder")


def test_a_restore_check_state_is_synced_before_and_after_its_rename(tmp_path, calls):
    """(a) ``restore_jobs._write_state``: file fsync, rename, folder fsync. Red before H-5: only the rename."""
    print_section("H-5: a restore check's state written durably")
    root = tmp_path / "instance"
    root.mkdir()
    ensure_private_dir(checks_dir(root), root)
    check = restore_jobs.RestoreCheck(stage_id=new_stage_id(), upload_id=new_stage_id(), status="running", phase=None, done_bytes=0, total_bytes=0, created_at=datetime(2026, 1, 2, tzinfo=UTC))
    target = check_state_path(root, check.stage_id)

    restore_jobs._write_state(root, check)

    assert calls == [("fsync", "file"), ("replace", target.name), ("fsync", "folder")], f"the file synced, renamed, then its folder: {calls}"
    assert json.loads(target.read_text("utf-8"))["stage_id"] == check.stage_id, "the state on disk is the one written"
    print_success("restore check state: fsync file → replace → fsync folder")


def test_fsync_dir_syncs_the_folder_and_never_raises(tmp_path, monkeypatch, calls):
    """(b) ``paths.fsync_dir``: one folder fsync, its descriptor closed; a refusal of the file system is swallowed."""
    print_section("H-5: fsync_dir")
    opened: list[int] = []
    real_open, real_close = os.open, os.close
    monkeypatch.setattr(os, "open", lambda *a, **k: opened.append(fd := real_open(*a, **k)) or fd)
    closed: list[int] = []
    monkeypatch.setattr(os, "close", lambda fd: (closed.append(fd), real_close(fd))[1])

    paths.fsync_dir(tmp_path)
    assert calls == [("fsync", "folder")], f"one fsync, of the folder: {calls}"
    assert opened == closed, f"every descriptor it opened is closed: opened {opened}, closed {closed}"

    def refuse(_fd: int) -> None:
        raise OSError(22, "Invalid argument")

    monkeypatch.setattr(os, "fsync", refuse)
    paths.fsync_dir(tmp_path)  # raises nothing
    paths.fsync_dir(tmp_path / "absent")  # nor for a folder that is not there
    assert opened == closed, "closed after a refused fsync too"
    print_success("fsync_dir: the folder synced, descriptors closed, a refusal swallowed")
