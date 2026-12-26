"""How much room the jobs that stopped for want of space still need, per disk (CLD-3d): what ``panel/status`` gives the
hosting panel as ``space_needed``, so it can grow the right disk before it asks again.

Every job that stops for want of space on a disk records what that disk lacked, by kind of job, in one small file of the
data directory, ``backups/.jobs/space-needed.json`` (written atomically, readable by its owner only):

- ``backup``: a backup that ended ``backup_no_space`` (building its archive: the work folder; moving it into the data
  directory: the volume);
- ``restore_check``: a check of an archive that ended ``no_space`` (the work folder), or a check or a confirmation the
  room of the volume refused (the report's ``storage_disk_missing_bytes``);
- ``restore_apply``: the safety backup of a restore that found no room (the restore waits, ``no_space``).

What a disk lacked is recorded with the free space it had once the job's own work files were gone: what it lacks now is
that figure less the room it gained since, so a disk the panel grew reads less; never more than it lacked, since a disk
the data filled since is the data's, not the job's. A need whose size the job could not measure (the disk filled while
it wrote) is recorded as at least the disk's reserve.

A job of the same kind that succeeds removes the needs of the disks it used. A need of a check holds while that check
exists (24 hours at most); a need of a restore while the restore waits for room. The space limit of the plan is not a
need of a disk: its hosting provider sets it, and the 507 of the limit already says what it should be. A request refused
at once with a 507 (an upload, the start of a job, a backup started by hand past the limit) is not counted either: its
answer is the refusal. The one exception is a check's: a confirmation the room of the volume refuses records the need of that check,
which ends with it.

The work folder and the data directory may share a disk (``LIBREFOLIO_WORK_DIR`` unset, on one file system): its needs
are then the volume's. The jobs run one at a time (the lock of the backups and the one of the checks), so the room a disk
needs is the largest of its needs, never their sum. Nothing here ever stops the job it describes: a write that fails is
logged and changes nothing.
"""

from __future__ import annotations

import json
import os
import shutil
import threading
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from backend.app.config.work_dir import work_dir
from backend.app.logging_config import get_logger
from backend.app.services.platform.instance_backup.paths import check_state_path, ensure_private_dir, jobs_dir, read_regular_file, restore_state_path
from backend.app.utils.runtime.durable_files import write_private_atomic

logger = get_logger(__name__)

#: The file of the needs, in ``backups/.jobs/``: not a job id, so the jobs' own listing and clean-up never read it.
SPACE_NEEDED_FILE = "space-needed.json"
#: Past this, a file of the needs is not ours: it is not read.
_MAX_FILE_BYTES = 64 * 1024

Disk = Literal["volume", "work_dir"]
NeedKind = Literal["backup", "restore_check", "restore_apply"]
DISKS: tuple[Disk, ...] = ("volume", "work_dir")
_KINDS: tuple[NeedKind, ...] = ("backup", "restore_check", "restore_apply")

_LOCK = threading.Lock()


@dataclass(frozen=True)
class SpaceNeeded:
    """The room each disk must still gain for the jobs stopped for want of space to finish (bytes), and when the latest
    of those needs was measured."""

    volume_bytes: int
    work_dir_bytes: int
    measured_at: datetime


def needs_path(data_dir: Path) -> Path:
    return jobs_dir(data_dir) / SPACE_NEEDED_FILE


def _disk_path(data_dir: Path, disk: Disk) -> Path:
    """The nearest folder that exists on ``disk``: the data directory, or the work folder (or the first of its parents
    that exists, before the first job creates it)."""
    path = data_dir if disk == "volume" else work_dir(data_dir)
    while not path.exists() and path.parent != path:
        path = path.parent
    return path


def _same_disk(data_dir: Path) -> bool:
    """Whether the work folder lies on the volume of the data directory."""
    try:
        return os.stat(_disk_path(data_dir, "work_dir")).st_dev == os.stat(data_dir).st_dev
    except OSError:
        return False


def _disk(data_dir: Path, disk: Disk) -> Disk:
    return "volume" if disk == "work_dir" and _same_disk(data_dir) else disk


def _free(data_dir: Path, disk: Disk) -> int:
    return shutil.disk_usage(_disk_path(data_dir, disk)).free


def _read_needs(data_dir: Path) -> dict[str, dict[str, dict]]:
    """The needs on disk, by kind and by disk; ``{}`` for none, and for a file that cannot be read (logged)."""
    try:
        raw = json.loads(read_regular_file(needs_path(data_dir), limit=_MAX_FILE_BYTES).decode("utf-8"))
    except (FileNotFoundError, NotADirectoryError):
        return {}
    except (OSError, ValueError) as exc:
        logger.warning("The room the stopped jobs need cannot be read", error=type(exc).__name__)
        return {}
    if not isinstance(raw, dict):
        return {}
    needs: dict[str, dict[str, dict]] = {}
    for kind, per_disk in raw.items():
        if kind in _KINDS and isinstance(per_disk, dict):
            kept = {disk: entry for disk, entry in per_disk.items() if disk in DISKS and isinstance(entry, dict)}
            if kept:
                needs[kind] = kept
    return needs


