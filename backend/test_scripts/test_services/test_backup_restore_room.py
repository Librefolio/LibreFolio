"""
The room of a restore's safety backup (lot L10): ``instance_backup/restore_room.py``, its question at the check and at the
confirmation, and its clean-up at the start. Selector: ``services backup-restore-room``.

A restore makes a safety backup of the data of now before it replaces it. When the disk lacks room for it, the clean-up's
rules remove old backups without asking; anything more goes only with the administrator's yes, for the backups shown.

(a) The forecast (``forecast``), on the backups kept now: room is there, nothing named; the rules are enough, nothing
    asked; a yes is needed, for exactly these backups, the oldest first and no more than needed; not even all of them are
    enough. With the rules off, or a limit the backups do not reach, the yes is asked too. A safety backup is never named.
(b) The check's report and the confirmation (``settle``): the blocker ``storage_limit`` only when removing could not make
    room; the instance's own limit and a restore of a hosting panel as before. On one disk for the work folder and the
    data, the backups named cover the whole build, the copy of the database included.
(c) The yes (``confirm_restore(allow_removing_backups=)``): saved with its time, read back; a state written before has none;
    from the hosting panel, or for what is not a kept backup, refused and nothing confirmed. The kept backup the restore
    started from is known by its content, never listed nor allowed, and stays until the restore ends, clean-up included.
(d) The start, on the archive's real weight: the oldest go first, only as many as needed, and only when that is enough; the
    room of the restored data counts too. With a yes even the last sound one goes; one made after the yes never. Not
    enough: with a yes the restore is rolled back (``allowed_backups_not_enough``), without one it waits (``no_space``);
    nothing removed and the data as before either way. On one disk the archive is tried first; stopped by the disk, the
    backups go by the estimate, once, and it is tried again: the same outcomes, by who confirmed, the yes and the rules.
(e) What goes wrong: an approved backup already gone, a kept one with a damaged state (left out, never removed, and the
    start goes on), a start killed after the removal, a backup that cannot be removed, a work folder without room
    (nothing removed, the restore waits even with a yes).
(f) The reminder to back up: on at once when the restore removed backups and no sound one is left, applied or rolled back,
    until the next sound backup.
(g) The clean-up's rules read from the data directory's own database, and the growth of the restored data.

How: the instances of ``test_backup_replace.py`` and the kept backups of ``test_backup_retention.py``, under ``tmp_path``;
the work folder made another disk and the data's volume given its free room by the fixture ``volume``;
one disk for both, a container's included, by ``one_disk``.
"""

from __future__ import annotations

import errno
import json
import math
import os
import shutil
import sqlite3
from contextlib import closing
from dataclasses import replace as changed
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.app.services.platform import backup_reminder, storage_limit
from backend.app.services.platform.instance_backup import apply, archive, jobs, last_backup, restore_room, retention
from backend.app.services.platform.instance_backup.archive import BackupNoSpaceError
from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY, restore_state_path, stage_data_dir, stage_dir, stage_work_dir, work_jobs_dir
from backend.app.services.platform.instance_backup.retention import CleanupPolicy
from backend.app.services.platform.instance_backup.snapshot import file_digest
from backend.app.services.platform.instance_backup.staging import _write_report, read_report, stage_archive
from backend.app.services.platform.storage_limit import StorageLimitProblem, disk_reserve_bytes
from backend.test_scripts.test_services import test_backup_apply as base
from backend.test_scripts.test_services import test_backup_replace as replace_cases
from backend.test_scripts.test_services import test_backup_retention as retention_cases
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_utils import print_success

databases = cases.databases
head_archive = cases.head_archive
configured_data_dir = cases.configured_data_dir
fresh_boots = base.fresh_boots
no_inherited_block = base.no_inherited_block
checked = replace_cases.checked

MIB = 1024 * 1024
DAY = timedelta(days=1)
NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
OFF = CleanupPolicy()


def plant(root: Path, days: int, *, now: datetime = NOW, size: int = 2 * MIB, damaged: bool = False, origin: str = "ui") -> retention_cases.Planted:
    """A kept backup of ``size`` bytes made ``days`` days before ``now``."""
    made = retention_cases.plant_kept(root, created=now - days * DAY, size=size, origin=origin)
    if damaged:
        (made.folder / "state.json").write_text(changed(made.job, warnings=("database_integrity",)).to_json(), encoding="utf-8")
    return made


def ids(*planted: retention_cases.Planted) -> tuple[str, ...]:
    return tuple(item.job.job_id for item in planted)


# =====================================================================================================================
# (a) The forecast
# =====================================================================================================================


@pytest.fixture
def four(tmp_path):
    """A data directory with four sound backups of 2 MiB, the newest first."""
    root = retention_cases.data_root(tmp_path)
    return root, [plant(root, days) for days in (1, 10, 20, 40)]


def forecast(root: Path, missing: int, policy: CleanupPolicy = OFF) -> restore_room.Forecast:
    return restore_room.forecast(root, missing, size=MIB, policy=policy, now=NOW)


def test_with_room_nothing_is_named(four):
    root, _ = four
    assert forecast(root, 0) == restore_room.Forecast(enough=True, to_allow=())
    print_success("room: no question")


def test_what_the_rules_take_is_never_asked(four):
    root, _ = four
    assert forecast(root, 4 * MIB, CleanupPolicy(max_days=15)) == restore_room.Forecast(enough=True, to_allow=()), "the two past 15 days are enough"
    print_success("the rules are enough: no question")


def test_the_yes_names_the_oldest_and_no_more_than_needed(four):
    """The rules off, as on a new installation, and a limit the backups do not reach: the question is there all the same."""
    root, (latest, third, second, oldest) = four
    for policy in (OFF, CleanupPolicy(max_mb=500)):
        assert forecast(root, 1, policy).to_allow == ids(oldest), f"{policy}: one byte short, the oldest alone"
        assert forecast(root, 2 * MIB + 1, policy).to_allow == ids(second, oldest), f"{policy}: the newest of them first, as the list shows them"
        assert forecast(root, 8 * MIB, policy).to_allow == ids(latest, third, second, oldest), f"{policy}: the last sound one too"
    print_success("rules off or not reached: exactly the backups needed")


def test_the_yes_names_what_the_rules_would_take_too_once_they_are_not_enough(four):
    root, (_latest, third, second, oldest) = four
    asked = forecast(root, 4 * MIB + 1, CleanupPolicy(max_days=30))
    assert asked == restore_room.Forecast(enough=True, to_allow=ids(third, second, oldest)), "the list is everything that goes"
    print_success("the rules are not enough: the list is everything that goes")


def test_not_even_all_of_them_are_enough(four):
    root, _ = four
    assert forecast(root, 8 * MIB + 1) == restore_room.Forecast(enough=False, to_allow=())
    assert restore_room.forecast(root / "empty", 1, size=MIB, policy=OFF, now=NOW) == restore_room.Forecast(enough=False, to_allow=())
    print_success("not enough: nobody is asked to give up a backup for nothing")


def test_a_damaged_latest_one_is_asked_before_the_last_sound_one(tmp_path):
    root = retention_cases.data_root(tmp_path)
    damaged, _sound, older = plant(root, 1, damaged=True), plant(root, 10), plant(root, 20)
    assert forecast(root, 3 * MIB).to_allow == ids(damaged, older), "the last sound one stays"
    print_success("the latest one damaged: it is asked first")


def test_a_safety_backup_is_never_named(tmp_path):
    root = retention_cases.data_root(tmp_path)
    plant(root, 30, origin="pre-restore")
    mine = plant(root, 10)
    assert forecast(root, MIB).to_allow == ids(mine)
    assert not forecast(root, 3 * MIB).enough, "it does not count as room either"
    print_success("a safety backup: neither named nor counted")


# =====================================================================================================================
# (b) The check and the confirmation
# =====================================================================================================================


def disk_problem(missing: int) -> StorageLimitProblem:
    return StorageLimitProblem(limit_mb=None, used_bytes=0, required_bytes=missing, disk_missing_bytes=missing, reason="disk")


@pytest.fixture
def apart(monkeypatch):
    monkeypatch.setattr(storage_limit, "copy_on_volume", lambda _data_dir: False)
    monkeypatch.setattr(storage_limit, "_one_disk_behind", lambda _folder, _data_dir: False)


