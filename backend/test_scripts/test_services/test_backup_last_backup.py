"""
When the last sound backup was completed, and since when it is counted (the source of the backup reminder):
``instance_backup/last_backup.py``, written by ``jobs._run`` and by the startup step ``last-backup``. Selector:
``services backup-last-backup``.

(a) A backup that ends done records the date of its end, whatever becomes of its archive: from the app and from the hosting
    panel (``start_backup``), from the command line, with ``--output`` too (``backup create``: its job is deleted at once).
(b) What is not a sound backup to rely on leaves the file as it was: a run that fails or dies with its process, the safety
    backup of a restore, a backup whose database failed its integrity check (``database_integrity``). Any other warning
    does not make a backup damaged.
(c) The date survives the job (deleted, expired), the kept backup (deleted, removed by the clean-up) and the start's
    sweep, none of which touches the file; the file is no kept backup. It is readable by its owner only, no ``.part`` left.
(d) The file is not in the archive, and a restore on the same machine does not take the date back.
(e) The start: the first one that finds no file writes now as the start of the count, kept backups or not; a file that is
    there stays as it is, one that cannot be read too, which the log says; a write that fails never stops the start. The
    step runs on an instance that serves no data too. The command line writes no start of its own.
(f) Reading: no file, or one that cannot be read, is ``None``, and nothing is created. The next sound backup writes it again.
(g) A write that fails changes nothing in the backup's outcome, and is logged.
(h) The date is there from the moment the job can be read as done: a page that reads it again then never finds the old one.
    When the job's end cannot be written the backup reads as failed, and the date goes back to what it was.

Pure: every data directory is under ``tmp_path``. No lane database, no server, no network.
"""

from __future__ import annotations

import asyncio
import errno
import json
import os
import zipfile
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from structlog.testing import capture_logs

from backend.app.services.platform import app_lifespan
from backend.app.services.platform.instance_backup import apply, jobs, last_backup, leftovers, retention
from backend.app.services.platform.instance_backup.archive import build_archive
from backend.app.services.platform.instance_backup.last_backup import LastBackup
from backend.app.services.platform.instance_backup.paths import STATE_FILE, backups_dir, ensure_private_dir, job_dir
from backend.app.services.platform.lifecycle import run_startup_steps
from backend.test_scripts.test_services import test_backup_apply as base
from backend.test_scripts.test_services import test_backup_jobs as jobs_cases
from backend.test_scripts.test_services import test_backup_replace as restore_cases
from backend.test_scripts.test_services import test_backup_retention as retention_cases
from backend.test_scripts.test_utilities import test_backup_cli as cli_cases
from backend.test_scripts.test_utils import print_success

# The data directory of the backup jobs' cases, and their autouse guards.
data_dir = jobs_cases.data_dir
app_version = jobs_cases.app_version
no_lane_cleanup_policy = jobs_cases.no_lane_cleanup_policy
no_backup_thread_outlives_its_test = jobs_cases.no_backup_thread_outlives_its_test
# The checked archive and the databases of the restore's cases.
databases = restore_cases.databases
head_archive = restore_cases.head_archive
configured_data_dir = restore_cases.configured_data_dir
checked = restore_cases.checked
fresh_boots = restore_cases.fresh_boots
no_inherited_block = restore_cases.no_inherited_block

T0 = datetime(2026, 11, 3, 21, 15, tzinfo=UTC)
DAMAGED = "database_integrity"
NEVER = LastBackup(counting_since=T0, sound_at=None)


def the_file(root: Path) -> Path:
    """The contract's place: ``backups/last-backup.json``."""
    return root / "backups" / "last-backup.json"


def plant(root: Path, *, sound_at: datetime | None = None) -> bytes:
    """The file as an instance that counts since T0 has it, written without the module under test: its content."""
    ensure_private_dir(backups_dir(root), root)
    the_file(root).write_text(json.dumps({"counting_since": T0.isoformat(), "sound_at": sound_at and sound_at.isoformat()}))
    the_file(root).chmod(0o600)
    return the_file(root).read_bytes()


def with_warnings(monkeypatch, *warnings: str) -> None:
    """From now on every backup's build ends with ``warnings``, its archive whole."""
    real = build_archive

    def built(*args, **kwargs):
        return replace(real(*args, **kwargs), warnings=warnings)

    monkeypatch.setattr(jobs, "build_archive", built)


