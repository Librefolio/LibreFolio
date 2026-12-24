"""The space limit, applied (release 1.3, lot C8).

The limit is the global setting ``storage_limit_mb`` (0 = none), or ``LIBREFOLIO_STORAGE_LIMIT_MB`` when its hosting
provider sets it (``storage_usage.read_limit``). It is the most space LibreFolio should take in its data directory, all
of it: the database, the uploaded files, the broker reports, the backups and the rest.

What it stops, and what it never stops (developer decision, 06/11/2026):

=====================================================  =============================================================
an upload, a broker report (also a combined one)       refused when it would take the data past the limit
a backup started by hand                               the clean-up of the backups first; refused if still past it
a backup of the hosting panel, one of the command line always made (the clean-up of ``jobs`` runs after it)
a restore                                              refused when what it leaves would pass the limit
transactions, prices, the database                     never: the app would stop working
=====================================================  =============================================================

The real disk counts too, below the limit and without one (CLD-3a, release 1.5): an action that makes the data grow is
refused when, after the write, the volume would keep less free than a fixed reserve of 64 MiB (``disk_reserve_bytes``;
developer decision 21/12/2026: a share of the disk would refuse below a limit that fits a small volume, and far too
early on a large one). A disk that runs full under a server stops it halfway through a write; the reserve keeps room for
the database and the logs. A backup started by hand is the exception: only the limit judges its estimate, the disk is
asked for its real size once it is built (``jobs._place_on_volume``).

Every refusal is a ``StorageLimitExceededError`` carrying the numbers a message needs: why (``reason``: the limit, or
only the disk), the limit (``None`` when there is none), the space used, what the data would need to hold
(``required_mb``: raise the limit to at least that) and the room the disk is missing to hold it with the reserve
(``disk_missing_bytes``: free at least that), 0 when it has enough. A limit that cannot be read is no limit
(``read_limit`` never raises), and a measure that fails counts for what could be read, as in the space bar; a disk that
cannot be asked is never a refusal.
"""

from __future__ import annotations

import math
import os
import re
import shutil
import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from backend.app.config import get_data_dir
from backend.app.config.backup import BackupConfigError, storage_limit_override_mb
from backend.app.logging_config import get_logger
from backend.app.services.platform import storage_usage

logger = get_logger(__name__)

BYTES_PER_MB = 1024 * 1024

#: The code of the 507 answer of every refusal.
STORAGE_LIMIT_CODE = "storage_limit_exceeded"

#: The room an action that makes the data grow must leave free on the disk (CLD-3a, developer decision 21/12/2026).
DISK_RESERVE_BYTES = 64 * BYTES_PER_MB

#: Why an action is refused: it would take the data past the limit, or only the disk lacks room for it.
StorageRefusalReason = Literal["limit", "disk"]


def disk_reserve_bytes() -> int:
    """The room kept free on the disk, whatever its size: the one place that says how much. Pure."""
    return DISK_RESERVE_BYTES


@dataclass(frozen=True)
class StorageLimitProblem:
    """What the data would take past the limit or past the room of the disk, and what it needs to be allowed."""

    #: The limit in force, ``None`` when there is none (a refusal of the disk only).
    limit_mb: int | None
    #: The space the data directory takes now.
    used_bytes: int
    #: The space it would take after the action: the used one plus what is added, or what a restore leaves.
    required_bytes: int
    #: The room the volume is missing to hold ``required_bytes`` and still keep its reserve free (``disk_reserve_bytes``):
    #: 0 when it has enough, when it cannot be asked, or when the data does not grow.
    disk_missing_bytes: int
    #: The limit is fixed by ``LIBREFOLIO_STORAGE_LIMIT_MB`` (its hosting provider): the administrator cannot raise it, so the
    #: message asks the provider and never says «raise it here».
    limit_locked: bool = False
    #: ``limit``: the data would pass the limit (``disk_missing_bytes`` says whether the disk lacks room too); ``disk``: it
    #: stays within the limit, or there is none, but the disk would keep less free than its reserve.
    reason: StorageRefusalReason = "limit"

    @property
    def required_mb(self) -> int:
        """The limit that would allow the action, in whole megabytes (rounded up)."""
        return max(1, math.ceil(self.required_bytes / BYTES_PER_MB))


class StorageLimitExceededError(Exception):
    """The action would take the data past the space limit."""

    def __init__(self, problem: StorageLimitProblem) -> None:
        if problem.reason == "disk":
            super().__init__(f"The disk would keep less free than its reserve: {problem.disk_missing_bytes} bytes are missing")
        else:
            super().__init__(f"The space limit of {problem.limit_mb} MB would be passed: {problem.required_bytes} bytes are needed")
        self.problem = problem