def settle(root: Path, problem: StorageLimitProblem | None, *, may_remove: bool = True, tight: int = 0, source: str | None = None):
    return restore_room.settle(problem, root, size=MIB, may_remove=may_remove, tight=tight, source=source, now=NOW)


def test_a_full_disk_the_backups_can_free_blocks_nothing(four, apart):
    root, (_latest, _third, _second, oldest) = four
    assert settle(root, None) == (None, ())
    assert settle(root, disk_problem(1)) == (None, ids(oldest))
    short = disk_problem(8 * MIB + 1)
    assert settle(root, short) == (short, ()), "blocked with the same numbers as before"
    print_success("a disk the backups can free: asked, not blocked")


def test_the_limit_of_the_instance_blocks_as_before(four, apart):
    root, _ = four
    over = StorageLimitProblem(limit_mb=5, used_bytes=0, required_bytes=6 * MIB, disk_missing_bytes=1, reason="limit")
    assert settle(root, over) == (over, ())
    print_success("the instance's limit: blocked as before")


def test_a_panels_restore_is_as_before(four, apart):
    root, _ = four
    short = disk_problem(1)
    assert settle(root, short, may_remove=False) == (short, ())
    assert settle(root, None, may_remove=False, tight=MIB) == (None, ())
    print_success("panel: never asked, blocked as before")


def test_on_one_disk_the_backups_named_cover_the_whole_build(four, apart):
    """``tight``: what the disk may lack while the archive is built beside the data. A disk that may lack it is asked about,
    never blocked for it alone: the start tries first. The backups named cover it, or the yes would be for too few."""
    root, (_latest, third, _second, oldest) = four
    assert settle(root, None, tight=1) == (None, ids(oldest)), "it may lack: asked"
    assert settle(root, disk_problem(1), tight=5 * MIB)[1] == ids(third, _second, oldest), "asked for the larger sum"
    assert settle(root, None, tight=8 * MIB + 1) == (None, ()), "no list that would not be enough; the start tries"
    short = disk_problem(1)
    assert settle(root, short, tight=8 * MIB + 1) == (short, ())
    print_success("one disk: the list covers the build")


@pytest.mark.parametrize(
    ("lacks", "tight", "said"),
    [
        pytest.param(1, 0, ("certain", 1), id="the-disk-lacks-it"),
        pytest.param(0, 1, ("possible", 1), id="the-build-may-lack-it"),
        pytest.param(1, 5 * MIB, ("certain", 3), id="both"),
        pytest.param(0, 0, (None, 0), id="room"),
        pytest.param(0, 8 * MIB + 1, (None, 0), id="no-list-would-be-enough"),
    ],
)
def test_the_report_tells_room_that_lacks_from_room_that_may_lack(four, databases, checked, apart, monkeypatch, lacks, tight, said):
    from backend.app.services.platform.instance_backup import staging  # noqa: PLC0415

    root, _items = four
    monkeypatch.setattr(staging, "problem_after_restore", lambda *_, **__: (None, False, disk_problem(lacks) if lacks else None))
    monkeypatch.setattr(staging, "safety_backup_estimate", lambda *_: MIB)
    monkeypatch.setattr(restore_room, "tight_on_one_disk", lambda *_, **__: tight)
    report = staging.with_storage_limit(checked.report, root)
    assert (report.room_missing, len(report.backups_to_allow)) == said


def test_what_the_rules_free_is_not_room_that_surely_lacks(four, checked, apart, monkeypatch):
    """The disk lacks a little, which the clean-up's rules make without a yes; the yes is for what the build may lack."""
    from backend.app.services.platform.instance_backup import staging  # noqa: PLC0415

    root, (*_rest, oldest) = four
    monkeypatch.setattr(staging, "problem_after_restore", lambda *_, **__: (None, False, disk_problem(1)))
    monkeypatch.setattr(staging, "safety_backup_estimate", lambda *_: MIB)
    monkeypatch.setattr(restore_room, "tight_on_one_disk", lambda *_, **__: 5 * MIB)
    monkeypatch.setattr(restore_room.retention, "taken_for", lambda _root, kept, *_: [item for item in kept if item.job.job_id == oldest.job.job_id])
    report = staging.with_storage_limit(checked.report, root)
    assert (report.room_missing, len(report.backups_to_allow)) == ("possible", 3)


def test_the_report_names_the_backups_instead_of_the_blocker(tmp_path, databases, checked, apart, monkeypatch):
    from backend.app.services.platform.instance_backup.staging import with_storage_limit  # noqa: PLC0415

    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    old = plant(instance.root, 40, now=datetime.now(UTC))
    needed = storage_limit.judge_restore(None, False, checked.report.database_size + checked.report.files_size, instance.root, restored_database_bytes=checked.report.database_size)
    assert needed is None, "precondition: this disk has room"
    real = storage_limit.judge_restore
    monkeypatch.setattr(storage_limit, "judge_restore", lambda *args, **kwargs: real(*args, **kwargs) or disk_problem(MIB))
    asked = with_storage_limit(checked.report, instance.root)
    assert (asked.blockers, asked.backups_to_allow, asked.storage_reason, asked.restorable) == (checked.report.blockers, list(ids(old)), None, True), f"{asked}"
    refused = with_storage_limit(checked.report, instance.root, may_remove=False)
    assert (refused.blockers, refused.backups_to_allow, refused.storage_disk_missing_bytes) == ([*checked.report.blockers, "storage_limit"], [], MIB), f"{refused}"
    print_success("report: the backups to allow, or the blocker")


# =====================================================================================================================
# (c) The yes
# =====================================================================================================================


def allow(instance, *planted, **options) -> apply.RestoreState:
    options.setdefault("confirmed_by", base.CONFIRMED_BY)
    return apply.confirm_restore(instance.stage_id, allow_removing_backups=list(ids(*planted)), data_dir=instance.root, now=instance.confirm_at, **options)


def test_the_yes_is_saved_with_its_backups_and_its_time(tmp_path, databases, checked):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    old = plant(instance.root, 5, now=instance.confirm_at)
    allow(instance, old)
    state = apply.read_restore(instance.root)
    assert (state.allow_removing_backups, state.allowed_at) == (list(ids(old)), instance.confirm_at)
    print_success("the yes: saved and read back")


def test_a_state_written_before_has_no_yes(tmp_path, databases, checked):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    replace_cases.confirm(instance)
    path = restore_state_path(instance.root)
    document = json.loads(path.read_text())
    for name in ("allow_removing_backups", "allowed_at", "removed_backups", "missing_bytes", "needed_bytes"):
        del document[name]
    path.write_text(json.dumps(document))
    state = apply.read_restore(instance.root)
    assert (state.status, state.allow_removing_backups, state.allowed_at, state.removed_backups) == ("pending", None, None, 0)
    print_success("a state of before: no yes")


def test_an_empty_list_is_no_yes(tmp_path, databases, checked):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    assert allow(instance).allow_removing_backups is None
    print_success("no backup named: no yes")


@pytest.mark.parametrize("what", ["unknown", "path", "folder-name", "safety", "panel"])
def test_a_yes_for_what_may_not_go_confirms_nothing(tmp_path, databases, checked, what):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    old, safety = plant(instance.root, 5, now=instance.confirm_at), plant(instance.root, 6, now=instance.confirm_at, origin="pre-restore")
    named = {"unknown": "0" * 32, "path": f"../{old.folder.name}", "folder-name": old.folder.name, "safety": safety.job.job_id, "panel": old.job.job_id}[what]
    with pytest.raises(apply.RestoreBackupsNotRemovableError) as refused:
        apply.confirm_restore(instance.stage_id, confirmed_by="x", confirmed_via="panel" if what == "panel" else "admin", allow_removing_backups=[old.job.job_id, named], data_dir=instance.root, now=instance.confirm_at)
    assert refused.value.code == "backups_not_removable"
    assert apply.read_restore(instance.root) is None, "nothing confirmed"
    print_success(f"{what}: refused, nothing confirmed")