def in_background(origin: str, root: Path) -> jobs.BackupJob:
    """A backup as the app and the panel run it, its thread ended: the date is written after the job reads done."""
    return jobs_cases.wait_until_finished(jobs.start_backup(origin=origin, data_dir=root).job_id, root)


def run_backup(origin: str, root: Path, *, keep: bool = True) -> jobs.BackupJob:
    """A backup of any origin, as its caller runs it."""
    return in_background(origin, root) if origin in ("ui", "panel") else jobs.run_backup(origin=origin, data_dir=root, keep=keep)[0]


# =============================================================================
# (a) Which backups record their date
# =============================================================================


@pytest.mark.parametrize(("origin", "keep"), [("ui", True), ("panel", False), ("cli", True), ("cli", False)])
def test_a_backup_that_ends_done_records_the_date_of_its_end(data_dir, origin, keep):
    plant(data_dir)
    job = run_backup(origin, data_dir, keep=keep)
    assert job.status == "done" and last_backup.read(data_dir) == LastBackup(T0, job.finished_at), f"{origin}: the end of the job, the start of the count as it was"
    print_success(f"{origin}, kept {keep}: date recorded")


def test_the_command_line_with_output_deletes_its_job_at_once_and_the_date_stays(tmp_path, monkeypatch, capsys):
    root = cli_cases.point_at(monkeypatch, cli_cases.make_data_dir(tmp_path / "data"))
    plant(root)
    before = datetime.now(UTC)
    assert cli_cases.create(str(tmp_path / "nas" / "monday.zip")) == 0, capsys.readouterr().out
    assert cli_cases.job_folders(root) == [] and cli_cases.kept_folders(root) == [], "precondition: the job is deleted and nothing is kept"
    found = last_backup.read(root)
    assert found.counting_since == T0 and before <= found.sound_at <= datetime.now(UTC), f"the date of the backup just made: {found}"
    print_success("--output: job gone, date kept")


def test_the_latest_backup_answers_whatever_its_origin(data_dir):
    first, second = run_backup("cli", data_dir), run_backup("panel", data_dir)
    assert first.finished_at < second.finished_at and last_backup.read(data_dir).sound_at == second.finished_at
    print_success("one date, the latest")


# =============================================================================
# (b) Which do not
# =============================================================================


@pytest.mark.parametrize("error", [RuntimeError("the build failed"), OSError(errno.ENOSPC, "no space")])
def test_a_backup_that_fails_leaves_the_file_as_it_was(data_dir, monkeypatch, error):
    content = plant(data_dir, sound_at=T0)

    def broken_build(*args, **kwargs):
        raise error

    monkeypatch.setattr(jobs, "build_archive", broken_build)
    assert run_backup("ui", data_dir).status == run_backup("cli", data_dir).status == "failed"
    assert the_file(data_dir).read_bytes() == content, "a failed backup is no backup"
    print_success("failed: nothing recorded")


def test_a_backup_that_died_with_its_process_records_nothing(data_dir):
    job = jobs.BackupJob(job_id=jobs_cases.VALID_ID, origin="ui", status="running", phase="files", done_bytes=1, total_bytes=2, created_at=T0)
    folder = ensure_private_dir(job_dir(data_dir, job.job_id), data_dir)
    (folder / STATE_FILE).write_text(job.to_json())
    assert jobs.end_interrupted_jobs(data_dir) == 1, "precondition: the run is ended as interrupted"
    assert not the_file(data_dir).exists()
    print_success("interrupted: nothing recorded")


def test_the_safety_backup_of_a_restore_does_not_count(data_dir):
    content = plant(data_dir, sound_at=T0)
    assert run_backup("pre-restore", data_dir).status == "done"
    assert the_file(data_dir).read_bytes() == content
    print_success("pre-restore: nothing recorded")


@pytest.mark.parametrize(("origin", "keep"), [("ui", True), ("panel", False), ("cli", True), ("cli", False)])
def test_a_damaged_backup_leaves_the_last_sound_date(data_dir, monkeypatch, origin, keep):
    """Kept or not: the record does not depend on where the archive goes."""
    good = run_backup("cli", data_dir)
    with_warnings(monkeypatch, "files_skipped", DAMAGED)
    assert run_backup(origin, data_dir, keep=keep).status == "done", "precondition: a damaged backup ends done"
    assert last_backup.read(data_dir).sound_at == good.finished_at
    print_success(f"{origin}, kept {keep}: damaged, the sound date stays")


