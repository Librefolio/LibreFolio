"""
A restore applied in place, with a safety backup as its way back (lot CLD-3c): ``instance_backup/replace.py`` and the
mode ``replace`` of ``apply.py``. Selector: ``services backup-replace``.

The data directory never holds the data of before and the restored data at once: the step ``pending-restore`` makes a
safety backup (origin ``pre-restore``) of the data of now, checks it, writes the journal, then removes each live folder
before it puts the restored one in its place. Every way back starts from the safety backup.

(a) Applied: the restored data live, each folder with the mode of the one it replaces; no ``previous/``; the safety
    backup kept in ``backups/`` with its journal entry; the largest session version of the database before recorded;
    the copy moved (same file system) or copied through ``.restore/incoming/`` (another one), nothing left there.
(b) Killed after each folder of the run, or after the run (the first start died): the next start puts the data of
    before back from the safety backup (every file, the database's rows and accounts, the folders' modes), rolled back,
    ``safety_backup_restored``; the commit step then removes the safety backup.
(c) The safety backup does not hold at the way back (changed on disk): ``RestoreApplyError``, the state
    ``rolling_back``, the start stops.
(d) Before anything is removed: no space for the safety backup → the restore waits (``no_space``), nothing changed;
    a link in a folder (a backup cannot carry it) → rolled back ``swap_failed``, nothing changed, no backup left.
(e) An instance waiting for its first restore without accounts: no safety backup; the way back leaves the folders
    empty.
(f) The commit removes the safety backup; the clean-up of the kept backups never removes it while the restore runs.
(g) The boot's generation: an earlier start of this same process (a restart in place) is not alive.
(h) The work folder's sweep at a start keeps the copy of the restore not finished yet, and removes any other copy with
    its report and the state of its check.
"""

from __future__ import annotations

import errno
import os
import shutil
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from structlog.testing import capture_logs

from backend.app.config.platform import BOOT_GENERATION_VARIABLE
from backend.app.services.platform.instance_backup import apply, jobs, leftovers, replace, retention
from backend.app.services.platform.instance_backup.paths import (
    DATABASE_ENTRY,
    backups_dir,
    check_state_path,
    ensure_private_dir,
    ensure_work_jobs_dir,
    is_kept_name,
    kept_dir,
    previous_dir,
    restore_dir,
    restore_state_path,
    stage_dir,
    stage_work_dir,
    stages_dir,
)
from backend.app.services.platform.instance_backup.staging import StagingReport, stage_archive
from backend.app.utils.runtime.version import get_git_version
from backend.test_scripts.test_services import test_backup_apply as base
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_utils import print_success

# The module fixtures of test_backup_staging.py, re-exported, and its autouse ones.
databases = cases.databases
head_archive = cases.head_archive
configured_data_dir = cases.configured_data_dir
fresh_boots = base.fresh_boots
no_inherited_block = base.no_inherited_block

SWAPPED = base.SWAPPED


class _Crash(BaseException):
    """A start killed: a ``BaseException``, so that nothing the run catches can stop it."""


@dataclass(frozen=True)
class Checked:
    """The head archive checked once for the module: its report folder and its copy in the work folder."""

    report_dir: Path
    copy: Path
    report: StagingReport


@pytest.fixture(scope="module")
def checked(head_archive, tmp_path_factory) -> Checked:
    root = tmp_path_factory.mktemp("checked")
    instance = root / "instance"
    instance.mkdir()
    with pytest.MonkeyPatch.context() as patch:
        cases.configure(patch, root / "configured-data-dir")
        try:
            report = stage_archive(head_archive.path, instance)
        finally:
            get_git_version.cache_clear()
    copy = stage_work_dir(instance, report.stage_id)
    assert report.restorable and all((copy / name).is_dir() for name in SWAPPED), f"precondition: a restorable copy in the work folder holding the four folders: {report.blockers}"
    return Checked(report_dir=stage_dir(instance, report.stage_id), copy=copy, report=report)


@dataclass
class Instance:
    root: Path
    stage_id: str
    report: StagingReport
    layout: dict[str, tuple[bool, bool]]
    staged: dict[str, Any]
    files_before: dict[str, tuple]
    rows_before: dict[str, int] | None
    versions_before: dict[str, int] | None

    @property
    def copy(self) -> Path:
        return stage_work_dir(self.root, self.stage_id)

    @property
    def confirm_at(self):
        return self.report.staged_at + timedelta(minutes=1)

    @property
    def applied_at(self):
        return self.report.staged_at + timedelta(minutes=10)

    @property
    def committed_at(self):
        return self.report.staged_at + timedelta(minutes=11)