@pytest.mark.parametrize(
    ("named", "missing", "confirmed"),
    [
        pytest.param(1, 3 * MIB, False, id="one-more-is-needed-now"),
        pytest.param(3, 6 * MIB + 1, False, id="not-even-all-of-them"),
        pytest.param(2, 3 * MIB, True, id="covered"),
        pytest.param(3, 3 * MIB, True, id="more-than-needed"),
        pytest.param(1, 0, True, id="room-came-back"),
        pytest.param(0, 3 * MIB, True, id="no-yes-waits"),
    ],
)
@pytest.mark.parametrize("lacks", ["the-volume", "the-one-disk"])
def test_a_yes_the_room_of_now_outgrew_confirms_nothing(tmp_path, databases, checked, apart, monkeypatch, named, missing, confirmed, lacks):
    """The disk filled up between the list and the yes: the start would delete the backups named and still lack room, so the
    list is asked again. Without a yes the restore is confirmed and waits, as ever."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = [plant(instance.root, days, now=instance.confirm_at) for days in (1, 20, 40)]
    monkeypatch.setattr(retention, "policy_of_data_dir", lambda *_args, **_kwargs: OFF)
    problem = disk_problem(missing) if missing and lacks == "the-volume" else None
    refused = apply.RestoreNotRestorableError if problem is not None and missing > 6 * MIB else apply.RestoreBackupsNotRemovableError
    for module in (storage_limit, apply):
        monkeypatch.setattr(module, "problem_at_confirmation", lambda *_args, **_kwargs: problem)
    monkeypatch.setattr(restore_room, "tight_on_one_disk", lambda *_args, **_kwargs: missing if lacks == "the-one-disk" else 0)
    oldest = planted[len(planted) - named :]
    if confirmed:
        assert allow(instance, *oldest).allow_removing_backups == (list(ids(*oldest)) or None)
        return
    with pytest.raises(refused):
        allow(instance, *oldest)
    assert apply.read_restore(instance.root) is None and read_report(instance.root, instance.stage_id), "nothing written, and the check still stands"
    print_success("a yes for too few: asked again")


# ---------------------------------------------------------------------------------------------------------------------
# The kept backup the restore started from
# ---------------------------------------------------------------------------------------------------------------------


def started_from(instance, planted) -> None:
    """The check of ``instance``, as it is of an archive of ``planted``."""
    report = read_report(instance.root, instance.stage_id)
    folder = stage_dir(instance.root, instance.stage_id)
    (folder / "report.json").unlink()
    _write_report(folder, report.model_copy(update={"source_backup": planted.job.job_id}))


def as_made(planted) -> retention_cases.Planted:
    """``planted`` with the size and the SHA-256 of its archive in its state, as a backup writes them."""
    size, digest = file_digest(planted.archive)
    job = changed(planted.job, file_size=size, file_sha256=digest)
    (planted.folder / "state.json").write_text(job.to_json(), encoding="utf-8")
    return changed(planted, job=job)


def test_the_check_knows_the_kept_backup_it_reads(tmp_path):
    root = retention_cases.data_root(tmp_path)
    one, twin = as_made(plant(root, 1)), plant(root, 5)
    twin.archive.write_bytes(b"\1" * twin.archive.stat().st_size)
    twin = as_made(twin)
    copy = tmp_path / "downloaded.zip"
    shutil.copyfile(one.archive, copy)
    assert restore_room.source_of(copy, root) == one.job.job_id, "a copy, as the app takes it across disks"
    assert restore_room.source_of(twin.archive, root) == twin.job.job_id, "the archive itself, from the command line; the same size is not enough"
    other = tmp_path / "other.zip"
    other.write_bytes(b"another archive")
    assert restore_room.source_of(other, root) is None
    assert restore_room.source_of(tmp_path / "nowhere.zip", root) is None
    print_success("the source: by its content")


def test_the_report_of_a_check_names_its_source(tmp_path, databases, head_archive):
    root = retention_cases.data_root(tmp_path)
    kept = plant(root, 3)
    shutil.copyfile(head_archive.path, kept.archive)
    kept = as_made(kept)
    upload = tmp_path / "upload.zip"
    shutil.copyfile(head_archive.path, upload)
    assert stage_archive(upload, root).source_backup == kept.job.job_id
    print_success("report: its source")


def test_the_source_is_neither_listed_nor_allowed(four, apart, tmp_path, databases, checked):
    root, (_latest, _third, second, oldest) = four
    assert settle(root, disk_problem(1), source=oldest.job.job_id) == (None, ids(second)), "the next oldest instead"
    short = disk_problem(6 * MIB + 1)
    assert settle(root, short, source=oldest.job.job_id) == (short, ()), "nor counted in what can be freed"
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    kept, source = plant(instance.root, 1, now=instance.confirm_at), plant(instance.root, 40, now=instance.confirm_at)
    started_from(instance, source)
    with pytest.raises(apply.RestoreBackupsNotRemovableError):
        allow(instance, kept, source)
    assert allow(instance, kept).source_backup == source.job.job_id, "kept in the state"
    print_success("the source: not listed, not allowed")


def test_the_clean_up_spares_the_source_until_the_restore_ends(tmp_path, databases, checked):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    now = instance.confirm_at
    _latest, other, source = plant(instance.root, 1, now=now), plant(instance.root, 40, now=now), plant(instance.root, 50, now=now)
    started_from(instance, source)
    replace_cases.confirm(instance)
    retention.apply_cleanup(instance.root, CleanupPolicy(max_days=15), now=now)
    assert left(instance, [other, source]) == [False, True]
    apply.cancel_restore(data_dir=instance.root)
    retention.apply_cleanup(instance.root, CleanupPolicy(max_days=15), now=now)
    assert left(instance, [source]) == [False], "the restore over, a backup as any other"
    print_success("clean-up: the source stays while the restore waits")


# =====================================================================================================================
# (d) The start
# =====================================================================================================================


class Volume:
    """The data's volume beside a work folder on another disk: free, once the archive waits to be placed, its weight, the
    reserve and ``growth``, less ``short``, and what the kept backups removed since gave back. ``between``: the same between
    two starts too, once an archive waited there; otherwise all the room there is."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.work = work_jobs_dir(root).parent.resolve()
        self.short = 0
        self.growth = 0
        self.between = False
        self._weight = 0
        self.held = self.kept_bytes()

    def kept_bytes(self) -> int:
        return sum(path.stat().st_size for path in (self.root / "backups").glob("librefolio-backup-*/*.zip"))

    def free(self) -> int:
        waiting = list(self.work.glob("jobs/backup-*/*.zip"))
        if not waiting and not (self.between and self._weight):
            return 1 << 40
        self._weight = os.stat(waiting[0]).st_size if waiting else self._weight
        return self._weight + disk_reserve_bytes() + self.growth - self.short + self.held - self.kept_bytes()


@pytest.fixture
def volume(monkeypatch):
    """``volume(root, short=…, growth=…)``: the disks of ``Volume`` from here on."""
    real_rename, real_stat, real_usage = os.rename, Path.stat, shutil.disk_usage

    def install(root: Path, *, short: int, growth: int | None = 0) -> Volume:
        world = Volume(root)
        world.short, world.growth = short, growth or 0

        def under(path, folder: Path) -> bool:
            return Path(os.path.realpath(os.fspath(path))).is_relative_to(folder)

        def rename(source, target, *args, **kwargs):
            if under(source, world.work) and not under(target, world.work):
                raise OSError(errno.EXDEV, os.strerror(errno.EXDEV))
            return real_rename(source, target, *args, **kwargs)

        def stat_on_its_disk(self, *args, **kwargs):
            info = real_stat(self, *args, **kwargs)
            if not under(self, world.work):
                return info
            return os.stat_result((info.st_mode, info.st_ino, info.st_dev + 1, info.st_nlink, info.st_uid, info.st_gid, info.st_size, int(info.st_atime), int(info.st_mtime), int(info.st_ctime)))

        def disk_usage(path):
            if not under(path, world.root):
                return real_usage(path)
            free = world.free()
            return SimpleNamespace(total=1 << 41, used=(1 << 41) - free, free=free)

        monkeypatch.setattr(os, "rename", rename)
        monkeypatch.setattr(Path, "stat", stat_on_its_disk)
        monkeypatch.setattr(shutil, "disk_usage", disk_usage)
        monkeypatch.setattr(storage_limit, "_one_disk_behind", lambda _folder, _data_dir: False)
        if growth is not None:
            monkeypatch.setattr(storage_limit, "restored_growth", lambda *_args, **_kwargs: growth)
        return world

    return install


def rules(monkeypatch, **policy: int) -> None:
    monkeypatch.setattr(retention, "policy_of_data_dir", lambda *_args, **_kwargs: CleanupPolicy(**policy))


def three(instance) -> list[retention_cases.Planted]:
    """Three sound backups of 2 MiB made before the confirmation, the newest first."""
    return [plant(instance.root, days, now=instance.confirm_at) for days in (1, 20, 40)]


