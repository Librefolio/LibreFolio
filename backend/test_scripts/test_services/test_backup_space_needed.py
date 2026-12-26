"""
The room the jobs stopped for want of space still need, per disk (lot CLD-3d): ``instance_backup/space_needed.py``, what
``panel/status`` gives the hosting panel as ``space_needed``. Selector: ``services backup-space-needed``.

(a) Nothing recorded: ``read`` is None, and no file is created by a clear.
(b) A need per disk: the largest of each disk, never the sum; ``measured_at`` the latest. ``clear`` removes only the
    disks it names; the file goes with the last need.
(c) What a disk lacks now is what it lacked less the room it gained since it was recorded: a disk grown reads less,
    then None once it has the room; a disk the data filled reads more.
(d) The work folder on the volume's own file system: its needs are the volume's.
(e) A need not measured (the disk filled while a job wrote) is at least the disk's reserve.
(f) A need of a check holds while its check exists; a need of a restore while the restore waits ``no_space``.
(g) A file of the needs that cannot be read: ``read`` is None, nothing raised; the next record writes over it.
(h) A backup: a refusal of its space check records its disk's need, once its work files are gone; a disk full while
    it writes records the reserve and clears nothing; a backup that succeeds clears the needs of the disks it used (a
    backup not kept never the volume's); a safety backup (``pre-restore``) is the restore's kind.
(i) A check of an archive: ``no_space`` measured before writing gives ``missing_bytes`` in the check's state and records
    the work folder's need; without a measure ``missing_bytes`` is None and the reserve is recorded; a check that ends
    done clears the needs of the checks.
"""

from __future__ import annotations

import errno
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.app.services.platform import storage_usage
from backend.app.services.platform.instance_backup import apply, jobs, restore_jobs, space_needed
from backend.app.services.platform.instance_backup.archive import BackupNoSpaceError
from backend.app.services.platform.instance_backup.paths import check_state_path, ensure_private_dir, jobs_dir, upload_path
from backend.app.services.platform.instance_backup.staging import StagingError, new_stage_id
from backend.app.services.platform.storage_limit import disk_reserve_bytes
from backend.test_scripts.test_services import test_backup_jobs as jobs_cases
from backend.test_scripts.test_services import test_backup_leftovers as checks_cases
from backend.test_scripts.test_utils import print_success

# The data directory of the backup jobs' cases, and their autouse guards.
data_dir = jobs_cases.data_dir
across_disks = jobs_cases.across_disks
app_version = jobs_cases.app_version
no_lane_data_dir = jobs_cases.no_lane_data_dir
no_lane_cleanup_policy = jobs_cases.no_lane_cleanup_policy

T0 = datetime(2026, 12, 22, 9, 0, tzinfo=UTC)
MB = 1024 * 1024


class Disks:
    """The free space of each disk as ``space_needed`` reads it, set by the test."""

    def __init__(self) -> None:
        self.free = {"volume": 100 * MB, "work_dir": 100 * MB}

    def __call__(self, data_dir: Path, disk: str) -> int:
        return self.free[disk]


@pytest.fixture
def disks(monkeypatch) -> Disks:
    """Two disks apart, their free space set by the test."""
    free = Disks()
    monkeypatch.setattr(space_needed, "_free", free)
    monkeypatch.setattr(space_needed, "_same_disk", lambda data_dir: False)
    return free


@pytest.fixture
def root(tmp_path) -> Path:
    return checks_cases.data_root(tmp_path)


def a_check(root: Path) -> str:
    """The state of a check, so that a need of a check holds."""
    stage_id = new_stage_id()
    path = check_state_path(root, stage_id)
    ensure_private_dir(path.parent, root)
    path.write_text("{}")
    return stage_id


# =============================================================================
# (a)–(g) The needs
# =============================================================================


def test_nothing_recorded_reads_none_and_a_clear_creates_nothing(root, disks):
    """(a)"""
    assert space_needed.read(root) is None, "no need recorded: None"
    space_needed.clear(root, "backup")
    assert not space_needed.needs_path(root).exists() and not jobs_dir(root).exists(), "a clear of nothing writes nothing"
    print_success("nothing recorded: None, nothing written")


