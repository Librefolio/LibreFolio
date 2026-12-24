"""The space limit, applied (release 1.3, lot C8): ``services/platform/storage_limit.py`` and its use by the manual backup.

The limit (``storage_limit_mb``, or ``LIBREFOLIO_STORAGE_LIMIT_MB``) was only drawn on the space bar; now it stops what adds
data (developer decision, 06/11/2026). What this suite pins:

(a) ``judge(limit_mb, used, required, free)`` (pure): ``required`` up to the limit, boundary included, is fine; past it a
    ``StorageLimitProblem`` with ``reason`` ``"limit"``, ``required_mb`` (whole megabytes, rounded up, at least 1) and
    ``disk_missing_bytes``. CLD-3a (release 1.5): the real disk is judged too, also below the limit and without one (``None``
    or 0): a write may never leave less than the fixed reserve free (``DISK_RESERVE_BYTES`` = ``disk_reserve_bytes()`` =
    64 MiB), so ``disk_missing_bytes`` = growth + 64 MiB − free, never negative, 0 when the volume cannot be asked or the
    data does not grow. Within the limit (or with none) a disk that lacks room is a problem with ``reason`` ``"disk"``
    (``limit_mb`` ``None`` without a limit). The boundaries of two small volumes as measured (1 GB: 907 MiB free when
    empty, limit 810 MiB; 2 GB: 1875 MiB free, limit 1717 MiB): the limit refuses first; without it the disk
    refuses past 907 − 64 = 843 MiB and 1875 − 64 = 1811 MiB of data.
(b) ``problem_for_added``, ``problem_for_total``, ``judge_restore``, ``problem_after_restore`` and
    ``problem_at_confirmation`` over a real data directory: without a limit (or with a limit that cannot be read, which
    ``read_limit`` answers as none) only the disk refuses; an addition that passes the limit is a problem with the space
    used now. ``with_storage_limit`` adds the blocker ``storage_limit`` for either reason and records ``storage_reason``.
(c) ``backup_estimate_bytes``: the database, the uploaded files and the broker reports, never the backups, the logs or the
    rest; with a margin (L10) that keeps it above a real archive of files that do not compress.
(d) ``storage_limit_detail``: the 507 body, a stable ``storage_limit_exceeded`` code, the ``reason`` and the numbers
    (``limit_mb`` ``None`` for a disk without a limit).
(e) the backup started by hand (``job_views.start_job("ui")``): fits, nothing happens; passes the limit, the clean-up runs
    first and, if that makes room, the backup starts; if it does not, 507 ``storage_limit_exceeded`` and nothing starts. A
    disk that lacks room by the estimate never refuses it nor cleans up: it starts, and its real size decides (L6). The
    backups of a hosting panel and of the command line (``panel``, ``cli``) are never asked.

How: data directories under ``tmp_path``; ``read_limit`` and ``shutil.disk_usage`` replaced; ``jobs.start_backup`` and the
clean-up replaced by recorders. Isolation: pure. No lane database, no server, no network.
"""

from __future__ import annotations

import math
import os
import shutil
import sqlite3
from collections import namedtuple
from contextlib import closing
from pathlib import Path

import pytest
from fastapi import HTTPException

from backend.app.api.v1.backup import job_views
from backend.app.config.backup import STORAGE_LIMIT_VARIABLE
from backend.app.db.models import GlobalSetting
from backend.app.services.platform import storage_limit, storage_usage
from backend.app.services.platform.instance_backup import replace as restore_replace
from backend.app.services.platform.storage_limit import BYTES_PER_MB, StorageLimitProblem, judge
from backend.test_scripts.test_utils import print_section, print_success

MB = BYTES_PER_MB
KEY = "storage_limit_mb"
DiskUsage = namedtuple("DiskUsage", "total used free")
#: CLD-3a: the free space a write may never take the disk below (developer decision, 21/12/2026).
RESERVE = 64 * MB
#: Two small volumes as measured: (name, total, free when empty, limit in MiB).
VOLUMES = [("1 GB", int(973.7 * MB), 907 * MB, 810), ("2 GB", 1981 * MB, 1875 * MB, 1717)]


def _margin(entries: list[str], content: int) -> int:
    """What the estimate adds to the ``content`` of an archive of ``entries``: 512 bytes and four times its name for each,
    a thousandth of the content, 64 KiB."""
    return sum(512 + 4 * len(entry.encode()) for entry in entries) + math.ceil(content / 1000) + 64 * 1024


#: The margin of the estimate for ``data_dir``'s 8 MB: the database, one upload, one report.
MARGIN = _margin(["sqlite/app.db", "custom-uploads/a.bin", "broker_reports/uploaded/r.csv"], 8 * MB)
#: The most the safety backup of ``data_dir`` can weigh.
SAFETY = 8 * MB + MARGIN


def _write(path: Path, size: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)


def _database(path: Path, size: int) -> None:
    """A real SQLite database of ``size`` bytes (to the page) holding the table of the global settings, whose row
    ``storage_limit_mb`` is ``0``: what a restore check reads the limit from."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute(f'CREATE TABLE "{GlobalSetting.__tablename__}" (key TEXT PRIMARY KEY, value TEXT)')
        connection.execute(f'INSERT INTO "{GlobalSetting.__tablename__}" VALUES (?, ?)', (KEY, "0"))
        connection.execute("CREATE TABLE pad (blob BLOB)")
        connection.execute("INSERT INTO pad VALUES (zeroblob(?))", (size - 3 * 4096,))
        connection.commit()


def _stored(data_dir: Path, value: str | None) -> None:
    """The row ``storage_limit_mb`` of ``data_dir``'s database: ``value``, or no row for None (the size does not change)."""
    with closing(sqlite3.connect(data_dir / "sqlite" / "app.db")) as connection:
        connection.execute(f'DELETE FROM "{GlobalSetting.__tablename__}" WHERE key = ?', (KEY,))
        if value is not None:
            connection.execute(f'INSERT INTO "{GlobalSetting.__tablename__}" VALUES (?, ?)', (KEY, value))
        connection.commit()


@pytest.fixture
def data_dir(tmp_path, monkeypatch) -> Path:
    """A data directory of 10 MB: 4 of database (a real one), 3 of uploads, 1 of reports, 2 of backups. Plenty of disk.
    A check's copy waits on another disk (the work folder on the machine's disk, the data on a volume), whatever disk
    this machine's temporary folder is on; a test of a copy on the volume says so."""
    root = tmp_path / "data"
    _database(root / "sqlite" / "app.db", 4 * MB)
    database = (root / "sqlite" / "app.db").stat().st_size
    _write(root / "custom-uploads" / "a.bin", 7 * MB - database)
    _write(root / "broker_reports" / "uploaded" / "r.csv", 1 * MB)
    _write(root / "backups" / "b" / "b.zip", 2 * MB)
    monkeypatch.setattr(shutil, "disk_usage", lambda _path: DiskUsage(1000 * MB, 100 * MB, 900 * MB))
    monkeypatch.delenv(STORAGE_LIMIT_VARIABLE, raising=False)
    monkeypatch.setattr(storage_limit, "copy_on_volume", lambda _data_dir: False)
    monkeypatch.setattr(storage_limit, "_one_disk_behind", lambda _folder, _data_dir: False)
    return root