def storage_limit_detail(problem: StorageLimitProblem) -> dict[str, str | int]:
    """The ``detail`` of the 507 answer of a refusal: a stable ``code``, an English ``message`` (the screens word their own
    from the numbers), ``reason`` and the numbers. ``limit``: the user is told to raise the limit to ``required_mb`` and,
    when ``disk_missing_bytes`` is not 0, to free that much on the disk; ``disk``: only to free ``disk_missing_bytes``.
    ``limit_mb`` is ``None`` when there is no limit."""
    return {
        "code": STORAGE_LIMIT_CODE,
        "message": "The disk would keep less free than its reserve" if problem.reason == "disk" else "The space limit would be passed",
        "reason": problem.reason,
        "limit_mb": problem.limit_mb,
        "used_bytes": problem.used_bytes,
        "required_bytes": problem.required_bytes,
        "required_mb": problem.required_mb,
        "disk_missing_bytes": problem.disk_missing_bytes,
        "limit_locked": problem.limit_locked,
    }


def judge(limit_mb: int | None, used_bytes: int, required_bytes: int, free_bytes: int | None, *, locked: bool = False) -> StorageLimitProblem | None:
    """The problem of taking ``required_bytes`` in all when ``used_bytes`` are taken now, with ``free_bytes`` free on the
    volume; ``None`` when the data stays within the limit (or there is none) and the volume keeps its
    reserve free. Only growth is judged on the disk: data that shrinks never lacks room. Pure."""
    growth = required_bytes - used_bytes
    missing = max(0, growth + disk_reserve_bytes() - free_bytes) if free_bytes is not None and growth > 0 else 0
    over_limit = bool(limit_mb) and required_bytes > limit_mb * BYTES_PER_MB
    if not over_limit and missing == 0:
        return None
    return StorageLimitProblem(
        limit_mb=limit_mb or None,
        used_bytes=used_bytes,
        required_bytes=required_bytes,
        disk_missing_bytes=missing,
        limit_locked=locked,
        reason="limit" if over_limit else "disk",
    )


def _judge_usage(limit_mb: int | None, usage: storage_usage.StorageUsage, required_bytes: int, *, locked: bool) -> StorageLimitProblem | None:
    return judge(limit_mb, usage.data_bytes, required_bytes, usage.volume_free_bytes, locked=locked)


def _free(data_dir: Path) -> int | None:
    """The free room of the volume of ``data_dir``, ``None`` when it cannot be asked."""
    try:
        usage = shutil.disk_usage(data_dir)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a volume that cannot be asked is never a refusal
        logger.debug("The volume of the data directory cannot be asked", error=type(exc).__name__)
        return None
    return usage.free


def _usage(data_dir: Path) -> storage_usage.StorageUsage:
    return storage_usage.measure_storage(data_dir)


def problem_for_total(required_bytes: int, *, data_dir: Path | None = None) -> StorageLimitProblem | None:
    """The problem of a data directory that would take ``required_bytes`` in all (a restore), or ``None``: the limit, when
    there is one, and the disk always."""
    limit_mb, locked = storage_usage.read_limit()
    return _judge_usage(limit_mb, _usage(data_dir or get_data_dir()), required_bytes, locked=locked)


def problem_for_added(added_bytes: int, *, data_dir: Path | None = None) -> StorageLimitProblem | None:
    """The problem of adding ``added_bytes`` to the data directory (a file, a report, a backup), or ``None``: the limit,
    when there is one, and the disk always. Without a limit the data directory is walked only when the disk lacks room,
    for the numbers of the refusal: an upload on a disk with room asks the volume and nothing else."""
    data_dir = data_dir or get_data_dir()
    added = max(0, added_bytes)
    limit_mb, locked = storage_usage.read_limit()
    if limit_mb is None:
        if judge(None, 0, added, _free(data_dir)) is None:
            return None
    usage = _usage(data_dir)
    return _judge_usage(limit_mb, usage, usage.data_bytes + added, locked=locked)