def files_of(root: Path) -> dict[str, tuple]:
    """Every file of the four folders but the database, by path, with its size and SHA-256; each folder with its mode."""
    found: dict[str, tuple] = {}
    for name in SWAPPED:
        folder = root / name
        if not os.path.lexists(folder):
            continue
        found[name] = ("folder", cases.mode(folder))
        for entry, value in cases.fingerprint(folder, mark_files=True).items():
            if value[0] == "file" and f"{name}/{entry}" != DATABASE_ENTRY and not entry.startswith("app.db"):
                found[f"{name}/{entry}"] = value[2:]
    return found


def build(root: Path, databases: cases.Databases, checked: Checked, layout: dict[str, tuple[bool, bool]] = base.FULL, *, rebuild: bool = True, **live: Any) -> Instance:
    """A live data directory (``base.live_instance``; kept as it is with ``rebuild=False``) and the module's checked copy
    waiting: its report on the data directory, its copy in the work folder, without the folders ``layout`` does not
    restore."""
    if rebuild:
        base.live_instance(root, databases, layout, **live)
    stage_id = checked.report.stage_id
    ensure_private_dir(stages_dir(root), root)
    shutil.rmtree(stage_dir(root, stage_id), ignore_errors=True)
    shutil.copytree(checked.report_dir, stage_dir(root, stage_id), symlinks=True)
    ensure_work_jobs_dir(root)
    shutil.rmtree(stage_work_dir(root, stage_id), ignore_errors=True)
    shutil.copytree(checked.copy, stage_work_dir(root, stage_id), symlinks=True)
    copy = stage_work_dir(root, stage_id)
    for name in SWAPPED:
        if not layout[name][1]:
            shutil.rmtree(copy / name)
    base.set_versions(copy / DATABASE_ENTRY, base.BACKUP_VERSIONS)
    base.write_check(root, stage_id, checked.report)
    database = root / DATABASE_ENTRY
    return Instance(
        root=root,
        stage_id=stage_id,
        report=checked.report,
        layout=dict(layout),
        staged={name: base.tree(copy / name) for name in SWAPPED},
        files_before=files_of(root),
        rows_before=base.table_rows(database) if database.exists() else None,
        versions_before=base.versions_of(database) if database.exists() else None,
    )


def confirm(instance: Instance) -> apply.RestoreState:
    return apply.confirm_restore(instance.stage_id, confirmed_by=base.CONFIRMED_BY, data_dir=instance.root, now=instance.confirm_at)


def safety_job_records(root: Path) -> list[str]:
    """The job records of ``backups/.jobs/`` whose origin is a restore's safety backup."""
    folder = backups_dir(root) / ".jobs"
    found = [state.parent.name for state in folder.glob("*/state.json")] if folder.is_dir() else []
    return sorted(name for name in found if '"pre-restore"' in (folder / name / "state.json").read_text())


def kept_names(root: Path) -> list[str]:
    folder = backups_dir(root)
    return sorted(path.name for path in folder.iterdir() if is_kept_name(path.name)) if folder.is_dir() else []


def assert_back_as_before(instance: Instance) -> None:
    """The four folders as before the restore: every file, each folder's mode, the database's rows and accounts."""
    assert files_of(instance.root) == instance.files_before, "the files and the folders of before are back, each folder with its mode"
    database = instance.root / DATABASE_ENTRY
    if instance.rows_before is None:
        assert not database.exists()
    else:
        assert (base.table_rows(database), base.versions_of(database)) == (instance.rows_before, instance.versions_before), "the database of before is back"
    assert not os.path.lexists(previous_dir(instance.root)) and not os.path.lexists(replace.incoming_dir(instance.root))


def crash_after(monkeypatch: pytest.MonkeyPatch, folders: int) -> list[str]:
    """Kill the run after ``folders`` folders replaced: the names done."""
    done: list[str] = []
    real = replace.replace_folder

    def replacing(data_dir, copy, name, **options):
        if len(done) == folders:
            raise _Crash
        real(data_dir, copy, name, **options)
        done.append(name)

    monkeypatch.setattr(replace, "replace_folder", replacing)
    return done


# =============================================================================
# (a) Applied in place
# =============================================================================