def _limit(monkeypatch, limit_mb: int | None) -> None:
    monkeypatch.setattr(storage_usage, "read_limit", lambda: (limit_mb, False))


# =====================================================================================================================
# (a) judge
# =====================================================================================================================


def test_the_disk_reserve_is_a_fixed_64_mib():
    """(a) CLD-3a: the reserve is one fixed size, whatever the volume: 64 MiB."""
    print_section("disk_reserve_bytes")
    assert storage_limit.DISK_RESERVE_BYTES == RESERVE
    assert storage_limit.disk_reserve_bytes() == RESERVE
    print_success("64 MiB")


@pytest.mark.parametrize("limit_mb", [None, 0])
def test_no_limit_never_refuses_while_the_disk_has_room(limit_mb):
    """(a) No limit, or 0, never refuses on a limit: with the growth and the reserve free on the disk, or a volume that cannot
    be asked, nothing is a problem whatever the data would take."""
    print_section("judge: no limit, room on the disk")
    assert judge(limit_mb, 10 * MB, 10_000 * MB, 20_000 * MB) is None
    assert judge(limit_mb, 10 * MB, 10_000 * MB, None) is None, "a volume that cannot be asked refuses nothing"
    print_success("no limit never refuses while the disk has room")


@pytest.mark.parametrize("limit_mb", [None, 0])
def test_no_limit_refuses_a_write_that_would_leave_less_than_the_reserve_free(limit_mb):
    """(a) CLD-3a: without a limit the disk speaks. 100 MB on a disk with 164 MB free leaves exactly the reserve: fine; one
    byte more is a problem with ``reason`` ``"disk"``, no limit (``limit_mb`` ``None``) and 1 byte missing."""
    print_section("judge: no limit, the reserve")
    assert judge(limit_mb, 0, 100 * MB, 100 * MB + RESERVE) is None
    problem = judge(limit_mb, 0, 100 * MB + 1, 100 * MB + RESERVE)
    assert problem is not None
    assert (problem.reason, problem.limit_mb, problem.used_bytes, problem.required_bytes, problem.disk_missing_bytes) == ("disk", None, 0, 100 * MB + 1, 1)
    print_success("the reserve is kept free, to the byte")


def test_data_that_does_not_grow_is_never_a_disk_problem():
    """(a) A disk already full refuses nothing that does not grow the data: the same size, or less."""
    print_section("judge: no growth")
    assert judge(None, 100 * MB, 100 * MB, 0) is None
    assert judge(None, 150 * MB, 120 * MB, 0) is None
    assert judge(1000, 150 * MB, 120 * MB, 0) is None, "within the limit, shrinking: nothing"
    print_success("no growth, no disk problem")


def test_within_the_limit_a_disk_without_room_is_a_disk_problem():
    """(a) CLD-3a: a limit of 1000 MB, 150 MB needed, but the disk has 30 MB free for 100 MB of growth: ``reason`` ``"disk"``,
    the limit kept, 100 + 64 − 30 = 134 MB missing, and the lock carried."""
    print_section("judge: under the limit, the disk lacks room")
    problem = judge(1000, 50 * MB, 150 * MB, 30 * MB, locked=True)
    assert problem is not None
    assert (problem.reason, problem.limit_mb, problem.disk_missing_bytes, problem.required_mb, problem.limit_locked) == ("disk", 1000, 134 * MB, 150, True)
    print_success("disk: 134 MB missing, the limit kept")


def test_past_the_limit_is_a_limit_problem_with_the_disk_still_reported():
    """(a) Past the limit the reason is ``"limit"`` even when the disk lacks room too; the room missing counts the reserve."""
    print_section("judge: over the limit and the disk")
    problem = judge(100, 50 * MB, 150 * MB, 30 * MB)
    assert problem is not None
    assert (problem.reason, problem.limit_mb, problem.disk_missing_bytes) == ("limit", 100, 134 * MB)
    print_success("limit first, the disk reported")


@pytest.mark.parametrize(("name", "total", "empty_free", "plan_mb"), VOLUMES, ids=[volume[0] for volume in VOLUMES])
def test_the_volumes_of_the_hosting_service_the_limit_refuses_first_the_disk_without_it(name, total, empty_free, plan_mb):
    """(a) CLD-3a on two small volumes as measured: with ``used`` of data the disk has ``free when empty −
    used`` free. With the limit, data up to the limit is fine and one byte past it is ``"limit"`` (the disk would still
    hold it); without a limit, data up to ``free when empty − 64 MiB`` is fine and one byte more is ``"disk"``, 1 byte
    missing."""
    print_section(f"judge: the {name} volume")
    used = 100 * MB
    free = empty_free - used
    assert judge(plan_mb, used, plan_mb * MB, free) is None
    over = judge(plan_mb, used, plan_mb * MB + 1, free)
    assert over is not None
    assert (over.reason, over.limit_mb, over.disk_missing_bytes) == ("limit", plan_mb, 0), f"{name}: the limit refuses before the disk"
    disk_edge = empty_free - RESERVE
    assert judge(None, used, disk_edge, free) is None, f"{name}: {disk_edge // MB} MiB of data leave exactly the reserve"
    full = judge(None, used, disk_edge + 1, free)
    assert full is not None
    assert (full.reason, full.limit_mb, full.disk_missing_bytes) == ("disk", None, 1)
    print_success(f"{name}: limit at {plan_mb} MiB, disk at {disk_edge // MB} MiB")


def test_up_to_the_limit_is_fine_and_one_byte_past_is_not():
    """(a) The limit is inclusive: exactly 100 MB is allowed, one byte more is not."""
    print_section("judge: the boundary")
    assert judge(100, 50 * MB, 100 * MB, 900 * MB) is None
    problem = judge(100, 50 * MB, 100 * MB + 1, 900 * MB)
    assert problem is not None
    assert problem.limit_mb == 100
    assert problem.reason == "limit"
    assert problem.required_mb == 101, "rounded up to whole megabytes: the limit that would allow it"
    print_success("the boundary is inclusive, required_mb is rounded up")