def judge_restore(limit_mb: int | None, locked: bool, restored_bytes: int, data_dir: Path, *, restored_database_bytes: int | None = None) -> StorageLimitProblem | None:
    """The problem of a restore that puts ``restored_bytes`` (the copy's database and files) in place of the live ones under
    ``limit_mb``, or ``None``. The limit judges what the data directory takes afterwards: the restored data, the backups and
    the rest of what stays (logs, state, keys), without what the restore itself leaves for a while (``.restore/``, the
    safety backup, both gone when the restore ends). The disk is judged without a limit too (CLD-3a), at the peak of the
    restore (CLD-3c, ``restore_disk_growth``). Reads the disk, and the database only on an instance awaiting its first
    restore (``LIBREFOLIO_AWAIT_RESTORE``), read-only, to tell whether it has accounts to protect (``nothing_to_protect``)."""
    usage = _usage(data_dir)
    kept = usage.backups_bytes + usage.other_bytes
    restored = max(0, restored_bytes)
    # The limit alone on what stays; the disk only at the peak, which knows where the copy waits: a copy already on the
    # volume takes its room in the free space now, and charging it again would refuse a restore that fits.
    over = judge(limit_mb, usage.data_bytes, kept + restored, None, locked=locked)
    growth = restore_disk_growth(data_dir, usage, restored, restored_database_bytes=restored_database_bytes)
    peak = judge(None, usage.data_bytes, usage.data_bytes + growth, usage.volume_free_bytes, locked=locked)
    if over is not None:
        return replace(over, disk_missing_bytes=0 if peak is None else peak.disk_missing_bytes)
    return None if peak is None else replace(peak, limit_mb=limit_mb or None)


def restore_disk_growth(data_dir: Path, usage: storage_usage.StorageUsage, restored_bytes: int, *, restored_database_bytes: int | None = None) -> int:
    """How much more the volume holds, at most, while a restore is applied (CLD-3c): the safety backup of the data of now
    (``backup_estimate_bytes``, an upper bound: the archive is compressed; nothing when there is nothing to protect), made
    while the live data is still there; then, the live folders replaced, the restored data, when its copy waits on another
    file system (on the same one it is moved, never written again). The folders are replaced one by one, the database
    first: with ``restored_database_bytes`` the growth of the database and that of the files are each counted on their
    own (a database that grows while the files shrink still needs its room), else the whole net. Never raises: what
    cannot be read protects."""
    return _safety_bytes(data_dir, _archive_bound(data_dir, usage)) + _restored_growth(data_dir, usage, restored_bytes, restored_database_bytes)


def _restored_growth(data_dir: Path, usage: storage_usage.StorageUsage, restored_bytes: int, restored_database_bytes: int | None) -> int:
    """The part of ``restore_disk_growth`` that is the restored data's."""
    if copy_on_volume(data_dir):
        return 0
    live_files = usage.uploads_bytes + usage.broker_reports_bytes
    if restored_database_bytes is None:
        return max(0, restored_bytes - usage.database_bytes - live_files)
    database = max(0, restored_database_bytes)
    return max(0, database - usage.database_bytes) + max(0, restored_bytes - database - live_files)


def restored_growth(data_dir: Path, restored_bytes: int, *, restored_database_bytes: int) -> int:
    """What the data a restore puts in place takes on the volume beyond the data of now, without the safety backup: what a
    start still needs once it has weighed that one (``restore_room.StartRoom``)."""
    return _restored_growth(data_dir, _usage(data_dir), restored_bytes, restored_database_bytes)


def one_disk_needs(data_dir: Path, restored_bytes: int, *, restored_database_bytes: int) -> int:
    """The room a restore needs free, at most and with the reserve, when the work folder and the data are on one disk (L10):
    the archive is then built beside the data. While it is built, the copy of the database and what is written of the
    archive; once built, the archive, moved, or copied beside the first one when the disk shows as two devices; then the
    restored data. 0 with two disks, or with nothing to protect. An upper bound, so never a reason to refuse a restore: the
    archive is compressed, and the start tries first."""
    moved = copy_on_volume(data_dir)
    if not moved and not _work_folder_shares_disk(data_dir):
        return 0
    usage = _usage(data_dir)
    archive = _safety_bytes(data_dir, _archive_bound(data_dir, usage))
    if archive == 0:
        return 0
    building = max(archive, archive + usage.database_bytes - usage.uploads_bytes - usage.broker_reports_bytes)
    placed = archive if moved else archive + max(archive, _restored_growth(data_dir, usage, restored_bytes, restored_database_bytes))
    return max(building, placed) + disk_reserve_bytes()