def start(instance, *, pid: int = 0) -> apply.RestoreState:
    boot = base.never_ran(apply, pid) if pid else base.never_ran(apply)
    return apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)


def left(instance, planted) -> list[bool]:
    return [item.folder.is_dir() for item in planted]


def test_the_oldest_approved_go_first_and_only_as_many_as_needed(tmp_path, databases, checked, volume):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=MIB)
    state = start(instance)
    assert (state.status, state.removed_backups, left(instance, planted)) == ("applied", 1, [True, True, False]), f"{state}"
    print_success("one was enough: the two newer stay")


def test_a_damaged_approved_backup_goes_before_an_older_sound_one(tmp_path, databases, checked, volume):
    """Its database failed the check: the sound ones are worth more, however old."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = [plant(instance.root, days, now=instance.confirm_at, damaged=days == 5) for days in (1, 5, 40)]
    asked = restore_room.forecast(instance.root, MIB, size=MIB, policy=CleanupPolicy(), now=instance.confirm_at)
    assert asked.to_allow == ids(planted[1]), "the question names the same one"
    allow(instance, *planted)
    volume(instance.root, short=3 * MIB)
    state = start(instance)
    assert (state.status, state.removed_backups, left(instance, planted)) == ("applied", 2, [True, False, False]), f"{state}"
    print_success("the damaged one, then the oldest")


def test_with_a_yes_the_last_sound_backup_goes_too(tmp_path, databases, checked, volume):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=5 * MIB)
    state = start(instance)
    assert (state.status, state.removed_backups, left(instance, planted)) == ("applied", 3, [False, False, False]), f"{state}"
    print_success("a yes: the last sound one too")


def test_a_lighter_archive_than_the_estimate_removes_nothing(tmp_path, databases, checked, volume):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=0)
    state = start(instance)
    assert (state.status, state.removed_backups, left(instance, planted)) == ("applied", 0, [True, True, True]), f"{state}"
    print_success("the real weight fits: nothing removed")


def test_the_room_of_the_restored_data_counts_too(tmp_path, databases, checked, volume):
    """The archive alone would fit: the data put in place after it would not, once the backups are gone."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=3 * MIB, growth=3 * MIB)
    state = start(instance)
    assert (state.status, left(instance, planted)) == ("applied", [True, False, False]), f"{state}"
    print_success("the restored data's growth counted before a backup goes")


@pytest.mark.parametrize("ending", ["applied", "rolled_back"])
def test_the_source_stays_though_it_is_the_oldest(tmp_path, databases, checked, volume, monkeypatch, ending):
    """Removed, and the restore rolled back afterwards, the very backup the administrator wanted would be nowhere."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    started_from(instance, planted[2])
    allow(instance, *planted[:2])
    rules(monkeypatch, max_days=15)
    volume(instance.root, short=MIB)
    if ending == "rolled_back":

        def broken_disk(*_args, **_kwargs):
            raise OSError(5, "Input/output error")

        monkeypatch.setattr(jobs, "_place_on_volume", broken_disk)
    state = start(instance)
    assert (state.status, left(instance, planted)) == (ending, [True, False, True]), f"{state}"
    print_success(f"{ending}: the source stays")


def test_a_larger_copy_not_covered_removes_nothing(tmp_path, databases, checked, volume):
    """The growth measured on the copy itself: the approved ones would hold the archive, not the data after it. Known before
    a backup goes, so none does."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    grown = stage_data_dir(instance.root, instance.stage_id) / "custom-uploads" / "grown.bin"
    grown.parent.mkdir(exist_ok=True)
    grown.write_bytes(b"x" * (9 * MIB))
    volume(instance.root, short=MIB, growth=None)
    state = start(instance)
    assert (state.status, state.reason, state.removed_backups, left(instance, planted)) == ("rolled_back", restore_room.ALLOWED_NOT_ENOUGH, 0, [True, True, True]), f"{state}"
    assert state.missing_bytes > 6 * MIB, "the growth is in what was missing"
    print_success("the copy's own growth: decided before anything goes")


def test_the_rules_remove_without_a_yes(tmp_path, databases, checked, volume, monkeypatch):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    replace_cases.confirm(instance)
    rules(monkeypatch, max_days=15)
    volume(instance.root, short=MIB)
    state = start(instance)
    assert (state.status, left(instance, planted)) == ("applied", [True, True, False]), f"only as many as needed: {state}"
    print_success("no yes: what the rules take, and no more than needed")


@pytest.mark.parametrize("how", ["past-the-rules", "rules-off", "panel"])
def test_without_a_yes_nothing_else_goes_and_the_restore_waits(tmp_path, databases, checked, volume, monkeypatch, how):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    apply.confirm_restore(instance.stage_id, confirmed_by="x", confirmed_via="panel" if how == "panel" else "admin", data_dir=instance.root, now=instance.confirm_at)
    rules(monkeypatch, max_days=0 if how == "rules-off" else 15)
    short = 5 * MIB if how == "past-the-rules" else MIB
    volume(instance.root, short=short)
    state = start(instance)
    ruled = 4 * MIB if how == "past-the-rules" else 0
    assert (state.status, state.waiting, state.reason, state.missing_bytes) == ("pending", "no_space", None, short - ruled), f"what is missing beyond what the rules take: {state}"
    assert left(instance, planted) == [True, True, True] and state.removed_backups == 0
    replace_cases.assert_back_as_before(instance)
    print_success(f"{how}: nothing removed, the restore waits")


