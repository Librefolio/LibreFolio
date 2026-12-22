"""
Instance backup, the state files written durably (H-5, the D0 duplicates).

Under test: ``backend/app/services/platform/instance_backup/jobs.py`` (``_write_state``, the state of a backup run),
``restore_jobs.py`` (``_write_state``, the state of a restore check), ``outcome.py`` (the restore's outcome ticket) and
``backend/app/utils/runtime/durable_files.py`` (``fsync_dir``, ``write_private_atomic``: the one implementation of each,
D0-bis H2-1).

A state file is written beside its target as ``.part`` and renamed over it, so a reader sees the old state or the new
one. The rename alone is not durable: after a power cut the file system may keep the rename and lose the data, and the
next start reads an empty or half state. The restore's own state (``apply.py``) already does it in full; these two
writers did not.

(a) Each writer fsyncs the partial file before ``os.replace`` puts it in place, then fsyncs the folder that holds it,
    so the rename survives too. The order is read from spies on ``os.fsync`` and ``os.replace``, which call through:
    the state on disk is the one written.
(b) ``fsync_dir`` fsyncs the folder and closes what it opened; where the file system refuses to (an ``OSError``),
    nothing is raised: a folder that cannot be synced never stops a write.
(c) ``write_private_atomic`` writes through ``.part``, readable by its owner only even over a file that was not, synced
    before and after its rename; the backup modules and the instance key keep no folder sync of their own.
(d) CLD-3b, ``move_durably(source, target)``: on one file system a rename, then the folder synced. Across two
    (``os.rename`` refused with ``EXDEV``, here by a stand-in) a copy to ``<target>.part``, readable by its owner only
    even from a source that was ``0644``, synced, renamed over ``target``, the folder synced, then the source removed;
    a copy that fails (``ENOSPC`` half way) leaves no ``.part``, the source whole, and the ``OSError`` reaches the
    caller; a ``.part`` already there, a file or a link, is never written through nor over. Any other error of the
    rename reaches the caller, nothing copied.

PURE: every folder under tmp_path; no lane DB, no server, no network.
"""

from __future__ import annotations

import errno
import json
import os
import shutil
import stat
from datetime import UTC, datetime
from pathlib import Path

import pytest

from backend.app.services.platform import instance_key
from backend.app.services.platform.instance_backup import apply, archive, envelope, jobs, outcome, restore_jobs
from backend.app.services.platform.instance_backup.paths import STATE_FILE, check_state_path, checks_dir, ensure_private_dir
from backend.app.services.platform.instance_backup.staging import new_stage_id
from backend.app.utils.runtime import durable_files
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
    """(b) ``durable_files.fsync_dir``: one folder fsync, its descriptor closed; a refusal of the file system is swallowed."""
    print_section("H-5: fsync_dir")
    opened: list[int] = []
    real_open, real_close = os.open, os.close
    monkeypatch.setattr(os, "open", lambda *a, **k: opened.append(fd := real_open(*a, **k)) or fd)
    closed: list[int] = []
    monkeypatch.setattr(os, "close", lambda fd: (closed.append(fd), real_close(fd))[1])

    durable_files.fsync_dir(tmp_path)
    assert calls == [("fsync", "folder")], f"one fsync, of the folder: {calls}"
    assert opened == closed, f"every descriptor it opened is closed: opened {opened}, closed {closed}"

    def refuse(_fd: int) -> None:
        raise OSError(22, "Invalid argument")

    monkeypatch.setattr(os, "fsync", refuse)
    durable_files.fsync_dir(tmp_path)  # raises nothing
    durable_files.fsync_dir(tmp_path / "absent")  # nor for a folder that is not there
    assert opened == closed, "closed after a refused fsync too"
    print_success("fsync_dir: the folder synced, descriptors closed, a refusal swallowed")


def test_write_private_atomic_writes_through_part_owner_only_and_synced(tmp_path, calls):
    """(c) The text written whole, ``0600`` even over a file that was ``0644``, synced before and after its rename."""
    print_section("H2-1: write_private_atomic")
    target = tmp_path / "state.json"
    target.write_text("old", encoding="utf-8")
    target.chmod(0o644)

    durable_files.write_private_atomic(target, '{"status": "new"}\n')

    assert calls == [("fsync", "file"), ("replace", target.name), ("fsync", "folder")], f"the file synced, renamed, then its folder: {calls}"
    assert target.read_text("utf-8") == '{"status": "new"}\n', "the text on disk is the one written"
    assert stat.S_IMODE(target.stat().st_mode) == 0o600, "readable by its owner only, even over a file that was not"
    assert not (tmp_path / "state.json.part").exists(), "no partial file left"
    print_success("write_private_atomic: .part, 0600, fsync file → replace → fsync folder")