def safety_backup_estimate(data_dir: Path) -> int:
    """About how large the safety backup a restore makes of the data of now will be (CLD-3c): ``backup_estimate_bytes``, an
    upper bound; 0 when there is nothing to protect. Never raises."""
    try:
        return _safety_bytes(data_dir, backup_estimate_bytes(data_dir))
    except Exception as exc:  # noqa: BLE001 — isolation boundary: an estimate that cannot be made is none
        logger.warning("The size of a restore's safety backup could not be estimated", exc_info=exc)
        return 0


def _safety_bytes(data_dir: Path, archive: int) -> int:
    from backend.app.services.platform.instance_backup import replace as restore_replace  # noqa: PLC0415 — the restore imports this module

    try:
        return 0 if restore_replace.nothing_to_protect(data_dir) else archive
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a question that fails counts the safety backup
        logger.warning("Whether a restore needs a safety backup could not be told: it is counted", exc_info=exc)
        return archive


def copy_on_volume(data_dir: Path) -> bool:
    """Whether the work folder, where a check's copy waits, is on the file system of ``data_dir``; ``False`` when either
    cannot be asked (the larger growth)."""
    from backend.app.config.work_dir import work_dir  # noqa: PLC0415

    try:
        folder = work_dir(data_dir)
        while not folder.exists() and folder != folder.parent:
            folder = folder.parent
        return folder.stat().st_dev == data_dir.stat().st_dev
    except (OSError, ValueError, RuntimeError):  # RuntimeError: WorkDirError, a variable that cannot be used
        return False


def _work_folder_shares_disk(data_dir: Path) -> bool:
    """Whether the work folder, on another device than ``data_dir``, is on the same disk all the same: a container's own
    file system and its volume, on a host with one disk."""
    from backend.app.config.work_dir import work_dir  # noqa: PLC0415

    try:
        folder = work_dir(data_dir)
        while not folder.exists() and folder != folder.parent:
            folder = folder.parent
    except (OSError, ValueError, RuntimeError):
        return False
    return _one_disk_behind(folder, data_dir)


#: How far apart two readings of one disk's free room may be: other programs write between them.
_SAME_FREE_BYTES = 16 * 1024 * 1024


def _one_disk_behind(folder: Path, data_dir: Path) -> bool:
    """Whether two folders report the same disk: its size, its inodes and, but for what is written meanwhile, its free room.
    ``False`` when either cannot be asked."""
    try:
        one, other = os.statvfs(folder), os.statvfs(data_dir)
    except OSError:
        return False
    same = (one.f_blocks * one.f_frsize, one.f_files) == (other.f_blocks * other.f_frsize, other.f_files) and one.f_blocks > 0
    return same and abs(one.f_bavail * one.f_frsize - other.f_bavail * other.f_frsize) <= _SAME_FREE_BYTES


def limit_of_data_dir(data_dir: Path) -> tuple[int | None, bool]:
    """The limit in force for the data directory ``data_dir``, as ``read_limit`` gives it for the process's own: the variable of
    the hosting provider when it is set and usable (``(value or None, True)``), else the setting ``storage_limit_mb`` of the
    database of ``data_dir``, read directly and never through the process's engine. A restore asks it of the data directory it
    restores into, which an offline command line may not be the process's; and its check writes nothing outside ``.restore/``:
    the database is opened immutable, so no ``-shm`` or ``-wal`` is created or touched (what a server has written to its log
    and not yet checkpointed is not seen: a limit changed a moment ago counts at the next check). A limit that cannot be read,
    a database being written while it is read included, is no limit. Never raises."""
    try:
        override = storage_limit_override_mb()
    except BackupConfigError:
        override = None
    if override is not None:
        return (override or None), True
    return _stored_limit(data_dir), False


def _stored_limit(data_dir: Path) -> int | None:
    """The row ``storage_limit_mb`` of ``data_dir``'s database (0 and anything unusable are no limit)."""
    try:
        from backend.app.db.models import GlobalSetting  # noqa: PLC0415 — only when a restore is checked
        from backend.app.schemas.settings import SETTINGS_REGISTRY  # noqa: PLC0415

        database = (data_dir / "sqlite" / "app.db").resolve()
        if not database.is_file():
            return None
        key = SETTINGS_REGISTRY.global_.STORAGE_LIMIT_MB.key
        with closing(sqlite3.connect(f"{database.as_uri()}?immutable=1", uri=True)) as connection:
            row = connection.execute(f'SELECT value FROM "{GlobalSetting.__tablename__}" WHERE key = ?', (key,)).fetchone()
        text = str(row[0]).strip() if row is not None else ""
        return int(text) or None if re.fullmatch(r"\d{1,9}", text) else None
    except Exception as exc:  # noqa: BLE001 — a limit that cannot be read is no limit; the cause is logged
        logger.warning("The space limit of the data directory cannot be read: the restore check applies none", exc_info=exc)
        return None