def test_one_made_after_the_yes_never_goes(tmp_path, databases, checked, volume, monkeypatch):
    """Neither by the yes nor by the rules, though it alone would make the room: the restore is rolled back."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    old = plant(instance.root, 40, now=instance.confirm_at)
    allow(instance, old)
    later = plant(instance.root, 0, now=instance.confirm_at + timedelta(seconds=30), size=50 * MIB)
    newest = plant(instance.root, 0, now=instance.confirm_at + timedelta(seconds=60))
    rules(monkeypatch, max_mb=1)
    volume(instance.root, short=3 * MIB)
    state = start(instance)
    assert (state.status, state.reason) == ("rolled_back", "allowed_backups_not_enough"), f"{state}"
    assert left(instance, [old, later, newest]) == [True, True, True], "nor does the approved one go for nothing"
    print_success("made after the yes: never removed")


def test_the_approved_ones_not_enough_roll_the_restore_back(tmp_path, databases, checked, volume):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=6 * MIB + 7)
    boot = base.never_ran(apply)
    state = apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    assert (state.status, state.reason, state.waiting, state.finished_at) == ("rolled_back", restore_room.ALLOWED_NOT_ENOUGH, None, instance.applied_at), f"{state}"
    assert (state.missing_bytes, state.removed_backups, state.safety_backup_restored) == (7, 0, False), "what was missing even without the approved ones"
    assert left(instance, planted) == [True, True, True], "nothing removed"
    replace_cases.assert_back_as_before(instance)
    apply.finish_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    assert not stage_work_dir(instance.root, instance.stage_id).exists(), "its checked copy goes: it starts again from the file"
    assert replace_cases.safety_job_records(instance.root) == [], "no record of the safety backup left"
    print_success("not enough: rolled back, nothing removed, the data as before")


# ---------------------------------------------------------------------------------------------------------------------
# One disk for the work folder and the data
# ---------------------------------------------------------------------------------------------------------------------


_REAL_RENAME, _REAL_STAT = os.rename, Path.stat


def under(path, folder: Path) -> bool:
    return Path(os.path.realpath(os.fspath(path))).is_relative_to(folder)


def weight(pattern: str, folder: Path) -> int:
    return sum(_REAL_STAT(path).st_size for path in folder.glob(pattern) if path.is_file())


def another_device(monkeypatch, work: Path) -> None:
    """The work folder on a device of its own, as a container's file system beside its volume: another ``st_dev``, and no
    rename across."""

    def rename(source, target, *args, **kwargs):
        if under(source, work) and not under(target, work):
            raise OSError(errno.EXDEV, os.strerror(errno.EXDEV))
        return _REAL_RENAME(source, target, *args, **kwargs)

    def stat_on_its_device(self, *args, **kwargs):
        info = _REAL_STAT(self, *args, **kwargs)
        if not under(self, work):
            return info
        return os.stat_result((info.st_mode, info.st_ino, info.st_dev + 1, info.st_nlink, info.st_uid, info.st_gid, info.st_size, int(info.st_atime), int(info.st_mtime), int(info.st_ctime)))

    monkeypatch.setattr(os, "rename", rename)
    monkeypatch.setattr(Path, "stat", stat_on_its_device)


@pytest.fixture(params=["one-file-system", "a-container-on-one-disk"])
def one_disk(request, monkeypatch):
    """``one_disk(root, spare)``: the work folder and the data on one disk, which has ``spare`` bytes past what copying the
    database needs: below zero the build stops at once. What the build writes and the kept backups are counted. In a
    container the work folder is another device of the same disk."""

    def install(root: Path, *, spare: int) -> None:
        home, work = root.resolve(), work_jobs_dir(root).parent.resolve()

        def taken() -> int:
            return weight("jobs/backup-*/*", work) + weight("backups/librefolio-backup-*/*.zip", home)

        start = archive._database_bytes(root) + archive._SPACE_MARGIN + spare + taken()

        def disk_usage(_path):
            free = start - taken()
            return SimpleNamespace(total=1 << 41, used=(1 << 41) - free, free=free)

        monkeypatch.setattr(shutil, "disk_usage", disk_usage)
        monkeypatch.setattr(storage_limit, "_one_disk_behind", lambda _folder, _data_dir: True)
        if request.param == "a-container-on-one-disk":
            another_device(monkeypatch, work)

    return install


def lacking(instance, *, spare: int) -> int:
    """What a disk with ``spare`` lacks, by the estimate the start uses."""
    needed = restore_room.one_disk_needs(instance.root, instance.stage_id)
    return needed - (archive._database_bytes(instance.root) + archive._SPACE_MARGIN + spare)


OUTCOMES = [
    # who confirmed, the yes, the rules, the size of each of the three backups against what is missing, then the outcome
    pytest.param("admin", True, None, 1.0, ("applied", None, None), [True, True, False], id="a-yes-enough"),
    pytest.param("admin", True, None, 0.4, ("applied", None, None), [False, False, False], id="a-yes-for-all-three"),
    pytest.param("admin", True, None, 0.3, ("rolled_back", "allowed_backups_not_enough", None), [True, True, True], id="a-yes-not-enough"),
    pytest.param("admin", False, None, 1.0, ("pending", None, "no_space"), [True, True, True], id="no-yes"),
    pytest.param("admin", False, 15, 1.0, ("applied", None, None), [True, True, False], id="the-rules-enough"),
    pytest.param("admin", False, 15, 0.4, ("pending", None, "no_space"), [True, True, True], id="the-rules-not-enough"),
    pytest.param("panel", False, 15, 1.0, ("pending", None, "no_space"), [True, True, True], id="a-panel"),
]


@pytest.mark.parametrize(("via", "yes", "days", "share", "outcome", "stay"), OUTCOMES)
def test_on_one_disk_the_archive_is_tried_then_the_backups_make_the_room(tmp_path, databases, checked, one_disk, monkeypatch, via, yes, days, share, outcome, stay):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    roomy = shutil.disk_usage
    one_disk(instance.root, spare=-1)
    size = math.ceil(lacking(instance, spare=-1) * share)
    monkeypatch.setattr(shutil, "disk_usage", roomy)  # the disk fills after the confirmation
    planted = [plant(instance.root, age, now=instance.confirm_at, size=size) for age in (1, 20, 40)]
    apply.confirm_restore(instance.stage_id, confirmed_by="x", confirmed_via=via, allow_removing_backups=list(ids(*planted)) if yes else None, data_dir=instance.root, now=instance.confirm_at)
    one_disk(instance.root, spare=-1)
    if days is not None:
        rules(monkeypatch, max_days=days)
    state = start(instance)
    assert (state.status, state.reason, state.waiting) == outcome, f"{state}"
    assert (left(instance, planted), state.removed_backups) == (stay, stay.count(False))
    if state.status != "applied":
        assert state.missing_bytes > 0
        replace_cases.assert_back_as_before(instance)
    print_success(f"{via}, yes {yes}, rules {days}, {share}: {state.status}")


def test_on_one_disk_nothing_goes_while_the_archive_fits(tmp_path, databases, checked, one_disk):
    """The estimate says that it may not fit; the archive, compressed, does: the yes was for nothing, and nothing goes."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    one_disk(instance.root, spare=0)
    total, database = restore_room._copy_bytes(instance.root, instance.stage_id)
    # Room for the restored data too: in a container it is written beside the archive.
    spare = max(archive._database_bytes(instance.root) * 9 // 10, storage_limit.restored_growth(instance.root, total, restored_database_bytes=database))
    one_disk(instance.root, spare=spare)
    assert lacking(instance, spare=spare) > 0, "precondition: by the estimate it may not fit"
    state = start(instance)
    assert (state.status, state.removed_backups, left(instance, planted)) == ("applied", 0, [True, True, True]), f"{state}"
    print_success("tried first: it fits")


@pytest.mark.parametrize("again", [True, False])
def test_on_one_disk_a_room_that_came_back_is_tried_again_with_nothing_removed(tmp_path, databases, checked, monkeypatch, again):
    """Another program filled the disk while the archive was built. Whatever the second try does, no backup goes; and a
    restore stopped twice waits, since nobody asked the backups for anything."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    monkeypatch.setattr(storage_limit, "_one_disk_behind", lambda _folder, _data_dir: True)
    real, tries = jobs.build_archive, []

    def build(*args, **kwargs):
        tries.append(1)
        if len(tries) == 1 or not again:
            raise BackupNoSpaceError(3000, 1500)
        return real(*args, **kwargs)

    monkeypatch.setattr(jobs, "build_archive", build)
    state = start(instance)
    assert (state.status, state.waiting, state.reason, len(tries)) == (("applied", None, None, 2) if again else ("pending", "no_space", None, 2)), f"{state}"
    assert left(instance, planted) == [True, True, True]
    print_success(f"room again: tried twice, {state.status}")


@pytest.mark.parametrize("yes", [True, False])
def test_on_one_disk_the_second_try_can_fail_too_and_the_backups_that_went_are_told(tmp_path, databases, checked, one_disk, monkeypatch, yes):
    """Another program takes the room the backups gave. With a yes the restore ends there, with the rules it waits: the data
    as before, the backups that went counted, and the reminder on when no sound one is left."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    old = plant(instance.root, 40, now=instance.confirm_at, size=100 * MIB)
    latest = None if yes else plant(instance.root, 1, now=instance.confirm_at)
    if yes:
        allow(instance, old)
    else:
        replace_cases.confirm(instance)
        rules(monkeypatch, max_days=15)
    one_disk(instance.root, spare=-1)
    real, tries = jobs.build_archive, []

    def build(*args, **kwargs):
        tries.append(1)
        if len(tries) == 2:
            raise BackupNoSpaceError(3000, 1500)
        return real(*args, **kwargs)

    monkeypatch.setattr(jobs, "build_archive", build)
    state = start(instance)
    assert (state.status, state.reason, state.waiting) == (("rolled_back", restore_room.ALLOWED_NOT_ENOUGH, None) if yes else ("pending", None, "no_space")), f"{state}"
    assert (len(tries), state.removed_backups, left(instance, [old])) == (2, 1, [False])
    assert state.missing_bytes is None, "what the other program took is not known"
    reminded = last_backup.read(instance.root)
    assert (reminded is not None and reminded.removed_by_restore_at is not None) == (latest is None)
    replace_cases.assert_back_as_before(instance)
    print_success(f"second try failed: {state.status}")


def test_two_disks_taken_for_one_lose_one_backup_at_most(tmp_path, databases, checked, volume, monkeypatch):
    """Two disks of one size, equally free: the first backup that goes gives the work folder nothing, so no other goes."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=0)
    monkeypatch.setattr(storage_limit, "_one_disk_behind", lambda _folder, _data_dir: True)
    needed, kept = restore_room.one_disk_needs(instance.root, instance.stage_id), weight("backups/librefolio-backup-*/*.zip", instance.root)
    work = work_jobs_dir(instance.root).parent.resolve()

    def disk_usage(path):
        free = 1000 if under(path, work) else needed - 5 * MIB + kept - weight("backups/librefolio-backup-*/*.zip", instance.root)
        return SimpleNamespace(total=1 << 41, used=(1 << 41) - free, free=free)

    monkeypatch.setattr(shutil, "disk_usage", disk_usage)
    monkeypatch.setattr(restore_room, "_free_at", lambda folder: disk_usage(folder).free)
    state = start(instance)
    assert (state.status, state.reason, state.removed_backups, left(instance, planted)) == ("rolled_back", restore_room.ALLOWED_NOT_ENOUGH, 1, [True, True, False]), f"{state}"
    replace_cases.assert_back_as_before(instance)
    print_success("not one disk after all: no other goes")


def test_the_disks_told_apart(tmp_path):
    root = retention_cases.data_root(tmp_path)
    (tmp_path / "beside").mkdir()
    assert storage_limit._one_disk_behind(tmp_path / "beside", root), "the same disk"
    assert not storage_limit._one_disk_behind(Path("/proc"), root)
    assert not storage_limit._one_disk_behind(tmp_path / "nowhere", root), "what cannot be asked is another disk"
    print_success("one disk, or two")


# =====================================================================================================================
# (e) What goes wrong
# =====================================================================================================================


def test_an_approved_backup_already_gone_is_no_error(tmp_path, databases, checked, volume):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    shutil.rmtree(planted[2].folder)
    volume(instance.root, short=MIB)
    state = start(instance)
    assert (state.status, left(instance, planted)) == ("applied", [True, False, False]), f"the next oldest goes: {state}"
    print_success("already gone: the others are enough")


def test_a_kept_backup_with_a_damaged_state_does_not_stop_the_start(tmp_path, databases, checked, volume):
    """Its state is still JSON, with a field of a type no state has: it is left out and stays, the start goes on."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, planted[2])
    state_file = planted[1].folder / "state.json"
    state_file.write_text(json.dumps({**json.loads(state_file.read_text(encoding="utf-8")), "file_name": 5}), encoding="utf-8")
    volume(instance.root, short=MIB)
    state = start(instance)
    assert (state.status, state.removed_backups, left(instance, planted)) == ("applied", 1, [True, True, False]), f"{state}"
    print_success("the restore is applied, the damaged backup is still there")


def test_a_start_killed_after_the_removal_is_finished_by_the_next(tmp_path, databases, checked, volume, monkeypatch):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=MIB)
    real = retention.remove_for_restore

    def killed(item):
        real(item)
        raise replace_cases._Crash

    monkeypatch.setattr(retention, "remove_for_restore", killed)
    with pytest.raises(replace_cases._Crash):
        start(instance)
    assert left(instance, planted) == [True, True, False], "precondition: one was removed"
    assert apply.read_restore(instance.root).removed_backups == 1, "recorded before it went"
    monkeypatch.setattr(retention, "remove_for_restore", real)
    state = start(instance, pid=1)
    assert (state.status, state.removed_backups, left(instance, planted)) == ("applied", 1, [True, True, False]), f"{state}"
    print_success("killed after the removal: the next start goes on, and still says one went")