@pytest.mark.parametrize(
    ("used", "required", "free", "missing"),
    [
        (50 * MB, 150 * MB, 900 * MB, 0),
        (50 * MB, 150 * MB, 30 * MB, 134 * MB),
        (50 * MB, 150 * MB, 100 * MB + RESERVE, 0),
        (50 * MB, 150 * MB, 100 * MB + RESERVE - 1, 1),
        (50 * MB, 150 * MB, None, 0),
        (150 * MB, 120 * MB, 0, 0),
    ],
    ids=["disk has room", "disk lacks 134 MB with the reserve", "exactly the reserve left", "one byte into the reserve", "volume cannot be asked", "the data would shrink but still pass the limit"],
)
def test_disk_missing_bytes_is_what_the_volume_lacks_for_the_growth(used, required, free, missing):
    """(a) ``disk_missing_bytes``: the growth and the 64 MiB reserve less the free space, never negative; 0 when unknown or
    when the data shrinks."""
    print_section("judge: the room the disk lacks")
    problem = judge(100, used, required, free)
    assert problem is not None
    assert problem.reason == "limit"
    assert problem.disk_missing_bytes == missing, f"expected {missing}, got {problem.disk_missing_bytes}"
    assert problem.required_mb == math.ceil(required / MB)
    print_success(f"missing {missing}")


def test_required_mb_is_at_least_one():
    """(a) A problem always names a limit of at least 1 MB."""
    assert StorageLimitProblem(limit_mb=1, used_bytes=0, required_bytes=1, disk_missing_bytes=0).required_mb == 1
    assert StorageLimitProblem(limit_mb=1, used_bytes=0, required_bytes=0, disk_missing_bytes=0).required_mb == 1


# =====================================================================================================================
# (b) over a data directory
# =====================================================================================================================


def test_without_a_limit_only_the_disk_refuses_an_addition(data_dir, monkeypatch):
    """(b) ``read_limit`` answers a limit that cannot be read as none: no limit refuses, but the disk does (CLD-3a). 900 MB
    free: up to 900 − 64 = 836 MB added is fine; one byte more is ``"disk"`` with 1 byte missing; 10 000 MB lacks
    10 000 + 64 − 900 = 9164 MB, and ``require_room_for`` raises it."""
    print_section("problem_for_added: no limit, the disk")
    _limit(monkeypatch, None)
    assert storage_limit.problem_for_added(10 * MB, data_dir=data_dir) is None
    assert storage_limit.problem_for_added(900 * MB - RESERVE, data_dir=data_dir) is None, "exactly the reserve left"
    edge = storage_limit.problem_for_added(900 * MB - RESERVE + 1, data_dir=data_dir)
    assert edge is not None
    assert (edge.reason, edge.limit_mb, edge.disk_missing_bytes) == ("disk", None, 1)
    big = storage_limit.problem_for_added(10_000 * MB, data_dir=data_dir)
    assert big is not None
    assert (big.reason, big.limit_mb, big.disk_missing_bytes) == ("disk", None, 9164 * MB)
    storage_limit.require_room_for(10 * MB, data_dir=data_dir)
    with pytest.raises(storage_limit.StorageLimitExceededError) as raised:
        storage_limit.require_room_for(10_000 * MB, data_dir=data_dir)
    assert raised.value.problem.reason == "disk"
    print_success("no limit: the disk refuses past its reserve")


@pytest.mark.parametrize(("name", "total", "empty_free", "plan_mb"), VOLUMES, ids=[volume[0] for volume in VOLUMES])
def test_an_addition_on_the_volumes_of_the_hosting_service(data_dir, monkeypatch, name, total, empty_free, plan_mb):
    """(b) CLD-3a, ``problem_for_added`` on two small volumes, the 10 MB of the data directory on them (free =
    free when empty − 10 MB): with the limit, data up to it is fine and one byte past is ``"limit"``; without a limit,
    data up to free when empty − 64 MiB is fine and one byte past is ``"disk"``, 1 byte missing."""
    print_section(f"problem_for_added: the {name} volume")
    used = 10 * MB
    monkeypatch.setattr(shutil, "disk_usage", lambda _path: DiskUsage(total, total - (empty_free - used), empty_free - used))
    _limit(monkeypatch, plan_mb)
    assert storage_limit.problem_for_added(plan_mb * MB - used, data_dir=data_dir) is None
    over = storage_limit.problem_for_added(plan_mb * MB - used + 1, data_dir=data_dir)
    assert over is not None and (over.reason, over.limit_mb) == ("limit", plan_mb)
    _limit(monkeypatch, None)
    edge = empty_free - RESERVE - used
    assert storage_limit.problem_for_added(edge, data_dir=data_dir) is None, f"{name}: exactly the reserve left"
    full = storage_limit.problem_for_added(edge + 1, data_dir=data_dir)
    assert full is not None
    assert (full.reason, full.limit_mb, full.disk_missing_bytes) == ("disk", None, 1)
    print_success(f"{name}: the limit at {plan_mb} MiB, the disk at {(empty_free - RESERVE) // MB} MiB")


def test_without_a_limit_a_total_and_a_restore_are_judged_on_the_disk(data_dir, monkeypatch):
    """(b) CLD-3a: no early return without a limit. ``problem_for_total``: 10 MB used, 900 free; 500 MB in all is fine,
    10 000 MB lacks 9990 + 64 − 900 = 9154 MB. ``judge_restore`` with no limit, judged at the peak: the 8 MB safety
    backup of the live data, then 900 MB restored in place of those 8 (the copy on another disk), 900 MB of growth:
    900 + 64 − 900 = 64 MB missing, 910 MB at the peak; 500 MB restored is fine."""
    print_section("problem_for_total, judge_restore: no limit, the disk")
    _limit(monkeypatch, None)
    assert storage_limit.problem_for_total(500 * MB, data_dir=data_dir) is None
    total = storage_limit.problem_for_total(10_000 * MB, data_dir=data_dir)
    assert total is not None
    assert (total.reason, total.limit_mb, total.required_bytes, total.disk_missing_bytes) == ("disk", None, 10_000 * MB, 9154 * MB)
    assert storage_limit.judge_restore(None, False, 500 * MB, data_dir) is None
    restore = storage_limit.judge_restore(None, False, 900 * MB, data_dir)
    assert restore is not None
    assert (restore.reason, restore.limit_mb, restore.used_bytes, restore.required_bytes, restore.disk_missing_bytes) == ("disk", None, 10 * MB, 910 * MB + MARGIN, 64 * MB + MARGIN)
    assert storage_limit.judge_restore(0, False, 900 * MB, data_dir) == restore, "0 is no limit: the disk alone speaks"
    print_success("no limit: totals and restores judged on the disk")