def problem_after_restore(restored_bytes: int, *, data_dir: Path | None = None, restored_database_bytes: int | None = None) -> tuple[int | None, bool, StorageLimitProblem | None]:
    """The limit in force for the data directory (``limit_of_data_dir``), whether its provider fixes it, and the problem of a
    restore that would leave ``restored_bytes`` of restored data: ``(limit_mb or None, locked, problem or None)``. The limit
    is the one in force before the restore, not the archive's own: the check asks it."""
    data_dir = data_dir or get_data_dir()
    limit_mb, locked = limit_of_data_dir(data_dir)
    return limit_mb, locked, judge_restore(limit_mb, locked, restored_bytes, data_dir, restored_database_bytes=restored_database_bytes)


def problem_at_confirmation(restored_bytes: int, recorded_limit_mb: int | None, recorded_locked: bool, *, data_dir: Path | None = None, restored_database_bytes: int | None = None) -> StorageLimitProblem | None:
    """The problem of confirming a restore whose check recorded ``recorded_limit_mb``: asked again with the data of now, for
    data that grew since the check, and with the limit its hosting provider fixes now (``LIBREFOLIO_STORAGE_LIMIT_MB``, read
    from the environment); otherwise with the limit the check recorded. The setting of the limit is never read here: it lives in
    the database, and opening it read-write creates files beside it. The database is opened read-only only on an instance
    awaiting its first restore (``judge_restore``). A limit lowered in the settings since the check is seen at the next check,
    which an expired or outdated report makes anyway."""
    try:
        pinned = storage_limit_override_mb()
    except BackupConfigError:
        pinned = None
    if pinned is not None:
        return judge_restore(pinned or None, True, restored_bytes, data_dir or get_data_dir(), restored_database_bytes=restored_database_bytes)
    return judge_restore(recorded_limit_mb, recorded_locked, restored_bytes, data_dir or get_data_dir(), restored_database_bytes=restored_database_bytes)


def require_room_for(added_bytes: int, *, data_dir: Path | None = None) -> None:
    """Raise ``StorageLimitExceededError`` when adding ``added_bytes`` would pass the limit."""
    problem = problem_for_added(added_bytes, data_dir=data_dir)
    if problem is not None:
        raise StorageLimitExceededError(problem)


def backup_estimate_bytes(data_dir: Path | None = None) -> int:
    """What a backup started now would add, at most: the size of what the archive carries (the database, the uploaded files,
    the broker reports and the risk scenarios), as they are on disk, and what the archive itself takes (``_archive_bound``).
    A backup refused on it loses nothing: the administrator raises the limit or frees space, and the message says how much."""
    data_dir = data_dir or get_data_dir()
    return _archive_bound(data_dir, _usage(data_dir))


#: What an archive holds beside its content, at most (L10): for each file its headers and its line of the manifest, and
#: its name written four times (three in the archive); a thousandth of the content, which deflate adds to what does not
#: compress; the manifest itself and the zip's end.
_BYTES_PER_FILE = 512
_NAMES_PER_FILE = 4
_BYTES_PER_ARCHIVE = 64 * 1024


def _archive_bound(data_dir: Path, usage: storage_usage.StorageUsage) -> int:
    """The most an archive of ``data_dir`` can weigh, whose parts ``usage`` measured: its content as on disk, and what the
    archive adds to files that do not compress. Every file is listed, not only added up: many small ones weigh by their
    number. A listing that fails leaves the content and the fixed part."""
    from backend.app.services.platform.instance_backup.archive import collect_files  # noqa: PLC0415 — the backup imports this module
    from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY  # noqa: PLC0415

    entries = [DATABASE_ENTRY]
    try:
        files = collect_files(data_dir)[0]
        entries.extend(file.entry for file in files)
        content = usage.database_bytes + sum(file.size for file in files)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: an estimate never stops what asks for it
        logger.warning("The files of a backup could not be listed: its estimate counts only their size", exc_info=exc)
        content = usage.database_bytes + usage.uploads_bytes + usage.broker_reports_bytes
    per_file = sum(_BYTES_PER_FILE + _NAMES_PER_FILE * len(entry.encode("utf-8")) for entry in entries)
    return content + per_file + math.ceil(content / 1000) + _BYTES_PER_ARCHIVE