@pytest.mark.parametrize("disks", ["rename", "copy", "bind-mounts"])
@pytest.mark.parametrize("layout", [base.FULL, base.MIXED, base.OTHER_MIX], ids=["full", "mixed", "other-mix"])
def test_a_pending_restore_replaces_the_folders_in_place_after_a_safety_backup(tmp_path, databases, checked, monkeypatch, layout, disks):
    """``bind-mounts``: two mounts of one host disk, the same device, yet ``rename`` from the copy refuses (``EXDEV``):
    the folders are copied as from another disk."""
    other_file_system = disks != "rename"
    if disks == "copy":
        monkeypatch.setattr(replace, "_same_file_system", lambda *_args: False)
    instance = build(tmp_path / "instance", databases, checked, layout)
    if disks == "bind-mounts":
        rename = os.rename

        def across_mounts(source, target, *args, **kwargs):
            if Path(source).parent == instance.copy:
                raise OSError(errno.EXDEV, "Invalid cross-device link")
            return rename(source, target, *args, **kwargs)

        monkeypatch.setattr(os, "rename", across_mounts)
    confirm(instance)
    boot = base.never_ran(apply)
    state = apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    assert (state.status, state.mode, state.boot) == ("applied", "replace", boot), state
    for name in SWAPPED:
        live, staged = layout[name]
        assert base.tree(instance.root / name) == (instance.staged[name] if staged else None), f"{name}: the restored folder, or nothing"
        if staged:
            assert cases.mode(instance.root / name) == (base.LIVE_MODES[name] if live else base.STAGED_MODE), f"{name}: the mode of the folder it replaces"
        assert os.path.lexists(instance.copy / name) == (staged and other_file_system), f"{name}: moved out of the copy, or copied from another disk"
    assert not os.path.lexists(previous_dir(instance.root)), "no previous/: the data of before is in the safety backup"
    assert not any(replace.incoming_dir(instance.root).iterdir()) if replace.incoming_dir(instance.root).exists() else True
    ref = state.safety_backup
    assert ref is not None and kept_names(instance.root) == [ref.folder] and "-pre-restore-" in ref.folder, f"one kept backup, the safety one: {kept_names(instance.root)}"
    assert state.swap == [apply.SwapEntry(name=name, live=layout[name][0], staged=layout[name][1], mode=base.LIVE_MODES[name] if layout[name][0] else None) for name in SWAPPED]
    assert state.replaced == list(SWAPPED)
    assert state.session_version_before == (max(base.LIVE_VERSIONS.values()) if layout["sqlite"][0] else 0)
    print_success(f"applied in place, {'copied' if other_file_system else 'renamed'}, safety backup {ref.folder}")


def test_the_journal_names_the_safety_backup_before_the_first_folder_is_removed(tmp_path, databases, checked, monkeypatch):
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    seen: list[Any] = []
    real = replace.replace_folder

    def replacing(data_dir, copy, name, **options):
        if not seen:
            seen.append(apply.read_restore(data_dir))
        real(data_dir, copy, name, **options)

    monkeypatch.setattr(replace, "replace_folder", replacing)
    apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    journal = seen[0]
    assert (journal.status, journal.mode, journal.replaced) == ("applying", "replace", []) and journal.safety_backup is not None
    assert (kept_dir(instance.root, journal.safety_backup.folder) / journal.safety_backup.file_name).is_file(), "the safety backup is on disk before the first removal"
    print_success("journal with its safety backup, then the first removal")


# =============================================================================
# (b) Killed: the way back from the safety backup
# =============================================================================


@pytest.mark.parametrize("folders", [0, 1, 2, 3, 4])
def test_a_run_killed_after_any_folder_is_put_back_from_the_safety_backup_at_the_next_start(tmp_path, databases, checked, monkeypatch, folders):
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    done = crash_after(monkeypatch, folders)
    if folders < len(SWAPPED):
        with pytest.raises(_Crash):
            apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
        assert len(done) == folders and apply.read_restore(instance.root).status == "applying"
    else:
        assert apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at).status == "applied"
    monkeypatch.undo()
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply, 1), now=instance.committed_at)
    expected = "swap_interrupted" if folders < len(SWAPPED) else "first_start_failed"
    assert (state.status, state.reason, state.safety_backup_restored) == ("rolled_back", expected, True), state
    assert_back_as_before(instance)
    assert kept_names(instance.root) == [state.safety_backup.folder], "the safety backup stays until the restore is settled"
    finished = apply.finish_pending_restore(instance.root, boot=base.never_ran(apply, 1), now=instance.committed_at)
    assert finished.status == "rolled_back" and kept_names(instance.root) == [], "settled: the safety backup goes"
    print_success(f"killed after {folders} folders → rolled back ({expected}) from the safety backup, then removed")