def test_damaged_backups_alone_give_no_date(data_dir, monkeypatch):
    plant(data_dir)
    with_warnings(monkeypatch, DAMAGED)
    run_backup("cli", data_dir)
    assert last_backup.read(data_dir) == NEVER
    print_success("damaged only: still never")


@pytest.mark.parametrize("warning", ["foreign_key_violations", "files_skipped", "instance_key_unusable"])
def test_any_other_warning_does_not_make_a_backup_damaged(data_dir, monkeypatch, warning):
    with_warnings(monkeypatch, warning)
    job = run_backup("cli", data_dir)
    assert job.warnings == (warning,) and last_backup.read(data_dir).sound_at == job.finished_at
    print_success(f"{warning}: still sound")


# =============================================================================
# (c) The date outlives the backup
# =============================================================================


@pytest.mark.parametrize("origin", ["ui", "panel"])
def test_the_date_stays_when_the_job_is_deleted(data_dir, origin):
    job = run_backup(origin, data_dir)
    jobs.delete_job(job.job_id, data_dir=data_dir)
    jobs_cases.expect_not_found(jobs.get_job, job.job_id, data_dir)
    assert last_backup.read(data_dir).sound_at == job.finished_at
    print_success(f"{origin}: deleted, date kept")


def test_the_date_stays_when_a_panel_job_expires(data_dir):
    job = run_backup("panel", data_dir)
    assert jobs.remove_expired_jobs(data_dir, now=job.finished_at + timedelta(hours=2)) == 1, "precondition: the job is past its hour"
    assert last_backup.read(data_dir).sound_at == job.finished_at
    print_success("expired: date kept")


def test_the_clean_up_and_the_starts_sweep_leave_the_file_as_it_is(data_dir):
    older, newer = run_backup("cli", data_dir), run_backup("ui", data_dir)
    content = the_file(data_dir).read_bytes()
    os.utime(the_file(data_dir), (0, 0))  # as old as it gets: no rule by age may take it
    assert [kept.job.job_id for kept in retention.list_kept(data_dir)] == [newer.job_id, older.job_id], "the file is no kept backup"
    removed = retention.apply_cleanup(data_dir, retention.CleanupPolicy(max_days=1), now=newer.finished_at + timedelta(days=40))
    assert removed == (older.job_id,), f"precondition: the clean-up took the older backup: {removed}"
    leftovers.sweep_backup_leftovers(data_dir)
    leftovers.sweep_work_folder(data_dir)
    assert the_file(data_dir).read_bytes() == content
    print_success("clean-up and sweep: file as it was")


@jobs_cases.needs_posix_modes
def test_the_file_is_its_owners_only_and_whole(data_dir):
    last_backup.start_counting(data_dir)
    run_backup("ui", data_dir)
    files = {path.name: jobs_cases.mode(path) for path in backups_dir(data_dir).iterdir() if path.is_file()}
    assert files == {"last-backup.json": 0o600} and jobs_cases.mode(backups_dir(data_dir)) == 0o700, f"no .part left: {files}"
    print_success("0600 in a 0700 folder, no .part")


# =============================================================================
# (d) The archive and a restore
# =============================================================================


def test_the_file_is_not_in_the_archive(data_dir):
    plant(data_dir, sound_at=T0)
    job, folder = jobs.run_backup(origin="cli", data_dir=data_dir)
    with zipfile.ZipFile(folder / job.file_name) as archive:
        names = archive.namelist()
    assert names and not [name for name in names if "last-backup" in name], f"never archived: {names}"
    print_success("not in the archive")


def test_a_restore_on_the_same_machine_does_not_take_the_date_back(tmp_path, databases, checked):
    instance = restore_cases.build(tmp_path / "instance", databases, checked)
    content = plant(instance.root, sound_at=T0 + timedelta(days=9))
    restore_cases.confirm(instance)
    boot = base.never_ran(apply)
    apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    assert apply.finish_pending_restore(instance.root, boot=boot, now=instance.committed_at).status == "committed"
    assert the_file(instance.root).read_bytes() == content, "the safety backup it made did not count either"
    print_success("restored: date kept")


# =============================================================================
# (e) The start
# =============================================================================


def run_the_step(monkeypatch, root: Path) -> None:
    monkeypatch.setattr(app_lifespan, "get_data_dir", lambda: root)
    asyncio.run(run_startup_steps([step for step in app_lifespan.STARTUP_STEPS if step.name == "last-backup"]))