def test_the_restore_outcome_ticket_is_written_by_the_common_writer(tmp_path, calls):
    """(c) ``outcome.issue_ticket``: the same order as every state file."""
    print_section("H2-1: the outcome ticket written durably")
    root = tmp_path / "instance"
    root.mkdir()
    from backend.app.services.platform.instance_backup.paths import restore_dir  # noqa: PLC0415 — beside its only use

    ensure_private_dir(restore_dir(root), root)
    outcome.issue_ticket("0" * 32, data_dir=root, now=datetime(2026, 1, 2, tzinfo=UTC))
    assert calls == [("fsync", "file"), ("replace", outcome.outcome_ticket_path(root).name), ("fsync", "folder")], f"the file synced, renamed, then its folder: {calls}"
    assert stat.S_IMODE(outcome.outcome_ticket_path(root).stat().st_mode) == 0o600
    print_success("outcome ticket: fsync file → replace → fsync folder")


def test_the_restore_state_is_written_by_the_common_writer_with_the_same_text(tmp_path, calls, monkeypatch):
    """(c) ``apply._write_state``: through ``write_private_atomic``, the state as indented JSON and a newline (the text it
    always wrote), ``0600``, synced before and after its rename."""
    print_section("H2-1: the restore state written durably")
    root = tmp_path / "instance"
    root.mkdir()
    from backend.app.services.platform.instance_backup.paths import restore_dir, restore_state_path  # noqa: PLC0415 — beside its only use

    ensure_private_dir(restore_dir(root), root)
    now = datetime(2026, 1, 2, tzinfo=UTC)
    state = apply.RestoreState(status="pending", stage_id=new_stage_id(), data_dir=str(root), confirmed_at=now, confirmed_by="cli", confirmed_via="cli", backup_created_at=now, backup_app_version="v0.0.0-d0bis", action="same")
    written: list[Path] = []
    real_writer = durable_files.write_private_atomic

    def spy(target: Path, text: str) -> None:
        written.append(target)
        real_writer(target, text)

    monkeypatch.setattr(apply, "write_private_atomic", spy, raising=False)
    apply._write_state(root, state)

    target = restore_state_path(root)
    assert written == [target], f"written by the common writer: {written}"
    assert target.read_text("utf-8") == state.model_dump_json(indent=2) + "\n", "the same text as before"
    assert calls == [("fsync", "file"), ("replace", target.name), ("fsync", "folder")], f"the file synced, renamed, then its folder: {calls}"
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    print_success("restore state: write_private_atomic, same text, fsync file → replace → fsync folder")


@pytest.mark.parametrize(
    ("module", "name"),
    [(outcome, "_fsync_dir"), (archive, "_fsync"), (envelope, "_sync_folder"), (instance_key, "_sync_directory"), (apply, "_fsync_dir"), (apply, "_PARTIAL_SUFFIX")],
    ids=["outcome", "archive", "envelope", "instance-key", "apply", "apply-part-suffix"],
)
def test_no_module_keeps_a_folder_sync_of_its_own(module, name):
    """(c) One folder sync: ``durable_files.fsync_dir``. A copy of it, under any name, is a second place to fix."""
    assert not hasattr(module, name), f"{module.__name__}.{name}: call durable_files.fsync_dir"


# =============================================================================
# (d) CLD-3b: move_durably
# =============================================================================

#: Bytes of a moved file: more than one chunk of the copy is not needed, its exact content is.
MOVED = b"LibreFolio CLD-3b: an archive moved from the work folder to the volume.\n" * 64


@pytest.fixture
def source_file(tmp_path) -> Path:
    """A file in a work folder, ``0644`` (so that a copy's ``0600`` is its own, never the source's)."""
    work = tmp_path / "work"
    work.mkdir()
    source = work / "archive.zip"
    source.write_bytes(MOVED)
    source.chmod(0o644)
    return source


@pytest.fixture
def volume(tmp_path) -> Path:
    folder = tmp_path / "volume"
    folder.mkdir()
    return folder


def across_disks(monkeypatch) -> list[tuple[str, str]]:
    """``os.rename`` refused with ``EXDEV``, as between two file systems: the renames asked, as names."""
    asked: list[tuple[str, str]] = []

    def rename(source, target, *args, **kwargs):
        asked.append((Path(source).name, Path(target).name))
        raise OSError(errno.EXDEV, os.strerror(errno.EXDEV))

    monkeypatch.setattr(os, "rename", rename)
    return asked


def test_move_durably_on_one_file_system_renames_and_syncs_the_folder(source_file, volume, calls):
    """(d) One file system: the file renamed (its inode, its mode kept), the folder synced; nothing copied."""
    print_section("CLD-3b: move_durably on one file system")
    inode = source_file.stat().st_ino
    target = volume / "archive.zip"
    durable_files.move_durably(source_file, target)
    assert calls == [("fsync", "folder")], f"a rename, then the folder synced; no copy synced, no replace: {calls}"
    assert (target.read_bytes(), target.stat().st_ino) == (MOVED, inode), "the same file, renamed"
    assert not source_file.exists() and not (volume / "archive.zip.part").exists(), "the source gone, no partial file"
    print_success("rename, fsync folder")