@pytest.mark.parametrize("stuck", ["one", "all"])
def test_a_backup_that_cannot_be_removed(tmp_path, databases, checked, volume, monkeypatch, stuck):
    """The next one goes in its place; when none is left and the room is still short, the restore is rolled back, and its
    state says how many went."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=3 * MIB if stuck == "one" else 5 * MIB)
    real = shutil.rmtree

    def rmtree(path, *args, **kwargs):
        if Path(path) == planted[2].folder:
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES))
        return real(path, *args, **kwargs)

    monkeypatch.setattr(shutil, "rmtree", rmtree)
    state = start(instance)
    assert left(instance, planted) == [False, False, True]
    if stuck == "one":
        assert (state.status, state.removed_backups, state.stuck_backups) == ("applied", 2, []), f"{state}"
    else:
        assert (state.status, state.reason, state.removed_backups, state.missing_bytes) == ("rolled_back", restore_room.ALLOWED_NOT_ENOUGH, 2, MIB), f"{state}"
        assert state.stuck_backups == list(ids(planted[2])), "the state names it"
        replace_cases.assert_back_as_before(instance)
    print_success(f"cannot be removed ({stuck}): {state.status}")


@pytest.mark.skipif(os.geteuid() == 0, reason="root writes everywhere")
@pytest.mark.parametrize(("short", "yes", "outcome", "missing", "named"), [(5, True, ("rolled_back", None), 1, True), (7, True, ("rolled_back", None), 1, False), (5, False, ("pending", "no_space"), 5, False)])
def test_nothing_goes_when_a_folder_nobody_can_write_makes_it_useless(tmp_path, databases, checked, volume, short, yes, outcome, missing, named):
    """Asked before the first one goes. Not even all of them enough: the room is too little, whoever can be removed."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    if yes:
        allow(instance, *planted)
    else:
        replace_cases.confirm(instance)
    volume(instance.root, short=short * MIB)
    planted[2].folder.chmod(0o500)
    try:
        state = start(instance)
    finally:
        planted[2].folder.chmod(0o700)
    assert (state.status, state.waiting) == outcome and left(instance, planted) == [True, True, True], f"{state}"
    assert (state.removed_backups, state.missing_bytes) == (0, missing * MIB), f"{state}"
    assert state.stuck_backups == (list(ids(planted[2])) if named else []), f"{state}"
    replace_cases.assert_back_as_before(instance)
    print_success(f"{short} MiB short, yes {yes}: nothing removed in vain")


def test_a_work_folder_without_room_removes_nothing_and_waits_even_with_a_yes(tmp_path, databases, checked, volume, monkeypatch):
    """The archive's weight is not known yet: no backup goes for it, and «the approved ones are not enough» would be false."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=MIB)

    def short(*_args, **_kwargs):
        raise BackupNoSpaceError(3000, 1500)

    monkeypatch.setattr(jobs, "build_archive", short)
    state = start(instance)
    assert (state.status, state.waiting, state.reason) == ("pending", "no_space", None), f"{state}"
    assert left(instance, planted) == [True, True, True]
    print_success("work folder full: nothing removed, the restore waits")


def test_a_restore_that_waited_forgets_what_it_lacked_once_applied(tmp_path, databases, checked, volume):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    replace_cases.confirm(instance)
    world = volume(instance.root, short=MIB)
    assert start(instance).missing_bytes == MIB
    world.short = 0
    state = start(instance, pid=1)
    assert (state.status, state.missing_bytes, state.needed_bytes) == ("applied", None, None), f"{state}"
    print_success("applied: nothing missing any more")


def waiting_room(instance, **options) -> tuple:
    room = restore_room.waiting_room(instance.root, apply.read_restore(instance.root), now=instance.applied_at, **options)
    return None if room is None else (room.remedy, room.missing_bytes, room.backups)


def test_what_a_waiting_restore_is_said_to_need_is_what_the_next_start_needs(tmp_path, databases, checked, volume, monkeypatch):
    """One byte less than what is said, and the start leaves it waiting; that many, and it applies it."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    replace_cases.confirm(instance)
    rules(monkeypatch)
    world = volume(instance.root, short=5 * MIB)
    world.between = True
    start(instance)
    remedy, missing, backups = waiting_room(instance)
    assert (remedy, missing, backups) == ("free_space", 5 * MIB, ()), "no backup kept: none to ask for"
    world.short = 5 * MIB - (missing - 1)
    assert start(instance, pid=1).waiting == "no_space"
    world.short = 5 * MIB - missing
    assert waiting_room(instance)[0] == "restart"
    assert start(instance, pid=2).status == "applied"
    print_success("the room said is the room needed")


def test_the_yes_given_to_a_waiting_restore_lets_the_next_start_apply_it(tmp_path, databases, checked, volume, monkeypatch):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    replace_cases.confirm(instance)
    rules(monkeypatch)
    volume(instance.root, short=3 * MIB).between = True
    assert start(instance).waiting == "no_space"
    remedy, missing, backups = waiting_room(instance)
    assert (remedy, missing, backups) == ("allow_removing_backups", 3 * MIB, ids(*planted[1:]))
    state = apply.allow_removing_backups(backups, data_dir=instance.root, now=instance.applied_at)
    assert (state.waiting, state.allow_removing_backups, state.allowed_at) == ("no_space", list(backups), instance.applied_at)
    assert waiting_room(instance) == ("restart", 0, backups)
    state = start(instance, pid=1)
    assert (state.status, state.removed_backups, left(instance, planted)) == ("applied", 2, [True, False, False]), f"{state}"
    print_success("asked, allowed, applied")