def test_the_largest_need_of_each_disk_and_the_latest_measure(root, disks):
    """(b)"""
    stage_id = a_check(root)
    space_needed.record(root, "backup", "work_dir", 30 * MB, now=T0)
    space_needed.record(root, "restore_check", "work_dir", 50 * MB, job_id=stage_id, now=T0 + timedelta(minutes=1))
    space_needed.record(root, "backup", "volume", 7 * MB, now=T0 + timedelta(minutes=2))
    need = space_needed.read(root)
    assert need == space_needed.SpaceNeeded(volume_bytes=7 * MB, work_dir_bytes=50 * MB, measured_at=T0 + timedelta(minutes=2)), f"the largest per disk, never the sum: {need}"
    space_needed.clear(root, "backup", ("work_dir",))
    assert space_needed.read(root) == space_needed.SpaceNeeded(7 * MB, 50 * MB, T0 + timedelta(minutes=2)), "the backup's work folder need goes, its volume need stays"
    space_needed.clear(root, "backup")
    space_needed.clear(root, "restore_check")
    assert space_needed.read(root) is None and not space_needed.needs_path(root).exists(), "the file goes with the last need"
    print_success("largest per disk; a clear removes the disks it names")


def test_a_disk_grown_needs_less_and_one_filled_since_never_more(root, disks):
    """(c)"""
    space_needed.record(root, "backup", "volume", 10 * MB, now=T0)
    disks.free["volume"] += 4 * MB
    assert space_needed.read(root).volume_bytes == 6 * MB, "4 MB gained since: 6 MB still missing"
    disks.free["volume"] += 6 * MB
    assert space_needed.read(root) is None, "the room is there: nothing is missing any more"
    disks.free["volume"] -= 13 * MB
    assert space_needed.read(root).volume_bytes == 10 * MB, "a disk with less room than when measured: what it lacked, never more"
    print_success("recomputed against the free space of now")


def test_the_work_folder_on_the_volume_is_the_volume(root, monkeypatch, tmp_path):
    """(d) The real file systems: the work folder of the test lies on the volume of ``tmp_path`` here. Its free space stands
    still: other programs write and free the real one between the record and the read."""
    monkeypatch.setattr(space_needed, "_free", lambda data_dir, disk: 100 * MB)
    monkeypatch.setenv("LIBREFOLIO_WORK_DIR", str(tmp_path / "work"))
    space_needed.record(root, "backup", "work_dir", 5 * MB)
    recorded = json.loads(space_needed.needs_path(root).read_text())
    assert set(recorded["backup"]) == {"volume"}, f"the work folder shares the volume's disk: its need is the volume's: {recorded}"
    need = space_needed.read(root)
    assert need is not None and (need.volume_bytes, need.work_dir_bytes) == (5 * MB, 0), f"{need}"
    print_success("one file system: the volume")


def test_a_need_not_measured_is_at_least_the_reserve(root, disks):
    """(e)"""
    space_needed.record(root, "backup", "work_dir", None, now=T0)
    assert space_needed.read(root).work_dir_bytes == disk_reserve_bytes(), "a disk full while writing: the reserve at least"
    print_success("not measured: the reserve")


def test_a_need_of_a_check_holds_while_the_check_exists(root, disks):
    """(f)"""
    stage_id = a_check(root)
    space_needed.record(root, "restore_check", "work_dir", 8 * MB, job_id=stage_id, now=T0)
    assert space_needed.read(root).work_dir_bytes == 8 * MB, "the check exists: its need holds"
    check_state_path(root, stage_id).unlink()
    assert space_needed.read(root) is None, "the check is gone (expired or removed): so is its need"
    print_success("a check's need lives with the check")


@pytest.mark.parametrize(("state", "holds"), [(SimpleNamespace(status="pending", waiting="no_space"), True), (SimpleNamespace(status="pending", waiting=None), False), (SimpleNamespace(status="committed", waiting=None), False), (None, False)])
def test_a_need_of_a_restore_holds_while_it_waits_for_room(root, disks, monkeypatch, state, holds):
    """(f)"""
    monkeypatch.setattr(apply, "read_restore", lambda data_dir: state)
    space_needed.record(root, "restore_apply", "volume", 9 * MB, now=T0)
    need = space_needed.read(root)
    assert (need is not None) == holds, f"{state}: {need}"
    print_success(f"{state}: holds {holds}")


@pytest.mark.parametrize("content", [b"not json", b"[1, 2]", b'{"backup": {"volume": {"missing_bytes": "10", "free_bytes": 0, "measured_at": "x"}}}', b"\xff\xfe"])
def test_a_file_of_the_needs_that_cannot_be_read_is_none_and_written_over(root, disks, content):
    """(g)"""
    ensure_private_dir(jobs_dir(root), root)
    space_needed.needs_path(root).write_bytes(content)
    assert space_needed.read(root) is None, "nothing readable: None, never an error"
    space_needed.record(root, "backup", "volume", 3 * MB, now=T0)
    assert space_needed.read(root).volume_bytes == 3 * MB, "the next record writes a whole file"
    print_success(f"{content[:12]!r}: None, then written over")