def test_move_durably_across_file_systems_copies_owner_only_synced_then_removes_the_source(source_file, volume, monkeypatch, calls):
    """(d) ``EXDEV``: copied to ``.part`` (0600), the copy synced, renamed over the target, the folder synced, the source
    removed; the target holds the source's exact bytes."""
    print_section("CLD-3b: move_durably across file systems")
    asked = across_disks(monkeypatch)
    target = volume / "archive.zip"
    durable_files.move_durably(source_file, target)
    assert asked == [("archive.zip", "archive.zip")], f"barrier: the rename was tried first, and refused: {asked}"
    assert calls == [("fsync", "file"), ("replace", target.name), ("fsync", "folder")], f"the copy synced, renamed over the target, then its folder: {calls}"
    assert target.read_bytes() == MOVED, "the copy is whole"
    assert stat.S_IMODE(target.stat().st_mode) == 0o600, f"readable by its owner only, though the source was 0644: {oct(stat.S_IMODE(target.stat().st_mode))}"
    assert not source_file.exists(), "the source is removed once the copy is in place"
    assert sorted(path.name for path in volume.iterdir()) == ["archive.zip"], f"no partial file left: {sorted(path.name for path in volume.iterdir())}"
    print_success("EXDEV: .part 0600, fsync, replace, fsync folder, source removed")


def test_a_copy_across_file_systems_that_fills_the_disk_leaves_no_part_and_the_source_whole(source_file, volume, monkeypatch):
    """(d) ``ENOSPC`` half way through the copy (some bytes already written): the ``OSError`` reaches the caller, no
    ``.part`` and no target are left, the source is whole where it was."""
    across_disks(monkeypatch)
    started: list[int] = []

    def copy_until_full(origin, handle, *args, **kwargs):
        handle.write(origin.read(100))
        handle.flush()
        started.append(os.fstat(handle.fileno()).st_size)
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

    monkeypatch.setattr(shutil, "copyfileobj", copy_until_full)
    target = volume / "archive.zip"
    with pytest.raises(OSError) as raised:
        durable_files.move_durably(source_file, target)
    assert raised.value.errno == errno.ENOSPC, f"the disk's error reaches the caller: {raised.value!r}"
    assert started == [100], f"barrier: the copy had written part of the file when the disk filled: {started}"
    assert list(volume.iterdir()) == [], f"no .part, no target: {sorted(path.name for path in volume.iterdir())}"
    assert source_file.read_bytes() == MOVED, "the source is whole, where it was"


@pytest.mark.parametrize("planted", ["file", "link"])
def test_a_copy_across_file_systems_never_writes_through_nor_over_a_part_already_there(source_file, volume, tmp_path, monkeypatch, planted):
    """(d) A ``<target>.part`` already there (a file, or a link to a file elsewhere) is never written over nor through:
    the ``OSError`` reaches the caller, what it is or leads to is unchanged, the source is whole."""
    if planted == "link" and os.name == "nt":
        pytest.skip("symbolic links need a privilege on Windows")
    across_disks(monkeypatch)
    target = volume / "archive.zip"
    part = volume / "archive.zip.part"
    elsewhere = tmp_path / "elsewhere.bin"
    elsewhere.write_bytes(b"not to be written")
    if planted == "file":
        part.write_bytes(b"someone's file")
    else:
        part.symlink_to(elsewhere)
    with pytest.raises(OSError):
        durable_files.move_durably(source_file, target)
    assert elsewhere.read_bytes() == b"not to be written", "nothing written through a link"
    if planted == "file":
        assert part.read_bytes() == b"someone's file", "nor over the file there"
    else:
        assert part.is_symlink(), "the link stays"
    assert not target.exists() and source_file.read_bytes() == MOVED, "no target, the source whole"


def test_a_rename_that_fails_for_another_reason_reaches_the_caller_without_a_copy(source_file, volume, monkeypatch):
    """(d) Only ``EXDEV`` turns into a copy: ``EACCES`` reaches the caller, nothing written, the source where it was."""

    def refused(source, target, *args, **kwargs):
        raise OSError(errno.EACCES, os.strerror(errno.EACCES))

    monkeypatch.setattr(os, "rename", refused)
    with pytest.raises(OSError) as raised:
        durable_files.move_durably(source_file, volume / "archive.zip")
    assert raised.value.errno == errno.EACCES
    assert list(volume.iterdir()) == [] and source_file.read_bytes() == MOVED, "nothing copied, the source whole"