def test_a_restore_is_judged_on_the_disk_at_its_peak_with_its_safety_backup(data_dir, monkeypatch):
    """(b) CLD-3c: the 8 MB of live data (database, uploads, reports) are backed up before they are replaced, so the disk
    must hold that safety backup too. 70 MB free: an 8 MB restore leaves the data as large as now, but the safety backup
    leaves 70 − 8 = 62 MB, 2 MB under the reserve. Nothing to protect (an instance awaiting its restore, no account): it
    fits. A copy on another file system adds what the restored data takes past the live (12 − 8 = 4 MB more)."""
    print_section("judge_restore: the peak of a restore")
    _limit(monkeypatch, None)
    monkeypatch.setattr(shutil, "disk_usage", lambda _path: DiskUsage(1000 * MB, 930 * MB, 70 * MB))
    monkeypatch.setattr(storage_limit, "copy_on_volume", lambda _data_dir: True)
    peak = storage_limit.judge_restore(None, False, 8 * MB, data_dir)
    assert peak is not None
    assert (peak.reason, peak.limit_mb, peak.used_bytes, peak.required_bytes, peak.disk_missing_bytes) == ("disk", None, 10 * MB, 10 * MB + SAFETY, 2 * MB + MARGIN)
    _limit(monkeypatch, 100)
    assert storage_limit.judge_restore(100, False, 8 * MB, data_dir).limit_mb == 100, "the limit in force is named, the disk refuses"
    _limit(monkeypatch, None)
    monkeypatch.setattr(storage_limit, "copy_on_volume", lambda _data_dir: False)
    far = storage_limit.judge_restore(None, False, 12 * MB, data_dir)
    assert far is not None and (far.required_bytes, far.disk_missing_bytes) == (22 * MB + MARGIN, 6 * MB + MARGIN), f"8 of safety backup and 4 of growth: {far}"
    # The folders are replaced one by one, the database first: an 8 MB restore that is all database (the files shrink to
    # nothing) leaves the total as it is, but while its database is placed the live files are still there.
    database = (data_dir / "sqlite" / "app.db").stat().st_size
    net = storage_limit.judge_restore(None, False, 8 * MB, data_dir)
    split = storage_limit.judge_restore(None, False, 8 * MB, data_dir, restored_database_bytes=8 * MB)
    assert net is not None and net.required_bytes == 10 * MB + SAFETY, f"the net alone: 8 of safety backup, no growth: {net}"
    assert split is not None and split.required_bytes == 10 * MB + SAFETY + (8 * MB - database), f"the database's own growth counted: {split}"
    monkeypatch.setattr(restore_replace, "nothing_to_protect", lambda _data_dir: True)
    monkeypatch.setattr(storage_limit, "copy_on_volume", lambda _data_dir: True)
    assert storage_limit.judge_restore(None, False, 8 * MB, data_dir) is None, "nothing to protect: no safety backup to hold"
    print_success("peak: 2 MB missing for the safety backup; nothing to protect, it fits")


def test_a_copy_already_on_the_volume_is_not_charged_twice(data_dir, monkeypatch):
    """(b) The copy of a 40 MB restore waits on the volume: its room is already out of the 80 MB free. The peak is the
    8 MB safety backup alone (80 − 8 = 72 MB, above the 64 MB reserve): it fits, though the data grows by 32 MB. A
    limit passed still names how much the disk lacks at the peak."""
    print_section("judge_restore: a copy on the volume")
    _limit(monkeypatch, None)
    monkeypatch.setattr(shutil, "disk_usage", lambda _path: DiskUsage(1000 * MB, 920 * MB, 80 * MB))
    monkeypatch.setattr(storage_limit, "copy_on_volume", lambda _data_dir: True)
    assert storage_limit.judge_restore(None, False, 40 * MB, data_dir) is None, "the copy's room is not charged again"
    over = storage_limit.judge_restore(30, False, 40 * MB, data_dir)
    assert over is not None and (over.reason, over.limit_mb, over.disk_missing_bytes) == ("limit", 30, 0), f"the limit, the disk fits: {over}"
    monkeypatch.setattr(shutil, "disk_usage", lambda _path: DiskUsage(1000 * MB, 930 * MB, 70 * MB))
    both = storage_limit.judge_restore(30, False, 40 * MB, data_dir)
    assert both is not None and (both.reason, both.disk_missing_bytes) == ("limit", 2 * MB + MARGIN), f"the limit, and the 2 MB the peak lacks: {both}"
    print_success("copy on the volume: the peak only; a limit names the disk's lack too")


def test_an_addition_that_passes_the_limit_is_a_problem_with_the_space_used_now(data_dir, monkeypatch):
    """(b) 10 MB used, limit 12: +2 fits, +3 does not, and the problem says what it needs."""
    print_section("problem_for_added: over the limit")
    _limit(monkeypatch, 12)
    assert storage_limit.problem_for_added(2 * MB, data_dir=data_dir) is None
    problem = storage_limit.problem_for_added(3 * MB, data_dir=data_dir)
    assert problem is not None
    assert (problem.limit_mb, problem.used_bytes, problem.required_bytes, problem.required_mb, problem.disk_missing_bytes, problem.reason) == (12, 10 * MB, 13 * MB, 13, 0, "limit")
    with pytest.raises(storage_limit.StorageLimitExceededError) as raised:
        storage_limit.require_room_for(3 * MB, data_dir=data_dir)
    assert raised.value.problem == problem
    print_success("11 MB would pass a limit of 12: refused with 13 MB")


def test_a_total_is_judged_as_it_is_not_added_to_what_is_used(data_dir, monkeypatch):
    """(b) A restore leaves a total: 11 MB passes a limit of 10 even if the data now is 10 MB."""
    print_section("problem_for_total")
    _limit(monkeypatch, 10)
    assert storage_limit.problem_for_total(10 * MB, data_dir=data_dir) is None
    problem = storage_limit.problem_for_total(11 * MB, data_dir=data_dir)
    assert problem is not None and problem.required_mb == 11
    print_success("a total is not summed with the data of now")


def test_a_restore_is_judged_on_what_the_data_will_take_without_its_own_work_folder(data_dir, monkeypatch):
    """(b) The restored data (the copy's database and files) plus what stays (backups, logs, keys), not the ``.restore`` folder
    the restore itself fills (the upload, the copy, the live data set aside: all gone when it ends)."""
    print_section("problem_after_restore")
    _write(data_dir / ".restore" / "stage" / "x" / "copy.bin", 6 * MB)
    _write(data_dir / "logs" / "app.log", 1 * MB)
    _stored(data_dir, "11")
    # stays: backups 2 + logs 1 = 3 MB; restored: 8 MB -> 11 MB: exactly the limit
    limit_mb, locked, problem = storage_limit.problem_after_restore(8 * MB, data_dir=data_dir)
    assert (limit_mb, locked, problem) == (11, False, None)
    limit_mb, locked, problem = storage_limit.problem_after_restore(9 * MB, data_dir=data_dir)
    assert problem is not None
    assert (problem.required_bytes, problem.required_mb, problem.limit_mb) == (12 * MB, 12, 11)
    for none in ("0", None, "not a number"):
        _stored(data_dir, none)
        assert storage_limit.problem_after_restore(100 * MB, data_dir=data_dir) == (None, False, None), f"{none!r} is no limit, and the disk has room"
        limit_mb, locked, problem = storage_limit.problem_after_restore(900 * MB, data_dir=data_dir)
        assert (limit_mb, locked) == (None, False), f"{none!r} is no limit"
        assert problem is not None and (problem.reason, problem.limit_mb) == ("disk", None), f"{none!r}: without a limit the disk still refuses (CLD-3a): {problem}"
    print_success("the work folder of the restore is not counted")