# =============================================================================
# (h) The backup
# =============================================================================


def test_a_backup_refused_by_its_space_check_records_the_work_folders_need(data_dir, disks, monkeypatch):
    """(h)"""

    def short(*args, **kwargs):
        raise BackupNoSpaceError(70 * MB, 20 * MB)

    monkeypatch.setattr(jobs, "build_archive", short)
    job, _folder = jobs.run_backup(data_dir=data_dir)
    assert job.error_code == "backup_no_space", f"{job}"
    need = space_needed.read(data_dir)
    assert need is not None and (need.volume_bytes, need.work_dir_bytes) == (0, 50 * MB), f"70 MB needed, 20 MB free: 50 MB on the work folder: {need}"
    print_success("refused: the work folder lacks 50 MB")


def test_a_backup_stopped_by_a_disk_others_filled_records_the_reserve(data_dir, disks, monkeypatch):
    """(h) L6: the disk had the room of the estimate when the build started, and something else took it: what it lacks is
    not known, and never «nothing»."""

    def filled(*args, **kwargs):
        raise BackupNoSpaceError(20 * MB, 70 * MB)

    monkeypatch.setattr(jobs, "build_archive", filled)
    job, _folder = jobs.run_backup(data_dir=data_dir)
    assert job.error_code == "backup_no_space", f"{job}"
    need = space_needed.read(data_dir)
    assert need is not None and (need.volume_bytes, need.work_dir_bytes) == (0, disk_reserve_bytes()), f"the reserve on the work folder: {need}"
    print_success("filled by others: the reserve")


@pytest.mark.parametrize("origin", ["ui", "cli"])
def test_a_weighed_archive_the_volume_cannot_take_records_its_real_size_and_never_reaches_it(data_dir, disks, across_disks, monkeypatch, origin):
    """(h) What whoever grows the disk leans on: the archive is built and weighed in the work folder and reaches the data
    directory only once it fits, so a refusal adds nothing to it; and the need is its real size plus the reserve, less what
    is free, never the estimate."""
    answered = jobs_cases.volume_free(monkeypatch, data_dir, past_the_reserve=-1500)
    placed: list[Path] = []
    monkeypatch.setattr(jobs, "move_durably", lambda source, target: placed.append(target))
    before = storage_usage.measure_storage(data_dir).data_bytes
    job, _folder = jobs.run_backup(origin=origin, data_dir=data_dir)
    assert (job.error_code, len(answered), placed) == ("backup_no_space", 1, []), f"weighed once, then refused, never moved: {job}"
    need = space_needed.read(data_dir)
    assert need is not None and (need.volume_bytes, need.work_dir_bytes) == (1500, 0), f"the real size + 64 MiB − free: {need}"
    assert not [path for path in data_dir.rglob("*") if ".zip" in path.name], "no archive, whole or in part, in the data directory"
    assert storage_usage.measure_storage(data_dir).data_bytes - before < 16 * 1024, "the record of the job and nothing else"
    print_success(f"{origin}: 1500 bytes short, recorded as measured; the data directory took nothing")


def test_a_backup_whose_disk_fills_while_writing_records_the_reserve_and_clears_nothing(data_dir, disks, monkeypatch):
    """(h)"""
    space_needed.record(data_dir, "backup", "volume", 6 * MB, now=T0)

    def full(*args, **kwargs):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(jobs, "build_archive", full)
    job, _folder = jobs.run_backup(data_dir=data_dir)
    assert job.error_code == "backup_no_space", f"{job}"
    need = space_needed.read(data_dir)
    assert need is not None and (need.volume_bytes, need.work_dir_bytes) == (6 * MB, disk_reserve_bytes()), f"the reserve on the work folder, the volume's need kept: {need}"
    print_success("full while writing: the reserve, nothing cleared")


@pytest.mark.parametrize(("keep", "left"), [(True, None), (False, (6 * MB, 0))])
def test_a_backup_that_succeeds_clears_the_needs_of_the_disks_it_used(data_dir, disks, keep, left):
    """(h) A backup not kept never reaches the volume: the volume's need stays."""
    space_needed.record(data_dir, "backup", "volume", 6 * MB, now=T0)
    space_needed.record(data_dir, "backup", "work_dir", 4 * MB, now=T0)
    job, _folder = jobs.run_backup(data_dir=data_dir, keep=keep)
    assert job.status == "done", f"{job}"
    need = space_needed.read(data_dir)
    assert (None if need is None else (need.volume_bytes, need.work_dir_bytes)) == left, f"keep={keep}: {need}"
    print_success(f"keep={keep}: {left}")