def test_a_way_back_killed_halfway_is_made_again_at_the_next_start(tmp_path, databases, checked, monkeypatch):
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    crash_after(monkeypatch, 2)
    with pytest.raises(_Crash):
        apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    monkeypatch.undo()
    real = replace._unpack
    calls: list[str] = []

    def unpacking(archive, entry, *rest):
        if len(calls) == 2:
            raise _Crash
        calls.append(entry)
        real(archive, entry, *rest)

    monkeypatch.setattr(replace, "_unpack", unpacking)
    with pytest.raises(_Crash):
        apply.apply_pending_restore(instance.root, boot=base.never_ran(apply, 1), now=instance.applied_at)
    assert apply.read_restore(instance.root).status == "rolling_back"
    monkeypatch.undo()
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply, 2), now=instance.applied_at)
    assert (state.status, state.safety_backup_restored) == ("rolled_back", True)
    assert_back_as_before(instance)
    print_success("a way back killed after two files → made again from the start")


def test_a_failure_during_the_run_puts_the_data_back_at_once(tmp_path, databases, checked, monkeypatch):
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    real = replace.place_folder

    def placing(data_dir, source, name, mode):
        if name == "broker_reports":
            raise OSError(28, "No space left on device")
        real(data_dir, source, name, mode)

    monkeypatch.setattr(replace, "place_folder", placing)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.reason, state.safety_backup_restored) == ("rolled_back", "swap_failed", True), state
    assert_back_as_before(instance)
    print_success("a folder that cannot be placed → rolled back at once")


def test_a_new_confirmation_removes_the_safety_backup_a_finished_restore_left(tmp_path, databases, checked, monkeypatch):
    """A restore rolled back whose start never reached its commit step keeps its safety backup; the data is back, so a
    new confirmation removes it with the other leftovers, instead of leaving it among the kept backups."""
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    real = replace.place_folder

    def placing(data_dir, source, name, mode):
        if name == "broker_reports":
            raise OSError(28, "No space left on device")
        real(data_dir, source, name, mode)

    monkeypatch.setattr(replace, "place_folder", placing)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    monkeypatch.undo()
    assert state.status == "rolled_back" and state.safety_backup is not None and kept_names(instance.root) == [state.safety_backup.folder], "precondition: rolled back, its safety backup still kept"
    again = build(tmp_path / "instance", databases, checked, rebuild=False)
    confirm(again)
    assert kept_names(instance.root) == [], "the old safety backup went with the other leftovers"
    print_success("a new confirmation → the safety backup of the finished restore removed")


# =============================================================================
# (c) A safety backup that does not hold at the way back
# =============================================================================


def test_a_safety_backup_changed_on_disk_stops_the_start_and_never_serves_mixed_data(tmp_path, databases, checked, monkeypatch):
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    crash_after(monkeypatch, 2)
    with pytest.raises(_Crash):
        apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    monkeypatch.undo()
    ref = apply.read_restore(instance.root).safety_backup
    archive = kept_dir(instance.root, ref.folder) / ref.file_name
    archive.write_bytes(archive.read_bytes()[:-10] + b"0123456789")
    untouched = {name: base.tree(instance.root / name) for name in SWAPPED[2:]}
    with pytest.raises(apply.RestoreApplyError):
        apply.apply_pending_restore(instance.root, boot=base.never_ran(apply, 1), now=instance.applied_at)
    assert apply.read_restore(instance.root).status == "rolling_back", "the next start tries again; nothing is served meanwhile"
    assert {name: base.tree(instance.root / name) for name in SWAPPED[2:]} == untouched, "the folders the run never reached keep the data of before: nothing is removed before the safety backup is read back whole"
    assert {name: files_of(instance.root).get(name) for name in SWAPPED[2:]} == {name: instance.files_before[name] for name in SWAPPED[2:]}
    print_success("a changed safety backup → RestoreApplyError, rolling_back")


def test_a_damaged_live_database_does_not_stop_the_way_back_to_a_sound_backup(tmp_path, databases, checked):
    """L8: a backup of a damaged database is not kept, but a restore's safety backup is, or the restore that would mend the
    instance could never start. The live database is really damaged: a NULL where the table forbids one."""
    instance = build(tmp_path / "instance", databases, checked)
    with closing(sqlite3.connect(instance.root / "sqlite" / "app.db")) as conn, conn:
        conn.executescript("CREATE TABLE l8_notes (id INTEGER PRIMARY KEY, body TEXT); INSERT INTO l8_notes (body) VALUES (NULL); PRAGMA writable_schema=ON;")
        conn.execute("UPDATE sqlite_master SET sql = 'CREATE TABLE l8_notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL)' WHERE name = 'l8_notes'")
    safety = replace.make_safety_backup(instance.root)
    [kept] = [item for item in retention.list_kept(instance.root) if item.folder.name == safety.folder]
    assert "database_integrity" in kept.job.warnings, f"precondition: the database is damaged: {kept.job}"
    assert (kept.folder / safety.file_name).is_file(), "and its safety backup is kept, whole"
    print_success("damaged database → safety backup kept")