def test_the_confirmation_asks_again_without_the_database(data_dir, monkeypatch):
    """(b) ``problem_at_confirmation``: the limit the check recorded, with the data of now; the variable of the hosting
    provider when it is set; and it never reads the setting (``read_limit``), so a confirmation writes nothing outside ``.restore/``."""
    print_section("problem_at_confirmation")

    def never(*_args, **_kwargs):
        raise AssertionError("the confirmation must not read the database")

    monkeypatch.setattr(storage_usage, "read_limit", never)
    # stays 2 MB (backups); restored 8 MB: 10 MB
    assert storage_limit.problem_at_confirmation(8 * MB, 10, False, data_dir=data_dir) is None
    assert storage_limit.problem_at_confirmation(8 * MB, 9, False, data_dir=data_dir) is not None, "data grew, or the limit is lower than recorded"
    assert storage_limit.problem_at_confirmation(500 * MB, None, False, data_dir=data_dir) is None, "no limit was recorded: none applies, and the disk has room"
    # CLD-3a: no limit, still the disk, at the peak: 8 of safety backup, 900 restored in place of 8, 900 of growth on 900
    # free: 64 MB missing
    disk = storage_limit.problem_at_confirmation(900 * MB, None, False, data_dir=data_dir)
    assert disk is not None and (disk.reason, disk.limit_mb, disk.disk_missing_bytes) == ("disk", None, 64 * MB + MARGIN), f"no limit recorded: the disk still speaks: {disk}"
    monkeypatch.setenv(STORAGE_LIMIT_VARIABLE, "5")
    pinned = storage_limit.problem_at_confirmation(8 * MB, None, False, data_dir=data_dir)
    assert pinned is not None and pinned.limit_locked is True and pinned.limit_mb == 5, "a limit the provider fixes now wins"
    monkeypatch.setenv(STORAGE_LIMIT_VARIABLE, "0")
    assert storage_limit.problem_at_confirmation(8 * MB, 1, False, data_dir=data_dir) is None, "0 from the provider is no limit"
    monkeypatch.setenv(STORAGE_LIMIT_VARIABLE, "not a number")
    assert storage_limit.problem_at_confirmation(8 * MB, 9, False, data_dir=data_dir) is not None, "an unusable variable is ignored: the recorded limit speaks"
    print_success("the recorded limit, the provider's variable, no database")


def test_a_limit_fixed_by_the_hosting_provider_says_so(data_dir, monkeypatch):
    """(b) ``limit_locked``: the administrator cannot raise it, so the message asks the provider."""
    monkeypatch.setattr(storage_usage, "read_limit", lambda: (1, True))
    problem = storage_limit.problem_for_added(MB, data_dir=data_dir)
    assert problem is not None and problem.limit_locked is True
    assert storage_limit.storage_limit_detail(problem)["limit_locked"] is True
    assert problem.reason == "limit"
    print_success("locked is carried")


def test_reading_the_limit_of_a_data_directory_writes_nothing_beside_its_database(data_dir):
    """(b) A restore check on an offline data directory writes nothing outside ``.restore/``: a database with no ``-wal`` file
    is opened immutable, so no ``-shm`` or ``-wal`` appears; a data directory with no database has no limit."""
    print_section("limit_of_data_dir: no files")
    _stored(data_dir, "7")
    before = sorted(path.name for path in (data_dir / "sqlite").iterdir())
    assert storage_limit.limit_of_data_dir(data_dir) == (7, False)
    assert sorted(path.name for path in (data_dir / "sqlite").iterdir()) == before, "nothing was created beside the database"
    assert storage_limit.limit_of_data_dir(data_dir / "nowhere") == (None, False)
    print_success("immutable, nothing created")


def test_a_database_in_use_is_not_touched(data_dir):
    """(b) With a ``-wal`` and a ``-shm`` file beside it (a server's), reading the limit changes neither: opened immutable, not
    read-only, which would write to the shared memory file."""
    print_section("limit_of_data_dir: a database in use")
    database = data_dir / "sqlite" / "app.db"
    writer = sqlite3.connect(database)
    try:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute(f'UPDATE "{GlobalSetting.__tablename__}" SET value = ? WHERE key = ?', ("9", KEY))
        writer.commit()
        beside = [database.with_name(database.name + suffix) for suffix in ("-wal", "-shm")]
        assert all(path.exists() for path in beside), "precondition: the log and its shared memory are there"
        before = [(path.stat().st_size, path.stat().st_mtime_ns, path.read_bytes()) for path in beside]
        storage_limit.limit_of_data_dir(data_dir)
        assert [(path.stat().st_size, path.stat().st_mtime_ns, path.read_bytes()) for path in beside] == before, "nothing beside the database changed"
    finally:
        writer.close()
    print_success("untouched")


def test_the_variable_of_the_provider_decides_before_the_database(data_dir, monkeypatch):
    """(b) A usable ``LIBREFOLIO_STORAGE_LIMIT_MB`` is the limit, locked, whatever the database holds; 0 is no limit, still locked."""
    _stored(data_dir, "7")
    monkeypatch.setenv(STORAGE_LIMIT_VARIABLE, "3")
    assert storage_limit.limit_of_data_dir(data_dir) == (3, True)
    monkeypatch.setenv(STORAGE_LIMIT_VARIABLE, "0")
    assert storage_limit.limit_of_data_dir(data_dir) == (None, True)
    monkeypatch.setenv(STORAGE_LIMIT_VARIABLE, "not a number")
    assert storage_limit.limit_of_data_dir(data_dir) == (7, False), "an unusable variable is ignored: the database speaks"