def _write_needs(data_dir: Path, needs: dict[str, dict[str, dict]]) -> None:
    path = needs_path(data_dir)
    if not needs:
        path.unlink(missing_ok=True)
        return
    ensure_private_dir(jobs_dir(data_dir), data_dir)
    write_private_atomic(path, json.dumps(needs, sort_keys=True))


def record(data_dir: Path, kind: NeedKind, disk: Disk, missing_bytes: int | None, *, job_id: str | None = None, now: datetime | None = None) -> None:
    """Record that a job of ``kind`` stopped because ``disk`` lacked ``missing_bytes`` (``None``: not measured, at least
    the disk's reserve). Called once the job's own work files are gone, so the free space read here is the one a new
    try starts from. ``job_id``: the check's stage id, for a need of a check. Never raises."""
    from backend.app.services.platform.storage_limit import disk_reserve_bytes  # noqa: PLC0415 — storage_limit reads this package

    if missing_bytes is not None and missing_bytes <= 0:
        return
    measured = int(missing_bytes) if missing_bytes is not None else max(disk_reserve_bytes(), 1)
    on = disk
    try:
        on = _disk(data_dir, disk)
        entry = {"missing_bytes": measured, "free_bytes": _free(data_dir, on), "measured_at": (now or datetime.now(UTC)).isoformat(), "job_id": job_id, "measured": missing_bytes is not None}
        with _LOCK:
            needs = _read_needs(data_dir)
            needs.setdefault(kind, {})[on] = entry
            _write_needs(data_dir, needs)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: recording a need never stops the job it describes
        logger.warning("The room a stopped job needs could not be recorded", kind=kind, disk=on, error=type(exc).__name__)
        return
    logger.info("A job stopped for want of space", kind=kind, disk=on, missing_bytes=measured, measured=missing_bytes is not None)


def clear(data_dir: Path, kind: NeedKind, disks: Iterable[Disk] = DISKS) -> None:
    """A job of ``kind`` succeeded on ``disks``: their needs of that kind go. Never raises; nothing written when there
    is none."""
    try:
        cleared = {_disk(data_dir, disk) for disk in disks}
        with _LOCK:
            needs = _read_needs(data_dir)
            per_disk = needs.get(kind, {})
            if not cleared & per_disk.keys():
                return
            for disk in cleared:
                per_disk.pop(disk, None)
            if not per_disk:
                needs.pop(kind, None)
            _write_needs(data_dir, needs)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: as ``record``
        logger.warning("The room a job needed could not be cleared", kind=kind, error=type(exc).__name__)


def _still_stopped(data_dir: Path, kind: str, entry: dict) -> bool:
    """Whether the job a need describes is still stopped: a check while it exists, a restore while it waits for room."""
    if kind == "restore_check":
        try:
            return check_state_path(data_dir, str(entry.get("job_id"))).is_file()
        except (ValueError, OSError):
            return False
    if kind == "restore_apply":
        from backend.app.services.platform.instance_backup.apply import RestoreStateUnreadableError, read_restore  # noqa: PLC0415 — apply reads this package

        try:
            state = read_restore(data_dir)
        except RestoreStateUnreadableError:
            return restore_state_path(data_dir).exists()
        return state is not None and state.status == "pending" and state.waiting == "no_space"
    return True


def _missing_now(data_dir: Path, disk: Disk, entry: dict, free_now: dict[Disk, int]) -> int:
    """What ``disk`` still lacks for the need ``entry``: what it lacked, less the room it gained since."""
    missing, free_then = entry.get("missing_bytes"), entry.get("free_bytes")
    if not all(isinstance(value, int) and not isinstance(value, bool) for value in (missing, free_then)):
        return 0
    if disk not in free_now:
        free_now[disk] = _free(data_dir, disk)
    return max(missing - max(free_now[disk] - free_then, 0), 0)


def read(data_dir: Path) -> SpaceNeeded | None:
    """The room each disk still needs for the jobs stopped for want of space, or ``None`` when none still lacks any.
    Never raises."""
    try:
        largest = dict.fromkeys(DISKS, 0)
        measured: list[datetime] = []
        free_now: dict[Disk, int] = {}
        for kind, per_disk in _read_needs(data_dir).items():
            for disk, entry in per_disk.items():
                try:
                    at = datetime.fromisoformat(str(entry.get("measured_at")))
                except ValueError:
                    continue
                if not _still_stopped(data_dir, kind, entry):
                    continue
                missing = _missing_now(data_dir, disk, entry, free_now)
                if missing <= 0:
                    continue
                largest[disk] = max(largest[disk], missing)
                measured.append(at if at.tzinfo is not None else at.replace(tzinfo=UTC))
    except Exception as exc:  # noqa: BLE001 — isolation boundary: the status of the panel never fails on this
        logger.warning("The room the stopped jobs need cannot be read", error=type(exc).__name__)
        return None
    if not measured:
        return None
    return SpaceNeeded(volume_bytes=largest["volume"], work_dir_bytes=largest["work_dir"], measured_at=max(measured))