# =============================================================================
# (d) Before anything is removed
# =============================================================================


def test_a_live_database_that_cannot_be_copied_refuses_the_restore_until_it_is_set_aside(tmp_path, databases, checked):
    """L4, the steps of the guide («A Damaged Database»): SQLite cannot even copy the live database, so there is no safety
    backup and the restore is rolled back, the data untouched. With the database moved out of the data directory and a new
    one in its place, as the start makes it, the same archive is restored."""
    instance = build(tmp_path / "instance", databases, checked)
    database = instance.root / DATABASE_ENTRY
    sound = database.read_bytes()
    database.write_bytes(b"not a database any more" * 4096)
    broken = database.read_bytes()
    confirm(instance)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.reason, state.safety_backup) == ("rolled_back", "swap_failed", None), state
    assert database.read_bytes() == broken and files_of(instance.root) == instance.files_before and kept_names(instance.root) == [], "nothing changed"

    aside = tmp_path / "damaged-database"
    aside.mkdir()
    for path in sorted(database.parent.glob("app.db*")):
        path.rename(aside / path.name)
    database.write_bytes(sound)
    again = build(instance.root, databases, checked, rebuild=False)
    confirm(again)
    applied = apply.apply_pending_restore(again.root, boot=base.never_ran(apply), now=again.applied_at)
    assert applied.status == "applied" and applied.safety_backup is not None, f"restored, the files of before in a safety backup: {applied}"
    assert base.tree(again.root / "sqlite") == again.staged["sqlite"] and (aside / database.name).read_bytes() == broken
    print_success("not even a copy → rolled back; set aside → restored")


def test_without_space_for_the_safety_backup_the_restore_waits_and_nothing_changes(tmp_path, databases, checked, monkeypatch):
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    from backend.app.services.platform.instance_backup import archive  # noqa: PLC0415

    monkeypatch.setattr(archive.shutil, "disk_usage", lambda _path: shutil._ntuple_diskusage(10**9, 10**9 - 1024, 1024))
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.waiting) == ("pending", "no_space"), state
    assert_back_as_before(instance)
    assert kept_names(instance.root) == [], "no safety backup left behind"
    assert safety_job_records(instance.root) == [], "nor the record of the safety backup that failed"
    monkeypatch.undo()
    again = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply, 1), now=instance.applied_at)
    assert (again.status, again.waiting) == ("applied", None), "with the space back, the next start applies it"
    print_success("no space → waits (no_space), data unchanged; the next start applies it")


@pytest.mark.parametrize("code", [errno.ENOSPC, errno.EDQUOT], ids=["ENOSPC", "EDQUOT"])
def test_a_full_disk_before_the_safety_backup_starts_leaves_the_restore_waiting(tmp_path, databases, checked, monkeypatch, code):
    """The disk full already at the start of the safety backup (its work folder, its first state, ``jobs._prepare``):
    the restore waits (``no_space``) as for a disk full during its run, never rolled back; the data unchanged."""
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)

    def full(*_args, **_kwargs):
        raise OSError(code, os.strerror(code))

    monkeypatch.setattr(jobs, "_write_state", full)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.waiting, state.reason) == ("pending", "no_space", None), state
    assert_back_as_before(instance)
    print_success(f"{errno.errorcode[code]} at the start of the safety backup → waits (no_space)")


def test_a_link_in_a_folder_refuses_the_restore_before_anything_is_removed(tmp_path, databases, checked):
    instance = build(tmp_path / "instance", databases, checked)
    (instance.root / "custom-uploads" / "elsewhere").symlink_to(tmp_path)
    instance.files_before = files_of(instance.root)
    confirm(instance)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.reason, state.safety_backup) == ("rolled_back", "swap_failed", None), state
    assert (instance.root / "custom-uploads" / "elsewhere").is_symlink() and kept_names(instance.root) == []
    assert_back_as_before(instance)
    print_success("a link a backup cannot carry → rolled back before anything moved")