def test_the_check_report_gets_the_blocker_and_the_numbers_only_when_the_limit_is_passed(data_dir):
    """(b) ``with_storage_limit``: a report within the limit (or with none) is returned as it is; past it, the blocker
    ``storage_limit`` is added after the others, with the numbers; within a limit, only the limit is recorded."""
    from datetime import UTC, datetime  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.staging import StagingReport, with_storage_limit  # noqa: PLC0415

    now = datetime.now(UTC)
    report = StagingReport.model_construct(stage_id="a" * 32, staged_at=now, expires_at=now, database_size=4 * MB, files_size=4 * MB, blockers=["no_administrator"], warnings=[])
    _stored(data_dir, None)
    assert with_storage_limit(report, data_dir) == report.model_copy(update={"safety_backup_bytes": SAFETY}), "no limit, room: only the size of the safety backup (CLD-3c: the 8 MB of live data)"
    _stored(data_dir, "11")
    recorded = with_storage_limit(report, data_dir)
    assert (recorded.blockers, recorded.storage_limit_mb, recorded.storage_limit_locked, recorded.storage_required_bytes) == (["no_administrator"], 11, False, None), "within the limit: recorded for the confirmation, no blocker"
    _stored(data_dir, "5")
    blocked = with_storage_limit(report, data_dir)
    assert blocked.blockers == ["no_administrator", "storage_limit"]
    assert (blocked.storage_limit_mb, blocked.storage_limit_locked, blocked.storage_required_bytes, blocked.storage_disk_missing_bytes) == (5, False, 10 * MB, 0)
    print_success("the blocker and the numbers")


def _report(database_size: int, files_size: int):
    from datetime import UTC, datetime  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.staging import StagingReport  # noqa: PLC0415

    now = datetime.now(UTC)
    return StagingReport.model_construct(stage_id="a" * 32, staged_at=now, expires_at=now, database_size=database_size, files_size=files_size, blockers=["no_administrator"], warnings=[])


def test_the_check_report_is_blocked_by_a_disk_without_room_also_without_a_limit(data_dir):
    """(b) CLD-3a, ``with_storage_limit``: no limit, a copy of a 900 MB database on another disk, judged at the peak: the
    8 MB safety backup, then the database's growth past the live one (the live files stay while it is placed) on 900
    free: the blocker ``storage_limit`` with the numbers, and no limit recorded (``storage_limit_mb`` ``None``, not
    locked). A copy the disk holds, without a limit, leaves the report as it is."""
    from backend.app.services.platform.instance_backup.staging import with_storage_limit  # noqa: PLC0415

    print_section("with_storage_limit: no limit, the disk")
    _stored(data_dir, None)
    small = _report(100 * MB, 0)
    assert with_storage_limit(small, data_dir) == small.model_copy(update={"safety_backup_bytes": SAFETY})
    blocked = with_storage_limit(_report(900 * MB, 0), data_dir)
    assert blocked.blockers == ["no_administrator", "storage_limit"]
    growth = SAFETY + 900 * MB - (data_dir / "sqlite" / "app.db").stat().st_size
    assert (blocked.storage_limit_mb, blocked.storage_limit_locked, blocked.storage_required_bytes, blocked.storage_disk_missing_bytes) == (None, False, 10 * MB + growth, growth + 64 * MB - 900 * MB)
    print_success("the disk blocks without a limit")


def test_the_check_report_says_why_the_space_blocks_it(data_dir):
    """(b) CLD-3a, ``storage_reason`` of the report: ``None`` without a blocker (within a limit, or none and room on the disk);
    ``"limit"`` past the limit; ``"disk"`` when the disk lacks room, without a limit or within one (then the limit is still
    recorded, for the confirmation)."""
    from backend.app.services.platform.instance_backup.staging import with_storage_limit  # noqa: PLC0415

    print_section("with_storage_limit: storage_reason")
    _stored(data_dir, "11")
    within = with_storage_limit(_report(4 * MB, 4 * MB), data_dir)
    assert (within.blockers, within.storage_reason) == (["no_administrator"], None)
    _stored(data_dir, "5")
    over = with_storage_limit(_report(4 * MB, 4 * MB), data_dir)
    assert (over.blockers, over.storage_reason, over.storage_limit_mb) == (["no_administrator", "storage_limit"], "limit", 5)
    _stored(data_dir, "5000")
    disk_within = with_storage_limit(_report(900 * MB, 0), data_dir)
    missing = SAFETY + 900 * MB - (data_dir / "sqlite" / "app.db").stat().st_size + 64 * MB - 900 * MB
    assert (disk_within.blockers, disk_within.storage_reason, disk_within.storage_limit_mb, disk_within.storage_disk_missing_bytes) == (["no_administrator", "storage_limit"], "disk", 5000, missing)
    _stored(data_dir, None)
    disk_alone = with_storage_limit(_report(900 * MB, 0), data_dir)
    assert (disk_alone.storage_reason, disk_alone.storage_limit_mb) == ("disk", None)
    print_success("none, limit, disk")


# =====================================================================================================================
# (c) the estimate of a backup
# =====================================================================================================================


def test_a_backup_adds_what_the_archive_carries(data_dir):
    """(c) 4 MB of database, 3 of uploads, 1 of reports: 8 MB and the margin of an archive that does not compress; the 2 MB
    of backups are not carried."""
    assert storage_limit.backup_estimate_bytes(data_dir) == SAFETY
    print_success("the estimate is the database, the uploads and the reports, and the margin")


def _many_small(root: Path) -> None:
    for number in range(3000):
        _write_random(root / "custom-uploads" / f"note-{number:05}.bin", 1024)


def _long_names(root: Path) -> None:
    for number in range(300):
        _write_random(root / "custom-uploads" / f"{number:04}-{'n' * 195}", 10)


def _accented_names(root: Path) -> None:
    for number in range(300):
        _write_random(root / "custom-uploads" / f"{number:04}-{'è' * 100}", 10)


def _incompressible(root: Path) -> None:
    _write_random(root / "custom-uploads" / "photos.zip", 6 * MB)


def _few_reports(root: Path) -> None:
    for number in range(3):
        _write_random(root / "broker_reports" / "uploaded" / f"{number}.pdf", 200_000)


def _scenarios(root: Path) -> None:
    _write_random(root / "scenario_catalog" / "imported.json", MB)


def _past_65535(root: Path) -> None:
    """More entries than a zip counts without its 64-bit records; empty, so that only their number weighs."""
    folder = root / "custom-uploads"
    folder.mkdir(parents=True)
    for number in range(65_600):
        (folder / f"{number}").touch()