@pytest.mark.parametrize("with_kept", [False, True], ids=["new", "upgraded"])
def test_the_first_start_writes_now_and_the_later_ones_leave_it(data_dir, monkeypatch, with_kept):
    """A new instance and one upgraded with backups it keeps start alike: no kept backup is looked at."""
    if with_kept:
        retention_cases.plant_kept(data_dir, created=T0)
    before = datetime.now(UTC)
    run_the_step(monkeypatch, data_dir)
    first = last_backup.read(data_dir)
    assert first.sound_at is None and before <= first.counting_since <= datetime.now(UTC), f"now, and no backup: {first}"
    content = the_file(data_dir).read_bytes()
    run_the_step(monkeypatch, data_dir)
    assert the_file(data_dir).read_bytes() == content, "a later start moves nothing"
    print_success("first start: now; later ones: nothing")


def test_a_start_after_a_backup_leaves_its_date(data_dir, monkeypatch):
    """The command line can make a backup before the first start: the count starts with it."""
    job = run_backup("cli", data_dir)
    assert last_backup.read(data_dir) == LastBackup(job.finished_at, job.finished_at)
    content = the_file(data_dir).read_bytes()
    run_the_step(monkeypatch, data_dir)
    assert the_file(data_dir).read_bytes() == content
    print_success("a backup before the first start: its date stays")


def test_the_step_runs_after_the_leftovers_on_an_instance_that_serves_no_data_too():
    names = [step.name for step in app_lifespan.STARTUP_STEPS]
    assert names.count("last-backup") == 1 and names.index("restore-commit") < names.index("backup-leftovers") < names.index("last-backup")
    assert app_lifespan.STARTUP_STEPS[names.index("last-backup")].skip_when is None
    print_success("the step's place")


def test_a_start_that_cannot_write_goes_on_and_says_it(data_dir, monkeypatch):
    refuse_writes(monkeypatch)
    with capture_logs() as events:
        run_the_step(monkeypatch, data_dir)
    assert not_written(events) and last_backup.read(data_dir) is None, f"said in the log, and unknown: {events}"
    print_success("a full disk never stops the start")