def test_files_without_a_database_are_replaced_without_a_safety_backup_and_a_warning(tmp_path, databases, checked):
    """The safety backup protects the data there is: without a live database there is none to put back, as in an empty
    data directory (the coordinator's decision of 22/12/2026, option (b)). The files are replaced without a safety
    backup, and a warning says so; folders without a file and without a database never served: no warning."""
    instance = build(tmp_path / "instance", databases, checked, base.NO_LIVE_DATABASE)
    confirm(instance)
    with capture_logs() as events:
        state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.safety_backup) == ("applied", None), state
    assert kept_names(instance.root) == [], "no safety backup"
    for name in SWAPPED:
        live, staged = base.NO_LIVE_DATABASE[name]
        assert base.tree(instance.root / name) == (instance.staged[name] if staged else None), f"{name}: the restored folder, or nothing"
    warnings = [event for event in events if event["log_level"] == "warning" and "but no database" in event["event"]]
    assert len(warnings) == 1 and warnings[0]["files"] > 0, events
    empty = build(tmp_path / "empty", databases, checked, dict.fromkeys(SWAPPED, (False, True)))
    confirm(empty)
    with capture_logs() as quiet:
        applied = apply.apply_pending_restore(empty.root, boot=base.never_ran(apply), now=empty.applied_at)
    assert (applied.status, applied.safety_backup) == ("applied", None)
    assert not [event for event in quiet if "but no database" in event["event"]], "an empty data directory: nothing to warn about"
    print_success("files without a database → replaced, no safety backup, one warning; nothing at all → applied, no warning")


def test_a_file_of_sqlite_that_is_not_the_databases_refuses_the_restore(tmp_path, databases, checked):
    instance = build(tmp_path / "instance", databases, checked)
    (instance.root / "sqlite" / "notes.txt").write_text("kept by hand")
    confirm(instance)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.reason) == ("rolled_back", "swap_failed") and (instance.root / "sqlite" / "notes.txt").exists()
    print_success("a foreign file in sqlite/ → nothing replaced")


# =============================================================================
# (e) Nothing to protect
# =============================================================================


def test_an_instance_awaiting_its_restore_without_accounts_makes_no_safety_backup(tmp_path, databases, checked, monkeypatch):
    instance = build(tmp_path / "instance", databases, checked)
    with closing(sqlite3.connect(instance.root / DATABASE_ENTRY)) as conn, conn:
        conn.execute("DELETE FROM users")
    monkeypatch.setenv("LIBREFOLIO_AWAIT_RESTORE", "1")
    confirm(instance)
    done = crash_after(monkeypatch, 2)
    with pytest.raises(_Crash):
        apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert apply.read_restore(instance.root).safety_backup is None and kept_names(instance.root) == [] and len(done) == 2
    monkeypatch.undo()
    monkeypatch.setenv("LIBREFOLIO_AWAIT_RESTORE", "1")
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply, 1), now=instance.applied_at)
    assert (state.status, state.safety_backup_restored) == ("rolled_back", False)
    for name in SWAPPED:
        assert (instance.root / name).is_dir() and not any((instance.root / name).iterdir()), f"{name}: left empty, as a new instance"
    print_success("awaiting its restore, no accounts → no safety backup; the way back leaves the folders empty")


def test_an_instance_awaiting_its_restore_with_accounts_is_protected(tmp_path, databases, checked, monkeypatch):
    instance = build(tmp_path / "instance", databases, checked)
    monkeypatch.setenv("LIBREFOLIO_AWAIT_RESTORE", "1")
    confirm(instance)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert state.status == "applied" and state.safety_backup is not None
    print_success("awaiting its restore with accounts → safety backup")


# =============================================================================
# (f) The safety backup once the restore is settled
# =============================================================================


def test_the_commit_removes_the_safety_backup_and_a_later_start_changes_nothing(tmp_path, databases, checked):
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    boot = base.never_ran(apply)
    applied = apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    committed = apply.finish_pending_restore(instance.root, boot=boot, now=instance.committed_at)
    assert committed.status == "committed" and kept_names(instance.root) == [], "committed: the safety backup goes"
    versions = base.versions_of(instance.root / DATABASE_ENTRY)
    assert set(versions.values()) == {committed.session_version} and committed.session_version > applied.session_version_before
    assert apply.finish_pending_restore(instance.root, boot=boot, now=instance.committed_at).status == "committed"
    print_success("commit → safety backup removed, every account above the database before")


def test_the_clean_up_of_the_kept_backups_never_removes_the_safety_backup_of_a_running_restore(tmp_path, databases, checked):
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    applied = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    first, _first_folder = jobs.run_backup(origin="cli", data_dir=instance.root, clean_up=False)
    latest, _latest_folder = jobs.run_backup(origin="cli", data_dir=instance.root, clean_up=False)
    assert (first.status, latest.status, len(kept_names(instance.root))) == ("done", "done", 3)
    # A year on, every backup but the latest is past the age rule: the first one goes, the safety backup stays.
    removed = retention.apply_cleanup(instance.root, retention.CleanupPolicy(max_days=1), now=latest.created_at + timedelta(days=365))
    assert applied.safety_backup.folder in kept_names(instance.root), "the way back of a restore not settled is never cleaned up"
    assert removed == (first.job_id,), f"the rule still takes the others: {removed}"
    print_success("clean-up skips the safety backup of an applied restore")