@pytest.mark.parametrize(
    ("short", "yes", "later", "said"),
    [
        pytest.param(3 * MIB, False, None, ("allow_removing_backups", 3 * MIB, False, [1, 2]), id="only-with-a-yes"),
        pytest.param(7 * MIB, False, None, ("free_space", 7 * MIB, False, []), id="not-even-all-of-them"),
        pytest.param(3 * MIB, False, 0, ("restart", 0, False, []), id="room-now"),
        pytest.param(3 * MIB, True, None, ("restart", 0, True, [1, 2]), id="allowed"),
        pytest.param(3 * MIB, True, 5 * MIB, ("free_space", MIB, True, [1, 2]), id="allowed-no-longer-enough"),
    ],
)
def test_the_app_is_told_what_a_waiting_restore_needs(tmp_path, databases, checked, volume, monkeypatch, short, yes, later, said):
    """The administrator's status: what to do, how much to free, whether the yes was given, which backups; the holder of a
    restart's ticket has no session: what to do and how much, no backup."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    replace_cases.confirm(instance)
    rules(monkeypatch)
    world = volume(instance.root, short=short)
    world.between = True
    assert start(instance).waiting == "no_space"
    if yes:
        apply.allow_removing_backups(ids(*planted[1:]), data_dir=instance.root, now=instance.applied_at)
    if later is not None:
        world.short = later
    remedy, missing, allowed, listed = said
    told = restore_room.told(instance.root, apply.read_restore(instance.root), now=instance.applied_at)
    assert {name: value.model_dump() for name, value in told.items()} == {"space": {"remedy": remedy, "missing_bytes": missing, "allowed": allowed, "backup_ids": list(ids(*(planted[n] for n in listed)))}}
    outside = restore_room.told(instance.root, apply.read_restore(instance.root), named=False, now=instance.applied_at)
    assert {name: value.model_dump() for name, value in outside.items()} == {"space": {"remedy": remedy, "missing_bytes": missing}}
    print_success(f"{remedy}, allowed {allowed}, {len(listed)} listed; no backup without a session")


@pytest.mark.parametrize("named", [True, False], ids=["status", "ticket"])
def test_the_app_is_told_nothing_of_room_when_there_is_nothing_to_tell(tmp_path, databases, checked, volume, monkeypatch, named):
    """No restore, one no start tried, one waiting for something else, one without a measure (the work folder's disk)."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    assert restore_room.told(instance.root, None, named=named) == {}
    replace_cases.confirm(instance)
    assert restore_room.told(instance.root, apply.read_restore(instance.root), named=named) == {}
    volume(instance.root, short=MIB).between = True
    state = start(instance)
    assert state.waiting == "no_space" and restore_room.told(instance.root, state, named=named), "precondition: this one has something to tell"
    for other in ({"waiting": "backup_running"}, {"waiting": "no_space", "needed_bytes": None}):
        assert restore_room.told(instance.root, state.model_copy(update=other), named=named) == {}, f"{other}"
    print_success("nothing told, today's sentence stays")


def test_what_the_rules_take_needs_no_yes(tmp_path, databases, checked, volume, monkeypatch):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    replace_cases.confirm(instance)
    rules(monkeypatch)
    volume(instance.root, short=3 * MIB).between = True
    start(instance)
    rules(monkeypatch, max_days=30)
    assert waiting_room(instance) == ("allow_removing_backups", MIB, ids(*planted[1:])), "the rules make a part of the room"
    rules(monkeypatch, max_days=15)
    assert waiting_room(instance) == ("restart", 0, ()), "the rules changed meanwhile: they are enough"
    print_success("the rules counted, never asked")


def test_a_yes_for_a_restore_no_start_tried_yet_goes_by_the_check(tmp_path, databases, checked, apart, monkeypatch):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    old = plant(instance.root, 40, now=instance.confirm_at)
    replace_cases.confirm(instance)
    rules(monkeypatch)
    monkeypatch.setattr(storage_limit, "problem_at_confirmation", lambda *_args, **_kwargs: disk_problem(MIB))
    assert waiting_room(instance) is None, "nothing measured, nothing said to a machine"
    assert waiting_room(instance, estimate=True) == ("allow_removing_backups", MIB, ids(old))
    monkeypatch.setattr(storage_limit, "problem_at_confirmation", lambda *_args, **_kwargs: None)
    assert waiting_room(instance, estimate=True) == ("restart", 0, ())
    print_success("no measure yet: the check's own numbers")


@pytest.mark.parametrize("via", ["admin", "panel"])
def test_a_yes_is_refused_as_at_the_confirmation(tmp_path, databases, checked, via):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    old = plant(instance.root, 5, now=instance.confirm_at)
    with pytest.raises(apply.RestoreNotPendingError):
        apply.allow_removing_backups(ids(old), data_dir=instance.root, now=instance.applied_at)
    apply.confirm_restore(instance.stage_id, confirmed_by="x", confirmed_via=via, data_dir=instance.root, now=instance.confirm_at)
    before = restore_state_path(instance.root).read_bytes()
    with pytest.raises(apply.RestoreBackupsNotRemovableError):
        apply.allow_removing_backups(ids(old) if via == "panel" else ("0" * 32,), data_dir=instance.root, now=instance.applied_at)
    assert restore_state_path(instance.root).read_bytes() == before
    print_success(f"{via}: refused, nothing saved")


def test_a_yes_given_later_for_too_few_is_refused_too(tmp_path, databases, checked, volume, monkeypatch):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    planted = three(instance)
    replace_cases.confirm(instance)
    rules(monkeypatch)
    world = volume(instance.root, short=MIB)
    world.between = True
    assert start(instance).waiting == "no_space"
    backups = waiting_room(instance)[2]
    assert backups == ids(planted[2])
    world.short = 3 * MIB
    before = restore_state_path(instance.root).read_bytes()
    with pytest.raises(apply.RestoreBackupsNotRemovableError, match="no longer enough"):
        apply.allow_removing_backups(backups, data_dir=instance.root, now=instance.applied_at)
    world.short = 6 * MIB + 1
    with pytest.raises(apply.RestoreBackupsNotRemovableError, match="no longer enough"):
        apply.allow_removing_backups(ids(*planted), data_dir=instance.root, now=instance.applied_at)
    assert restore_state_path(instance.root).read_bytes() == before, "nothing saved: a useless yes would roll the restore back"
    world.short = 3 * MIB
    apply.allow_removing_backups(waiting_room(instance)[2], data_dir=instance.root, now=instance.applied_at)
    assert waiting_room(instance)[0] == "restart"
    print_success("the later yes: the list of now")


@pytest.mark.parametrize("later", [False, True], ids=["at-the-confirmation", "later"])
def test_a_room_that_cannot_be_measured_refuses_no_yes(tmp_path, databases, checked, monkeypatch, later):
    """The start measures it anyway."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    old = plant(instance.root, 5, now=instance.confirm_at)
    if later:
        replace_cases.confirm(instance)

    def broken(*_args, **_kwargs):
        raise OSError(errno.EIO, os.strerror(errno.EIO))

    monkeypatch.setattr(restore_room, "missing_by_report", broken)
    state = apply.allow_removing_backups(ids(old), data_dir=instance.root, now=instance.applied_at) if later else allow(instance, old)
    assert state.allow_removing_backups == list(ids(old))
    print_success("not measured: the yes is saved")


def test_on_one_disk_what_is_said_to_be_missing_is_enough_once_freed(tmp_path, databases, checked, one_disk, monkeypatch):
    """There the archive, already built when the room is weighed, is gone at the next start and must fit again."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    replace_cases.confirm(instance)
    rules(monkeypatch)
    spare = -MIB
    for pid in range(12):
        one_disk(instance.root, spare=spare)
        state = start(instance, pid=pid + 100)
        if state.status == "applied":
            break
        remedy, missing, _backups = waiting_room(instance)
        assert (state.waiting, remedy) == ("no_space", "free_space"), f"{state}"
        spare += missing
        assert pid == 0, f"what was said once was not enough: {missing} more"
    assert state.status == "applied"
    print_success("one disk: freed once, applied")


# =====================================================================================================================
# (f) The reminder
# =====================================================================================================================


def reminded(instance):
    """What the reminder says now of the backups a restore removed."""
    due = backup_reminder.read_reminder(instance.root)
    return None if due is None else (due.overdue, due.removed_by_restore)


def counting(instance) -> None:
    last_backup._write(instance.root, last_backup.LastBackup(counting_since=instance.confirm_at - DAY, sound_at=instance.confirm_at - DAY))


@pytest.mark.parametrize("ending", ["applied", "rolled_back"])
def test_a_restore_that_removed_every_backup_reminds_at_once(tmp_path, databases, checked, volume, monkeypatch, ending):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    counting(instance)
    planted = three(instance)
    allow(instance, *planted)
    volume(instance.root, short=5 * MIB)
    assert reminded(instance) == (False, None), "precondition: a backup of yesterday"
    if ending == "rolled_back":

        def full(*_args, **_kwargs):
            raise BackupNoSpaceError(3000, 1500, disk="volume")

        monkeypatch.setattr(jobs, "_place_on_volume", full)
    boot = base.never_ran(apply)
    assert apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at).status == ending
    apply.finish_pending_restore(instance.root, boot=boot, now=instance.committed_at)
    assert reminded(instance) == (True, "all"), "no backup left: said at once, not after a month"
    first = backup_reminder.read_reminder(instance.root).event
    apply.finish_pending_restore(instance.root, boot=base.never_ran(apply, 1), now=instance.committed_at + DAY)
    assert backup_reminder.read_reminder(instance.root).event == first, "a later start is not another reminder"
    print_success(f"{ending}: reminded at once")