def _write_random(path: Path, size: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(os.urandom(size))


@pytest.mark.parametrize("fill", [_many_small, _long_names, _accented_names, _incompressible, _few_reports, _scenarios, _past_65535])
def test_the_estimate_is_never_below_a_real_archive(tmp_path, monkeypatch, fill):
    """(c) L10: a real archive of files that do not compress weighs more than what they hold (its headers, its manifest):
    3000 files of 1 KB, names of 200 characters, names of 200 bytes in 100 characters, one compressed file of 6 MB, a few
    PDFs, the risk scenarios, more than 65 535 files. The estimate stays above each, since a person is asked to give up backups on it."""
    from backend.app.services.platform.instance_backup.archive import build_archive  # noqa: PLC0415

    print_section(f"estimate over a real archive: {fill.__name__}")
    root, work = tmp_path / "data", tmp_path / "work"
    work.mkdir()
    _database(root / "sqlite" / "app.db", 4 * 4096)  # as small as it gets: what it compresses to must not hide the margin
    fill(root)
    built = build_archive(root, work, work / "a.zip", origin="cli")
    content = sum(file.stat().st_size for folder in ("sqlite", "custom-uploads", "broker_reports", "scenario_catalog") for file in (root / folder).rglob("*") if file.is_file())
    estimate = storage_limit.backup_estimate_bytes(root)
    assert fill in (_incompressible, _few_reports, _scenarios) or built.size > content, f"precondition: this archive weighs more than its content: {built.size}, {content}"
    assert built.size <= estimate, f"{built.size} bytes of archive, {estimate} estimated ({content} of content)"
    shutil.rmtree(root)  # up to 65 600 files: not left among pytest's kept folders
    print_success(f"{built.size} ≤ {estimate}")


def test_a_restore_with_nothing_to_protect_estimates_no_safety_backup(data_dir, monkeypatch):
    """(c) The margin is of an archive: without one to make it is 0, not the margin alone."""
    assert storage_limit.safety_backup_estimate(data_dir) == SAFETY
    monkeypatch.setattr(restore_replace, "nothing_to_protect", lambda _data_dir: True)
    assert storage_limit.safety_backup_estimate(data_dir) == 0
    print_success("nothing to protect: 0")


# =====================================================================================================================
# (d) the 507 body
# =====================================================================================================================


def test_the_507_detail_has_a_stable_code_and_the_numbers():
    """(d) What the screens word their message from."""
    problem = StorageLimitProblem(limit_mb=100, used_bytes=90 * MB, required_bytes=120 * MB, disk_missing_bytes=5 * MB)
    detail = storage_limit.storage_limit_detail(problem)
    assert detail == {
        "code": "storage_limit_exceeded",
        "message": "The space limit would be passed",
        "limit_mb": 100,
        "used_bytes": 90 * MB,
        "required_bytes": 120 * MB,
        "required_mb": 120,
        "disk_missing_bytes": 5 * MB,
        "limit_locked": False,
        "reason": "limit",
    }
    print_success("the detail carries the code and the numbers")


def test_the_507_detail_of_a_disk_without_room_has_no_limit():
    """(d) CLD-3a: a refusal of the disk without a limit says so: ``reason`` ``"disk"`` and ``limit_mb`` ``None``."""
    problem = StorageLimitProblem(limit_mb=None, used_bytes=10 * MB, required_bytes=900 * MB, disk_missing_bytes=54 * MB, reason="disk")
    detail = storage_limit.storage_limit_detail(problem)
    assert (detail["code"], detail["reason"], detail["limit_mb"], detail["disk_missing_bytes"], detail["required_mb"]) == ("storage_limit_exceeded", "disk", None, 54 * MB, 900)
    assert StorageLimitProblem(limit_mb=1, used_bytes=0, required_bytes=1, disk_missing_bytes=0).reason == "limit", "the reason defaults to the limit"
    print_success("a disk refusal: reason disk, no limit")


# =====================================================================================================================
# (e) the backup started by hand
# =====================================================================================================================


class _Started(Exception):
    """Raised by the replaced ``jobs.start_backup``: the backup would have started."""


@pytest.fixture
def backup_world(data_dir, monkeypatch):
    """The manual backup's world: this data directory, a recorder for the clean-up and a ``start_backup`` that says it ran."""
    calls: list[str] = []
    monkeypatch.setattr(job_views, "get_data_dir", lambda: data_dir)
    monkeypatch.setattr(storage_limit, "get_data_dir", lambda: data_dir)

    def start(origin, **_kwargs):
        calls.append(f"start:{origin}")
        raise _Started

    monkeypatch.setattr(job_views.jobs, "start_backup", start)
    return calls, data_dir


def _cleanup(monkeypatch, calls, data_dir: Path, *, frees_mb: int) -> None:
    def cleanup(_data_dir):
        calls.append("cleanup")
        if frees_mb:
            shutil.rmtree(data_dir / "backups")
            _write(data_dir / "backups" / "keep" / "k.zip", max(0, 2 - frees_mb) * MB)
        return ("old",) if frees_mb else ()

    monkeypatch.setattr(job_views.retention, "apply_cleanup", cleanup)


def test_a_manual_backup_that_fits_starts_without_a_clean_up(backup_world, monkeypatch):
    """(e) 10 MB used, +8 estimated, limit 20: it fits; no clean-up is asked."""
    print_section("manual backup: fits")
    calls, data_dir = backup_world
    _limit(monkeypatch, 20)
    _cleanup(monkeypatch, calls, data_dir, frees_mb=0)
    with pytest.raises(_Started):
        job_views.start_job("ui")
    assert calls == ["start:ui"]
    print_success("fits: started, no clean-up")


def test_a_manual_backup_past_the_limit_tries_the_clean_up_and_starts_if_it_made_room(backup_world, monkeypatch):
    """(e) 10 + 8 = 18 passes a limit of 17; the clean-up frees the 2 MB of backups: 16 + ... fits."""
    print_section("manual backup: the clean-up makes room")
    calls, data_dir = backup_world
    _limit(monkeypatch, 17)
    _cleanup(monkeypatch, calls, data_dir, frees_mb=2)
    with pytest.raises(_Started):
        job_views.start_job("ui")
    assert calls == ["cleanup", "start:ui"]
    print_success("the clean-up first, then the backup")


def test_a_manual_backup_still_past_the_limit_after_the_clean_up_is_refused_with_507(backup_world, monkeypatch):
    """(e) The clean-up frees nothing (its rules are off): 507 with the numbers, and no backup is started."""
    print_section("manual backup: refused")
    calls, data_dir = backup_world
    _limit(monkeypatch, 10)
    _cleanup(monkeypatch, calls, data_dir, frees_mb=0)
    with pytest.raises(HTTPException) as refused:
        job_views.start_job("ui")
    assert refused.value.status_code == 507
    assert refused.value.detail["code"] == "storage_limit_exceeded"
    assert refused.value.detail["required_mb"] == 19, "10 MB used, 8 and the margin of the archive estimated"
    assert calls == ["cleanup"], "the clean-up was tried and no backup was started"
    print_success("refused: 507 storage_limit_exceeded, nothing started")


@pytest.mark.parametrize("limit_mb", [None, 20])
def test_a_manual_backup_on_a_disk_short_by_the_estimate_starts_and_removes_nothing(backup_world, monkeypatch, limit_mb):
    """(e) 8 MB estimated, 70 MB free: 62 would be left, under the reserve. Before, the clean-up took the old backups and the
    answer was a 507 all the same; the archive is compressed, so only its real size tells."""
    print_section("manual backup: the disk alone")
    calls, data_dir = backup_world
    _limit(monkeypatch, limit_mb)
    _cleanup(monkeypatch, calls, data_dir, frees_mb=0)
    monkeypatch.setattr(shutil, "disk_usage", lambda _path: DiskUsage(1000 * MB, 930 * MB, 70 * MB))
    assert storage_limit.problem_for_added(storage_limit.backup_estimate_bytes()).reason == "disk", "precondition: only the disk lacks room"
    with pytest.raises(_Started):
        job_views.start_job("ui")
    assert calls == ["start:ui"], "started at once, no clean-up before it"
    print_success("the disk alone: started, nothing removed")


def test_a_manual_backup_past_the_limit_on_a_short_disk_starts_once_the_clean_up_settles_the_limit(backup_world, monkeypatch):
    """(e) Past the limit and short on the disk: the clean-up brings it within the limit, and the disk alone does not refuse."""
    print_section("manual backup: the limit, then the disk")
    calls, data_dir = backup_world
    _limit(monkeypatch, 17)
    _cleanup(monkeypatch, calls, data_dir, frees_mb=2)
    monkeypatch.setattr(shutil, "disk_usage", lambda _path: DiskUsage(1000 * MB, 930 * MB, 70 * MB))
    with pytest.raises(_Started):
        job_views.start_job("ui")
    assert calls == ["cleanup", "start:ui"]
    print_success("the limit settled, the disk left to the backup")


@pytest.mark.parametrize("origin", ["panel", "cli"])
def test_a_panel_or_command_line_backup_is_never_asked_about_the_limit(backup_world, monkeypatch, origin):
    """(e) Always made, over a limit that would refuse a manual one; the clean-up follows the backup itself (``jobs``)."""
    print_section(f"{origin} backup")
    calls, data_dir = backup_world
    _limit(monkeypatch, 1)
    _cleanup(monkeypatch, calls, data_dir, frees_mb=0)
    with pytest.raises(_Started):
        job_views.start_job(origin)
    assert calls == [f"start:{origin}"]
    print_success(f"{origin}: started over the limit")


# =====================================================================================================================
# (f) C9-5: a check the space limit refuses gives its room back at once, its report kept
# =====================================================================================================================


def _check_world(data_dir: Path, stage_id: str):
    from backend.app.services.platform.instance_backup.paths import STAGE_DATA_FOLDER, STAGE_REPORT_FILE, checks_dir, ensure_private_dir, ensure_uploads_dir, stage_dir, stages_dir  # noqa: PLC0415

    for folder in (stages_dir(data_dir), checks_dir(data_dir)):
        ensure_private_dir(folder, data_dir)
    ensure_uploads_dir(data_dir)  # in the work folder, outside the data directory (CLD-3b)
    root = stage_dir(data_dir, stage_id)
    root.mkdir()
    _write(root / STAGE_DATA_FOLDER / "sqlite" / "app.db", MB)
    _write(root / "decrypted.zip", MB)
    (root / STAGE_REPORT_FILE).write_text("{}")
    return root, STAGE_REPORT_FILE


def test_drop_copy_removes_the_copy_and_keeps_the_report(data_dir):
    """(f) ``drop_copy``: everything of the check's folder but its report goes."""
    from backend.app.services.platform.instance_backup.staging import drop_copy  # noqa: PLC0415

    stage_id = "a" * 32
    root, report = _check_world(data_dir, stage_id)
    drop_copy(data_dir, stage_id)
    assert sorted(path.name for path in root.iterdir()) == [report]
    drop_copy(data_dir, "b" * 32)  # no such check: nothing happens
    print_success("only the report is left")


@pytest.mark.parametrize(("blockers", "dropped"), [(["storage_limit"], True), (["no_administrator", "storage_limit"], True), (["no_administrator"], False), ([], False)])
def test_a_check_refused_by_the_space_limit_drops_its_copy_at_once(data_dir, monkeypatch, blockers, dropped):
    """(f) ``_run_check``: when the report holds ``storage_limit`` the copy is dropped as soon as the check ends; any other
    report keeps it, for the confirmation."""
    from datetime import UTC, datetime  # noqa: PLC0415

    from backend.app.services.platform.instance_backup import restore_jobs  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.jobs import _RunLock  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.paths import STAGE_LOCK_FILE, stages_dir  # noqa: PLC0415

    stage_id = "c" * 32
    root, report = _check_world(data_dir, stage_id)
    calls: list[str] = []
    monkeypatch.setattr(restore_jobs, "stage_archive", lambda *_args, **_kwargs: type("Report", (), {"blockers": blockers, "storage_disk_missing_bytes": 0})())
    monkeypatch.setattr(restore_jobs, "drop_copy", lambda _data_dir, dropped_id: calls.append(dropped_id))
    lock = _RunLock(stages_dir(data_dir) / STAGE_LOCK_FILE)
    assert lock.try_acquire()
    check = restore_jobs.RestoreCheck(stage_id=stage_id, upload_id="d" * 32, status="running", phase="checking", done_bytes=0, total_bytes=0, created_at=datetime.now(UTC))
    restore_jobs._run_check(data_dir, check, lock)
    assert calls == ([stage_id] if dropped else []), f"{blockers}: dropped {calls}"
    assert restore_jobs.read_check(stage_id, data_dir=data_dir).status == "done"
    print_success(f"{blockers}: {'dropped' if dropped else 'kept'}")


# =====================================================================================================================
# (g) the command line's blocker sentence
# =====================================================================================================================


def _cli_report(**fields):
    base = {"storage_reason": "limit", "storage_limit_mb": None, "storage_required_bytes": None, "storage_disk_missing_bytes": None}
    return namedtuple("Report", base)(**{**base, **fields})


def test_the_cli_says_how_much_to_free_when_only_the_disk_blocks_a_restore():
    """(g) ``backup restore --dry-run`` of a copy that only the disk reserve blocks: the sentence names the reserve and the
    bytes to free, never the limit nor ``LIBREFOLIO_STORAGE_LIMIT_MB``."""
    from scripts import backup_cli  # noqa: PLC0415

    line = backup_cli._blocker_line(_cli_report(storage_reason="disk", storage_disk_missing_bytes=14 * BYTES_PER_MB), "storage_limit")
    assert "64.0 MB LibreFolio always keeps" in line and "free at least 14.0 MB" in line, line
    assert "LIBREFOLIO_STORAGE_LIMIT_MB" not in line, line
    print_success(line)


def test_the_cli_names_the_limit_and_adds_the_disk_when_both_are_short():
    """(g) Past the limit, with the disk short too: the limit's way out first, then what the disk lacks."""
    from scripts import backup_cli  # noqa: PLC0415

    report = _cli_report(storage_limit_mb=100, storage_required_bytes=150 * BYTES_PER_MB, storage_disk_missing_bytes=20 * BYTES_PER_MB)
    line = backup_cli._blocker_line(report, "storage_limit")
    assert "past the space limit of 100 MB" in line and "at least 150 for this command" in line, line
    assert line.endswith("; the disk also needs at least 20.0 MB more free"), line
    print_success(line)