def test_with_a_state_that_cannot_be_read_the_clean_up_removes_no_safety_backup(tmp_path, databases, checked):
    """The state of the restore unreadable: any safety backup may be the way back, so the rules take none of them."""
    instance = build(tmp_path / "instance", databases, checked)
    safety = replace.make_safety_backup(instance.root)
    first, _ = jobs.run_backup(origin="cli", data_dir=instance.root, clean_up=False)
    latest, _ = jobs.run_backup(origin="cli", data_dir=instance.root, clean_up=False)
    ensure_private_dir(restore_dir(instance.root), instance.root)
    restore_state_path(instance.root).write_text("{not json")
    removed = retention.apply_cleanup(instance.root, retention.CleanupPolicy(max_days=1), now=latest.created_at + timedelta(days=365))
    assert safety.folder in kept_names(instance.root), "an unreadable state: every safety backup stays"
    assert removed == (first.job_id,), f"the rule still takes the others: {removed}"
    assert retention.remove_stray_safety_backups(instance.root) == () and safety.folder in kept_names(instance.root), "nor is it a stray one"
    print_success("unreadable state → no safety backup cleaned up")


def made_at(monkeypatch, moment):
    """The backups made from here on are made at ``moment`` (``jobs._now``): the tests confirm at a time of their own."""
    monkeypatch.setattr(jobs, "_now", lambda: moment)


def test_a_safety_backup_no_restore_needs_is_removed_at_the_start_once_a_restore_settled(tmp_path, databases, checked, monkeypatch):
    """A start killed between its safety backup and the journal leaves a safety backup nothing names; the next start
    retries, removes it before it makes its own, and commits. Never while the restore is pending: a pending one may be
    making its own in another process, so neither the sweep nor the clean-up rules take it."""
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    made_at(monkeypatch, instance.confirm_at + timedelta(seconds=30))
    stray = replace.make_safety_backup(instance.root)
    other, other_folder = jobs.run_backup(origin="cli", data_dir=instance.root, clean_up=False)
    assert other.status == "done"
    assert retention.remove_stray_safety_backups(instance.root) == (), "pending: nothing removed"
    assert apply.protected_backup(instance.root) == apply.EVERY_SAFETY_BACKUP, "pending, no safety backup named: every one is protected"
    retention.apply_cleanup(instance.root, retention.CleanupPolicy(max_days=1), now=instance.confirm_at + timedelta(days=365))
    assert stray.folder in kept_names(instance.root), "the clean-up rules never take a safety backup a start may be making"
    made_at(monkeypatch, instance.applied_at)
    boot = base.never_ran(apply)
    applied = apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    assert stray.folder not in kept_names(instance.root), "the start removes the orphan of its own restore before its own"
    assert applied.safety_backup.folder in kept_names(instance.root)
    assert apply.finish_pending_restore(instance.root, boot=boot, now=instance.committed_at).status == "committed"
    leftovers.sweep_backup_leftovers(instance.root)
    names = kept_names(instance.root)
    assert stray.folder not in names, f"a restore settled: the stray safety backup goes at the start: {names}"
    assert names == [other_folder.name], f"the user's backup stays: {names}"
    print_success("stray safety backup → removed once the restore settled, kept while it is pending")


@pytest.mark.parametrize("ending", ["committed", "rolled_back"])
def test_a_safety_backup_older_than_the_restore_stays_once_it_settled(tmp_path, databases, checked, monkeypatch, ending):
    """A safety backup made before this restore was confirmed belongs to an earlier one: after ``--recover previous`` it
    may be the only copy of the data of before, the very archive restored now. Neither the start nor its sweep removes
    it, whether this restore commits or rolls back; it stays a kept backup."""
    instance = build(tmp_path / "instance", databases, checked)
    made_at(monkeypatch, instance.confirm_at - timedelta(minutes=5))
    older = replace.make_safety_backup(instance.root)
    confirm(instance)
    made_at(monkeypatch, instance.applied_at)
    boot = base.never_ran(apply)
    applied = apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    assert applied.status == "applied" and older.folder in kept_names(instance.root), "the start keeps it"
    if ending == "committed":
        settled = apply.finish_pending_restore(instance.root, boot=boot, now=instance.committed_at)
    else:
        settled = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply, 1), now=instance.committed_at)  # the first start died
    assert settled.status == ending, settled
    leftovers.sweep_backup_leftovers(instance.root)
    assert kept_names(instance.root) == [older.folder], f"only the older safety backup is left: {kept_names(instance.root)}"
    print_success(f"{ending}: the safety backup of an earlier restore stays")