def test_the_safety_backup_of_the_restore_is_not_one_left(tmp_path, databases, checked, volume):
    """Between the start and its commit, and after a restore rolled back, the safety backup is still there: not a backup
    the administrator has, so the reminder says that every one went."""
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    counting(instance)
    allow(instance, *three(instance))
    volume(instance.root, short=5 * MIB)
    assert apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at).status == "applied"
    assert [item.job.origin for item in retention.list_kept(instance.root)] == ["pre-restore"], "precondition: only the safety backup"
    assert reminded(instance) == (True, "all")
    print_success("before the commit: every backup went")


@pytest.mark.parametrize("broken", ["the_file", "the_listing"])
def test_a_reminder_that_cannot_be_written_never_costs_the_restore(tmp_path, databases, checked, volume, monkeypatch, broken):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    counting(instance)
    allow(instance, *three(instance))
    volume(instance.root, short=5 * MIB)

    def refused(*_args, **_kwargs):
        raise OSError(5, "Input/output error")

    if broken == "the_file":
        monkeypatch.setattr(last_backup, "write_private_atomic", refused)
    else:
        real, gone = retention.remove_for_restore, []

        def remove(item):
            gone.append(item)
            if len(gone) == 3:
                monkeypatch.setattr(restore_room, "_removable", refused)
            return real(item)

        monkeypatch.setattr(retention, "remove_for_restore", remove)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.removed_backups) == ("applied", 3)
    print_success(f"{broken}: applied all the same")


def test_a_safety_backup_that_fails_after_the_removal_keeps_the_count(tmp_path, databases, checked, volume, monkeypatch):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    counting(instance)
    allow(instance, *three(instance))
    volume(instance.root, short=5 * MIB)

    def broken_disk(*_args, **_kwargs):
        raise OSError(5, "Input/output error")

    monkeypatch.setattr(jobs, "_place_on_volume", broken_disk)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.reason, state.removed_backups) == ("rolled_back", "swap_failed", 3), "the state says that backups went"
    assert reminded(instance) == (True, "all")
    print_success("failed after the removal: counted, and reminded")


def test_the_age_stays_that_of_the_last_sound_backup():
    made = NOW - 10 * DAY
    due = backup_reminder.reminder(last_backup.LastBackup(counting_since=made, sound_at=made, removed_by_restore_at=NOW), NOW + DAY)
    assert (due.overdue, due.last_backup_at, due.days_ago) == (True, made, 11)
    print_success("the age: from the backup, not from the removal")


def test_a_sound_backup_left_or_none_before_reminds_of_nothing(tmp_path, databases, checked, volume):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    counting(instance)
    allow(instance, *three(instance))
    volume(instance.root, short=MIB)
    start(instance)
    assert reminded(instance) == (False, None), "two sound ones are left"
    none = replace_cases.build(tmp_path / "none", databases, checked)
    counting(none)
    replace_cases.confirm(none)
    start(none)
    assert reminded(none) == (False, None), "there was none to remove"
    print_success("a sound one left, or none before: no reminder")


def test_only_a_damaged_backup_left_reminds_and_says_so_until_the_next_sound_one(tmp_path, databases, checked, volume):
    instance = replace_cases.build(tmp_path / "instance", databases, checked)
    counting(instance)
    plant(instance.root, 1, now=instance.confirm_at, damaged=True)
    allow(instance, plant(instance.root, 20, now=instance.confirm_at))
    volume(instance.root, short=MIB)
    start(instance)
    assert reminded(instance) == (True, "unsound_left")
    with last_backup.recorded(instance.root, "ui", instance.committed_at, ("database_integrity",)):
        pass
    assert reminded(instance) == (True, "unsound_left"), "a damaged backup is not one to rely on"
    with last_backup.recorded(instance.root, "ui", datetime.now(UTC), ()):
        pass
    assert reminded(instance) == (False, None), "a sound backup ends it"
    print_success("a damaged one left: reminded, until a sound backup")


def test_a_file_written_before_still_reads(tmp_path):
    root = retention_cases.data_root(tmp_path)
    last_backup._write(root, last_backup.LastBackup(counting_since=NOW, sound_at=NOW))
    path = last_backup.last_backup_path(root)
    document = json.loads(path.read_text())
    assert document.pop("removed_by_restore_at") is None
    path.write_text(json.dumps(document))
    assert last_backup.read(root) == last_backup.LastBackup(counting_since=NOW, sound_at=NOW, removed_by_restore_at=None)
    print_success("the file of before: read")


# =====================================================================================================================
# (g) What it reads
# =====================================================================================================================


def set_rule(root: Path, key: str, value: str) -> None:
    """The row ``key`` of the settings of ``root``'s database, saved by an administrator."""
    with closing(sqlite3.connect(root / DATABASE_ENTRY)) as connection, connection:
        connection.execute("DELETE FROM global_settings WHERE key = ?", (key,))
        connection.execute("INSERT INTO global_settings (key, value, value_type, updated_at, updated_by_user_id) VALUES (?, ?, 'int', '2026-12-01 00:00:00', 1)", (key, value))


@pytest.mark.parametrize("stopped", [False, True])
def test_the_rules_are_those_of_the_data_directory_and_nothing_is_written_beside_them(tmp_path, databases, checked, stopped):
    root = replace_cases.build(tmp_path / "instance", databases, checked).root
    assert retention.policy_of_data_dir(root, stopped=stopped) == OFF
    set_rule(root, "backup_cleanup_max_mb", "100")
    set_rule(root, "backup_cleanup_max_days", "15")
    before = sorted(path.name for path in (root / "sqlite").iterdir())
    assert retention.policy_of_data_dir(root, stopped=stopped) == CleanupPolicy(max_mb=100, max_days=15)
    if not stopped:
        assert sorted(path.name for path in (root / "sqlite").iterdir()) == before
    (root / DATABASE_ENTRY).write_bytes(b"not a database")
    assert retention.policy_of_data_dir(root, stopped=stopped) == OFF, "rules that cannot be read remove nothing"
    assert retention.policy_of_data_dir(tmp_path / "nowhere", stopped=stopped) == OFF
    print_success(f"stopped={stopped}: the rules of that database, off when it cannot be read")


def test_the_growth_of_the_restored_data_is_the_forecasts_without_the_safety_backup(tmp_path, databases, checked, monkeypatch):
    root = replace_cases.build(tmp_path / "instance", databases, checked).root
    monkeypatch.setattr(storage_limit, "copy_on_volume", lambda _data_dir: False)
    monkeypatch.setattr(storage_limit, "_one_disk_behind", lambda _folder, _data_dir: False)
    usage = storage_limit._usage(root)
    database, total = usage.database_bytes + 3 * MIB, usage.database_bytes + 3 * MIB + usage.uploads_bytes + usage.broker_reports_bytes + 2 * MIB
    assert storage_limit.restored_growth(root, total, restored_database_bytes=database) == 5 * MIB
    assert storage_limit.restore_disk_growth(root, usage, total, restored_database_bytes=database) == 5 * MIB + storage_limit.safety_backup_estimate(root)
    print_success("the growth: 3 of database, 2 of files")