def test_a_backups_folder_that_is_a_link_is_never_followed(data_dir, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    backups_dir(data_dir).symlink_to(outside, target_is_directory=True)
    with capture_logs() as events:
        last_backup.start_counting(data_dir)
        with last_backup.recorded(data_dir, "cli", T0, ()):
            pass
    assert len(events) == 2 and list(outside.iterdir()) == [], f"refused, twice: {events}"
    print_success("a link: nothing written through it")


# =============================================================================
# (f) Reading
# =============================================================================


def test_without_the_file_nothing_is_known_and_nothing_is_created(data_dir):
    retention_cases.plant_kept(data_dir, created=T0)
    assert last_backup.read(data_dir) is None and not the_file(data_dir).exists(), "a kept backup does not answer in its place"
    print_success("no file: unknown")


def _bytes(content: bytes):
    return lambda path: path.write_bytes(content)


GOOD = {"counting_since": T0.isoformat(), "sound_at": None}


def _changed(**changes):
    return _bytes(json.dumps({**GOOD, **changes}).encode())


UNUSABLE = {
    "half": _bytes(b'{"counting_since": "2026-11-0'),
    "empty": _bytes(b""),
    "not-utf8": _bytes(b"\xff\xfe\x00"),
    "a-list": _bytes(b"[]"),
    "no-start": _bytes(b'{"sound_at": null}'),
    "no-sound-date": _bytes(json.dumps({"counting_since": T0.isoformat()}).encode()),
    "a-number": _changed(counting_since=3),
    "not-a-date": _changed(counting_since="yesterday"),
    "no-time-zone": _changed(counting_since="2026-11-03T21:15:00"),
    "a-sound-date-without-time-zone": _changed(sound_at="2026-11-03T21:15:00"),
    "too-long": lambda path: path.write_text(json.dumps(GOOD)[:-1] + " " * 70_000 + "}"),
    "a-link": lambda path: path.symlink_to(path.with_name("elsewhere.json")),
    "a-dangling-link": lambda path: path.symlink_to(path.with_name("nowhere.json")),
}


@pytest.mark.parametrize("shape", UNUSABLE)
def test_a_file_that_cannot_be_read_is_unknown_stays_at_the_start_and_the_next_sound_backup_writes_it(data_dir, monkeypatch, shape):
    ensure_private_dir(backups_dir(data_dir), data_dir)
    (backups_dir(data_dir) / "elsewhere.json").write_text(json.dumps(GOOD))
    UNUSABLE[shape](the_file(data_dir))
    for reads in (lambda: last_backup.read(data_dir), lambda: run_the_step(monkeypatch, data_dir)):
        before = the_file(data_dir).lstat()
        with capture_logs() as events:
            assert reads() is None
        assert [event.get("exc_info") is not None for event in events if event["log_level"] == "warning"] == [True], f"one warning with its cause: {events}"
        assert the_file(data_dir).lstat() == before, "read, never written"
    job = run_backup("cli", data_dir)
    assert job.status == "done" and last_backup.read(data_dir) == LastBackup(job.finished_at, job.finished_at) and not the_file(data_dir).is_symlink()
    print_success(f"{shape}: unknown, left by the start, written again by a backup")


# =============================================================================
# (g) A write that fails
# =============================================================================


def refuse_writes(monkeypatch) -> None:
    def full_disk(target, text):
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

    monkeypatch.setattr(last_backup, "write_private_atomic", full_disk)


def not_written(events: list[dict]) -> bool:
    return [event["log_level"] for event in events if event["event"] == "The date of the last backup could not be written" and event.get("exc_info")] == ["warning"]


@pytest.mark.parametrize("origin", ["ui", "cli"])
def test_a_write_that_fails_changes_nothing_in_the_backup_and_is_logged(data_dir, monkeypatch, origin):
    content = plant(data_dir, sound_at=T0)
    refuse_writes(monkeypatch)
    with capture_logs() as events:
        job = run_backup(origin, data_dir)
    assert job.status == "done" and jobs.job_archive(job.job_id, data_dir=data_dir)[0].is_file(), "the backup is done and kept"
    assert jobs.backup_in_progress(data_dir=data_dir) is False, "its lock is free"
    assert not_written(events), f"said in the log, once: {events}"
    assert the_file(data_dir).read_bytes() == content, "the file as it was"
    print_success(f"{origin}: write failed, backup done")


# =============================================================================
# (h) The date and the job's end
# =============================================================================


@pytest.mark.parametrize("origin", ["ui", "panel"])
def test_the_date_is_there_as_soon_as_the_job_reads_done(data_dir, monkeypatch, origin):
    write_state, seen = jobs._write_state, []

    def written(folder: Path, job: jobs.BackupJob) -> None:
        write_state(folder, job)
        if job.status == "done":
            seen.append((jobs.get_job(job.job_id, data_dir=data_dir), last_backup.read(data_dir)))

    monkeypatch.setattr(jobs, "_write_state", written)
    in_background(origin, data_dir)
    assert len(seen) == 1, f"the end is written once: {seen}"
    job, known = seen[0]
    assert known is not None and known.sound_at == job.finished_at, f"who reads «done» reads its date too: {known}, job {job}"
    print_success(f"{origin}: the date is there when the job reads done")


@pytest.mark.parametrize("sound_at", [T0, None], ids=["a-backup-before", "none-before"])
def test_a_job_whose_end_cannot_be_written_leaves_the_date_as_it_was(data_dir, monkeypatch, sound_at):
    plant(data_dir, sound_at=sound_at)
    before = last_backup.read(data_dir)
    write_state = jobs._write_state

    def full(folder: Path, job: jobs.BackupJob) -> None:
        if job.status == "done":
            raise OSError(errno.ENOSPC, "No space left on device")
        write_state(folder, job)

    monkeypatch.setattr(jobs, "_write_state", full)
    with pytest.raises(OSError, match="No space left"):
        jobs.run_backup(origin="cli", data_dir=data_dir)
    assert last_backup.read(data_dir) == before, "no backup can be read: the date does not speak of one"
    print_success("the end not written: the date as it was")


def test_without_a_date_before_a_job_whose_end_cannot_be_written_gives_none(data_dir, monkeypatch):
    write_state = jobs._write_state

    def full(folder: Path, job: jobs.BackupJob) -> None:
        if job.status == "done":
            raise OSError(errno.ENOSPC, "No space left on device")
        write_state(folder, job)

    monkeypatch.setattr(jobs, "_write_state", full)
    with pytest.raises(OSError, match="No space left"):
        jobs.run_backup(origin="cli", data_dir=data_dir)
    known = last_backup.read(data_dir)
    assert known is None or known.sound_at is None, f"no backup can be read: {known}"
    print_success("no date before, none after")