@pytest.mark.parametrize("way", ["cancelled", "state-set-aside"])
def test_without_any_state_a_safety_backup_stays_as_the_data_of_before(tmp_path, databases, checked, way):
    """No state left: the restore cancelled, or an unreadable state set aside by ``--recover previous`` after a start
    died half way through a restore in place. The safety backup may then be the only copy of the data of before: the
    start's sweep never removes it, and it stays a kept backup to restore."""
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    safety = replace.make_safety_backup(instance.root)
    if way == "cancelled":
        apply.cancel_restore(data_dir=instance.root)
    else:
        restore_state_path(instance.root).write_text("{not json")
        apply.recover_unreadable_restore(instance.root)
    assert apply.read_restore(instance.root) is None, "precondition: no state"
    leftovers.sweep_backup_leftovers(instance.root)
    assert safety.folder in kept_names(instance.root), f"{way}: the safety backup stays: {kept_names(instance.root)}"
    # Nor do the clean-up rules take it, a year on, while a newer backup is the latest one.
    latest, _ = jobs.run_backup(origin="cli", data_dir=instance.root, clean_up=False)
    removed = retention.apply_cleanup(instance.root, retention.CleanupPolicy(max_days=1), now=latest.created_at + timedelta(days=365))
    assert safety.folder in kept_names(instance.root) and removed == (), f"{way}: the rules keep it too: {removed}"
    print_success(f"{way}: the safety backup stays")


# =============================================================================
# (g) The generation of a boot
# =============================================================================


def test_an_earlier_start_of_this_same_process_is_not_alive(monkeypatch):
    monkeypatch.delenv(BOOT_GENERATION_VARIABLE, raising=False)
    first = apply.current_boot()
    assert first.generation == 0 and apply.boot_alive(first)
    monkeypatch.setenv(BOOT_GENERATION_VARIABLE, "1")
    again = apply.current_boot()
    assert (again.pid, again.started, again.generation) == (first.pid, first.started, 1) and again != first
    assert not apply.boot_alive(first) and apply.boot_alive(again), "after a restart in place the start before is gone"
    print_success("same pid and time, generation 0 → 1: the earlier start is not alive")


def test_a_state_written_before_reads_generation_zero_and_no_safety_backup():
    state = apply.RestoreState.model_validate(
        {
            "status": "applied",
            "stage_id": "0" * 32,
            "data_dir": "/x",
            "confirmed_at": "2026-12-01T00:00:00Z",
            "confirmed_by": "cli",
            "backup_created_at": "2026-12-01T00:00:00Z",
            "backup_app_version": "1.4.0",
            "action": "same",
            "boot": {"pid": 1, "started": 1.0},
            "swap": [{"name": "sqlite", "live": True, "staged": True}],
        }
    )
    assert (state.mode, state.boot.generation, state.safety_backup, state.safety_backup_restored, state.swap[0].mode) == ("swap", 0, None, False, None)
    with pytest.raises(ValueError):
        replace.SafetyBackupRef(folder="../../etc", file_name="a.zip", sha256="0" * 64)
    print_success("an older state: mode swap, generation 0; a safety backup name from a file is checked")


# =============================================================================
# (h) The sweep of the work folder
# =============================================================================


def test_the_start_keeps_the_copy_of_the_confirmed_restore_and_drops_the_others_with_their_check(tmp_path, databases, checked):
    instance = build(tmp_path / "instance", databases, checked)
    confirm(instance)
    other = "fedcba9876543210fedcba9876543210"
    shutil.copytree(checked.copy, stage_work_dir(instance.root, other))
    shutil.copytree(checked.report_dir, stage_dir(instance.root, other))
    base.write_check(instance.root, other, checked.report.model_copy(update={"stage_id": other}))
    leftovers.sweep_work_folder(instance.root)
    assert stage_work_dir(instance.root, instance.stage_id).is_dir(), "the copy of the confirmed restore survives the start"
    assert not stage_work_dir(instance.root, other).exists() and not stage_dir(instance.root, other).exists() and not check_state_path(instance.root, other).exists(), "another copy goes, with its report and its check"
    print_success("sweep: the confirmed copy kept, another one forgotten")