def test_a_safety_backup_records_the_restores_need(data_dir, disks, monkeypatch):
    """(h)"""
    monkeypatch.setattr(apply, "read_restore", lambda data_dir: SimpleNamespace(status="pending", waiting="no_space"))

    def short(*args, **kwargs):
        raise BackupNoSpaceError(30 * MB, 10 * MB)

    monkeypatch.setattr(jobs, "build_archive", short)
    jobs.run_backup(origin="pre-restore", data_dir=data_dir, keep=True, clean_up=False)
    recorded = json.loads(space_needed.needs_path(data_dir).read_text())
    assert set(recorded) == {"restore_apply"}, f"the safety backup's need is the restore's: {recorded}"
    assert space_needed.read(data_dir).work_dir_bytes == 20 * MB
    print_success("pre-restore: restore_apply")


# =============================================================================
# (i) The check of an archive
# =============================================================================


def checked(root: Path, monkeypatch, outcome) -> restore_jobs.RestoreCheck:
    """A check of an upload run at once, ``stage_archive`` answering ``outcome`` (an exception is raised); its end."""
    checks_cases.restore_folders(root)
    upload_id = new_stage_id()
    upload_path(root, upload_id).write_bytes(b"PK an archive")
    threads = checks_cases.InlineThreads()
    monkeypatch.setattr(restore_jobs, "threading", threads)

    def stage(*args, **kwargs):
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    monkeypatch.setattr(restore_jobs, "stage_archive", stage)
    first = restore_jobs.start_check(upload_id, data_dir=root)
    assert threads.raised == [], f"{threads.raised}"
    return restore_jobs.read_check(first.stage_id, data_dir=root)


def test_a_check_without_room_says_what_it_lacks_and_records_it(root, disks, monkeypatch):
    """(i)"""
    ended = checked(root, monkeypatch, StagingError("no_space", "Not enough free space", missing_bytes=12 * MB))
    assert (ended.status, ended.error_code, ended.missing_bytes) == ("failed", "no_space", 12 * MB), f"{ended}"
    assert space_needed.read(root).work_dir_bytes == 12 * MB
    print_success("no_space: 12 MB missing, recorded")


def test_a_check_whose_disk_fills_while_writing_has_no_figure_and_records_the_reserve(root, disks, monkeypatch):
    """(i)"""
    ended = checked(root, monkeypatch, StagingError("no_space", "Not enough free space"))
    assert (ended.error_code, ended.missing_bytes) == ("no_space", None), f"{ended}"
    assert space_needed.read(root).work_dir_bytes == disk_reserve_bytes()
    print_success("no_space unmeasured: None, the reserve recorded")


def test_a_check_failing_for_another_reason_has_no_figure(root, disks, monkeypatch):
    """(i)"""
    ended = checked(root, monkeypatch, StagingError("archive_damaged", "damaged"))
    assert (ended.error_code, ended.missing_bytes) == ("archive_damaged", None), f"{ended}"
    assert space_needed.read(root) is None
    print_success("archive_damaged: no figure, nothing recorded")


def test_a_check_that_ends_done_clears_the_needs_of_the_checks(root, disks, monkeypatch):
    """(i)"""
    stage_id = a_check(root)
    space_needed.record(root, "restore_check", "work_dir", 5 * MB, job_id=stage_id, now=T0)
    ended = checked(root, monkeypatch, SimpleNamespace(blockers=[], storage_disk_missing_bytes=0))
    assert ended.status == "done", f"{ended}"
    assert space_needed.read(root) is None, "a check done: no need of a check is left"
    print_success("done: cleared")


def test_a_check_the_room_of_the_volume_refuses_records_the_volumes_need(root, disks, monkeypatch):
    """(i) The report's ``storage_limit`` with ``storage_disk_missing_bytes``: the volume lacks that much; with the plan's
    limit alone (0 missing on the disk) nothing is recorded."""
    monkeypatch.setattr(restore_jobs, "drop_copy", lambda data_dir, stage_id: None)
    ended = checked(root, monkeypatch, SimpleNamespace(blockers=["storage_limit"], storage_disk_missing_bytes=3 * MB))
    assert (ended.status, ended.missing_bytes) == ("done", None), f"{ended}"
    need = space_needed.read(root)
    assert need is not None and (need.volume_bytes, need.work_dir_bytes) == (3 * MB, 0), f"{need}"
    space_needed.clear(root, "restore_check")
    checked(root, monkeypatch, SimpleNamespace(blockers=["storage_limit"], storage_disk_missing_bytes=0))
    assert space_needed.read(root) is None, "the plan's limit alone is no need of a disk"
    print_success("storage_limit of the disk: the volume's need; of the limit alone: none")
