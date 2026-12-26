"""The room of a restore's safety backup (lot L10): which kept backups may go for it, and who decides.

A restore makes a safety backup of the data of now before it replaces it (``replace.py``). On a disk without room for it, old
backups can give theirs:

- what the clean-up's rules take (``retention.py``) goes without asking, never the latest nor the latest sound one;
- anything more, those two included, only with the administrator's yes, for the backups they were shown
  (``RestoreState.allow_removing_backups``); one made after the yes never goes, not even by the rules.

The question is asked on a forecast (``forecast``), an upper bound of the archive's weight. Only the start, once the archive
is made and weighed, removes anything (``StartRoom``): those with a damaged database first, then the oldest, as many as
needed, and only when that is enough.
Otherwise nothing goes: without a yes the restore waits (``no_space``), with one it is rolled back
(``ALLOWED_NOT_ENOUGH``), since the administrator answered for backups that are not enough.

With the work folder on the data's disk, that disk may end while the archive is written, before its weight is known. The
archive is always tried first; only once it stopped for want of room do backups go, by the estimate and under the same
rules, and it is tried once more (``StartRoom.by_estimate``).

Nothing goes for a restore a hosting panel confirmed, unless an administrator said yes. A restore's safety backup is never
among them, nor the kept backup the restore started from (``source_of``): rolled back, that one is what the administrator
starts again from. The clean-up spares it too until the restore ends (``retention._protected``).
"""

from __future__ import annotations

import shutil
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, Literal
from uuid import uuid4

from backend.app.logging_config import get_logger
from backend.app.schemas.backup import RestoreSpace, RestoreSpaceNeeded
from backend.app.services.platform import storage_limit
from backend.app.services.platform.instance_backup import jobs, last_backup, retention
from backend.app.services.platform.instance_backup.archive import BackupNoSpaceError
from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY, stage_data_dir, work_jobs_dir
from backend.app.services.platform.instance_backup.snapshot import file_digest
from backend.app.services.platform.instance_backup.staging import read_report

if TYPE_CHECKING:
    from backend.app.services.platform.instance_backup.apply import RestoreState
    from backend.app.services.platform.instance_backup.staging import StagingReport

logger = get_logger(__name__)

#: Why a restore with a yes was rolled back at the start: the backups approved are not enough. The one place of the name,
#: with the closed lists that repeat it: ``apply.RollbackReason`` and the two ``reason`` of ``schemas/backup.py``.
ALLOWED_NOT_ENOUGH: Final[Literal["allowed_backups_not_enough"]] = "allowed_backups_not_enough"


@dataclass(frozen=True)
class Forecast:
    """Whether room can be made, and for which backups a yes is needed (their ids, the newest first): none when there is
    room, when the rules are enough, or when nothing is."""

    enough: bool
    to_allow: tuple[str, ...]


def _kept(data_dir: Path) -> list[retention.KeptBackup]:
    """The kept backups the administrator has, the oldest first: every one but the safety backups."""
    return [item for item in reversed(retention.list_kept(data_dir)) if item.job.origin != last_backup.SAFETY_ORIGIN]


def _removable(data_dir: Path, source: str | None) -> list[retention.KeptBackup]:
    """Those that may go for a restore, the oldest first: not the one it started from (``source``)."""
    return [item for item in _kept(data_dir) if item.job.job_id != source]


def _in_order(kept: Sequence[retention.KeptBackup], ruled: set[Path]) -> list[retention.KeptBackup]:
    """The order in which backups go, the same for the question and the start: what the rules take first, then the others;
    in each part those whose database is damaged, then the oldest first (as ``kept`` is)."""
    return sorted(kept, key=lambda item: (item.folder not in ruled, last_backup.DAMAGED not in item.job.warnings))


def source_of(archive: Path, data_dir: Path) -> str | None:
    """The id of the kept backup ``archive`` is, or is a copy of: the same size and SHA-256; ``None`` when it is none. The
    archive is read only when a kept one has its size. Never raises."""
    try:
        size = archive.stat().st_size
        alike = [item for item in retention.list_kept(data_dir) if item.job.file_size == size and item.job.file_sha256]
        digest = file_digest(archive)[1] if alike else None
        return next((item.job.job_id for item in alike if item.job.file_sha256 == digest), None)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a check never fails on it; the backup is then as any other
        logger.warning("Whether a restore starts from a kept backup cannot be told", exc_info=exc)
        return None


def forecast(data_dir: Path, missing: int, *, size: int, source: str | None = None, policy: retention.CleanupPolicy | None = None, now: datetime | None = None) -> Forecast:
    """How ``missing`` bytes of the volume can be made for a safety backup of at most ``size`` bytes, with the backups kept
    now but the restore's own ``source``. The backups to allow are all those that would go, the ones the rules take too: the
    list is what is lost."""
    if missing <= 0:
        return Forecast(True, ())
    now = now or datetime.now(UTC)
    kept = _removable(data_dir, source)
    policy = policy if policy is not None else retention.policy_of_data_dir(data_dir)
    ruled = {item.folder for item in retention.taken_for(data_dir, kept, _coming(now), size, policy, now)}
    chosen = _enough(_in_order(kept, ruled), missing)
    if chosen is None:
        return Forecast(False, ())
    if all(item.folder in ruled for item in chosen):
        return Forecast(True, ())
    return Forecast(True, tuple(item.job.job_id for item in sorted(chosen, key=lambda item: item.job.created_at, reverse=True)))


def _enough(ordered: Sequence[retention.KeptBackup], missing: int) -> list[retention.KeptBackup] | None:
    """The first of ``ordered`` that together weigh ``missing`` bytes; ``None`` when all of them do not."""
    chosen: list[retention.KeptBackup] = []
    for item in ordered:
        if missing <= 0:
            break
        chosen.append(item)
        missing -= item.size
    return chosen if missing <= 0 else None


def settle(
    problem: storage_limit.StorageLimitProblem | None,
    data_dir: Path,
    *,
    size: int | None = None,
    may_remove: bool = True,
    tight: int = 0,
    source: str | None = None,
    now: datetime | None = None,
) -> tuple[storage_limit.StorageLimitProblem | None, tuple[str, ...]]:
    """What is left of ``problem``, the space a restore lacks (``storage_limit.judge_restore``), once the kept backups may
    make room, and the backups that need a yes. Only the disk is settled so: the instance's own limit refuses as it does.
    ``may_remove=False``: a restore of a hosting panel. ``tight``: what one disk for the work folder and the data may lack
    (``tight_on_one_disk``): it never blocks alone, but the backups named cover it too."""
    if not may_remove or (problem is not None and problem.reason != "disk"):
        return problem, ()
    missing = max(tight, 0 if problem is None else problem.disk_missing_bytes)
    if missing <= 0:
        return problem, ()
    found = forecast(data_dir, missing, size=storage_limit.safety_backup_estimate(data_dir) if size is None else size, source=source, now=now)
    return (None, found.to_allow) if found.enough else (problem, ())


def tight_on_one_disk(data_dir: Path, restored_bytes: int, *, restored_database_bytes: int) -> int:
    """What the one disk of the work folder and the data may lack for a restore, by the estimate; 0 when nothing, with two
    disks, or when it cannot be told. Never raises."""
    try:
        needed = storage_limit.one_disk_needs(data_dir, restored_bytes, restored_database_bytes=restored_database_bytes)
        return max(0, needed - shutil.disk_usage(data_dir).free) if needed else 0
    except Exception as exc:  # noqa: BLE001 — isolation boundary: the question is a hint, the start decides
        logger.warning("Whether a restore fits on its one disk cannot be told: no backup is named for it", exc_info=exc)
        return 0


def outgrown(data_dir: Path, job_ids: Sequence[str], missing: Callable[[], int | None], *, source: str | None = None, now: datetime | None = None) -> bool:
    """Whether a yes for ``job_ids`` is for too few: with the ``missing`` bytes that lack now, a backup it does not name would
    have to go too, or not even all of them are enough. The disk filled up since the list was made: with such a yes the start
    would roll the restore back. Never raises: what cannot be measured refuses nothing, the start measures it."""
    try:
        lacking = missing()
        if lacking is None:
            return False
        found = forecast(data_dir, lacking, size=storage_limit.safety_backup_estimate(data_dir), source=source, now=now)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: the start decides on the room it measures
        logger.warning("Whether the backups allowed are still enough cannot be told", exc_info=exc)
        return False
    return not found.enough or not set(found.to_allow) <= set(job_ids)


def one_disk_needs(data_dir: Path, stage_id: str) -> int:
    """``storage_limit.one_disk_needs`` for the checked copy ``stage_id``."""
    total, database = _copy_bytes(data_dir, stage_id)
    return storage_limit.one_disk_needs(data_dir, total, restored_database_bytes=database)


def _copy_bytes(data_dir: Path, stage_id: str) -> tuple[int, int]:
    """The bytes of a checked copy, all of them and its database's."""
    copy = stage_data_dir(data_dir, stage_id)
    total = sum(path.lstat().st_size for path in copy.rglob("*") if path.is_file() and not path.is_symlink())
    return total, (copy / DATABASE_ENTRY).stat().st_size


@dataclass(frozen=True)
class WaitingRoom:
    """What a restore waiting for room needs now. ``remedy``: ``restart``, the next start has the room or may make it;
    ``allow_removing_backups``, only with a yes nobody gave yet; ``free_space``, room must be freed. ``missing_bytes``: how much
    to free for the next start to apply it without another yes, 0 with ``restart``. ``backups``: the ids of those a yes would
    let go, or of those a yes given lets go; none otherwise."""

    remedy: Literal["restart", "allow_removing_backups", "free_space"]
    missing_bytes: int
    backups: tuple[str, ...]


def waiting_room(data_dir: Path, state: RestoreState, *, estimate: bool = False, now: datetime | None = None) -> WaitingRoom | None:
    """The room the restore ``state`` needs, read now: what its last start measured (``state.needed_bytes``) against the free
    room and the backups of now. ``None`` when it does not wait for room, or when a measure is missing; ``estimate``: then what
    the check's report says is used instead. Never raises."""
    try:
        missing = missing_now(data_dir, state, estimate)
        return None if missing is None else _remedy(data_dir, state, missing, now or datetime.now(UTC))
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a hint for a person, the restore still waits
        logger.warning("What a waiting restore needs cannot be told", exc_info=exc)
        return None


def told(data_dir: Path, state: RestoreState | None, *, named: bool = True, now: datetime | None = None) -> dict[str, Any]:
    """What the app is told of the room of the restore ``state``, as fields of ``RestoreStatus`` and ``RestoreOutcome``: of one
    that waits for room, ``space``, what it needs now; of one that cancelled itself for room, how many of the allowed backups
    went (``removed_backups``) or, when none did, what the safety backup still lacked without them (``missing_bytes``), and
    how many could not be deleted (``stuck_backups``). Empty for any other, or when it cannot be measured. ``named=False``: for
    a reader without a session, nothing on which backups. Never for a hosting panel, whose status has no such field."""
    if state is None:
        return {}
    if state.status == "rolled_back" and state.reason == "allowed_backups_not_enough":
        room = {"removed_backups": state.removed_backups} if state.removed_backups else {"missing_bytes": state.missing_bytes}
        return {name: number for name, number in {**room, "stuck_backups": len(state.stuck_backups)}.items() if number}
    if state.status != "pending" or state.waiting != "no_space":
        return {}
    needs = waiting_room(data_dir, state, now=now)
    if needs is None:
        return {}
    if not named:
        return {"space": RestoreSpaceNeeded(remedy=needs.remedy, missing_bytes=needs.missing_bytes)}
    return {"space": RestoreSpace(remedy=needs.remedy, missing_bytes=needs.missing_bytes, allowed=state.allow_removing_backups is not None, backup_ids=list(needs.backups))}


def missing_now(data_dir: Path, state: RestoreState, estimate: bool) -> int | None:
    """The bytes a waiting restore lacks now (none or less: it has them); ``None`` when it does not wait, or nothing was measured
    and no ``estimate`` is wanted."""
    if state.status != "pending":
        return None
    if state.waiting == "no_space" and state.needed_bytes is not None:
        return state.needed_bytes - shutil.disk_usage(data_dir).free
    if not estimate:
        return None
    return missing_by_report(data_dir, read_report(data_dir, state.stage_id))


def missing_by_report(data_dir: Path, report: StagingReport) -> int:
    """What the disk may lack now for the restore of a checked copy, by its report, as the check itself counts it."""
    restored = report.database_size + report.files_size
    problem = storage_limit.problem_at_confirmation(restored, report.storage_limit_mb, report.storage_limit_locked, data_dir=data_dir, restored_database_bytes=report.database_size)
    return max(tight_on_one_disk(data_dir, restored, restored_database_bytes=report.database_size), problem.disk_missing_bytes if problem is not None else 0)


def _remedy(data_dir: Path, state: RestoreState, missing: int, now: datetime) -> WaitingRoom:
    if missing <= 0:
        return WaitingRoom("restart", 0, ())
    size = storage_limit.safety_backup_estimate(data_dir)
    going = _may_go(data_dir, state, _coming(now), size, now)
    allowed = tuple(item.job.job_id for item in reversed(going) if item.job.job_id in (state.allow_removing_backups or ()))
    short = missing - sum(item.size for item in going)
    if short <= 0:
        return WaitingRoom("restart", 0, allowed)
    if state.allow_removing_backups is None and state.confirmed_via != "panel":
        found = forecast(data_dir, missing, size=size, source=state.source_backup, now=now)
        if found.enough:
            return WaitingRoom("allow_removing_backups", short, found.to_allow)
    return WaitingRoom("free_space", short, allowed)


def _coming(now: datetime) -> jobs.BackupJob:
    """A safety backup not made yet, as the rules weigh it."""
    return jobs.BackupJob(job_id=uuid4().hex, origin=last_backup.SAFETY_ORIGIN, status="running", phase=None, done_bytes=0, total_bytes=0, created_at=now)


def _may_go(data_dir: Path, state: RestoreState, job: jobs.BackupJob, size: int, now: datetime, *, stopped: bool = False) -> list[retention.KeptBackup]:
    """What a start may remove for the restore ``state``, in the order it goes: what the rules take, then the others the
    administrator approved (``_in_order``). With a yes, nothing made after it. ``stopped``: no server runs."""
    kept = _removable(data_dir, state.source_backup)
    ruled: set[Path] = set()
    if state.confirmed_via != "panel":
        policy = retention.policy_of_data_dir(data_dir, stopped=stopped)
        ruled = {item.folder for item in retention.taken_for(data_dir, kept, job, size, policy, now)}
    if state.allowed_at is not None:
        ruled = {item.folder for item in kept if item.folder in ruled and item.job.created_at <= state.allowed_at}
    return _in_order([item for item in kept if item.folder in ruled or item.job.job_id in (state.allow_removing_backups or ())], ruled)


def _free_at(folder: Path) -> int:
    """The free room where ``folder`` is or would be made."""
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    return shutil.disk_usage(folder).free


def not_removable(data_dir: Path, job_ids: Sequence[str], *, source: str | None = None) -> list[str]:
    """Which of ``job_ids`` are not kept backups that may go: unknown, already gone, a path, a restore's safety backup, or
    the one the restore started from."""
    known = {item.job.job_id for item in _removable(data_dir, source)}
    return [job_id for job_id in job_ids if job_id not in known]


class StartRoom:
    """The room of the safety backup a start makes for the restore ``state``: called with the finished backup and its weight
    before it is placed on the volume (``jobs._place_kept``), it removes what may go, or raises ``BackupNoSpaceError`` with
    nothing removed. ``by_estimate`` does it for an archive one disk could not hold. ``record(removed)`` is told how many are
    about to go, then how many did."""

    def __init__(self, data_dir: Path, state: RestoreState, now: datetime, record: Callable[[int], None]) -> None:
        self._data_dir = data_dir
        self._state = state
        self._now = now
        self._record = record
        #: Whether room was asked of the backups: until then what is missing is the work folder's, or came and went.
        self.asked = False
        self._estimated = False
        #: The room the restore needs on the volume, and what of it is missing even without the backups that may go; ``None``
        #: when it has it.
        self.needed: int | None = None
        self.missing: int | None = None
        #: How many backups went.
        self.removed = 0
        #: The ids of those that would have been enough with the others, but could not be removed.
        self.stuck: list[str] = []

    def __call__(self, job: jobs.BackupJob, size: int) -> None:
        total, database = _copy_bytes(self._data_dir, self._state.stage_id)
        growth = storage_limit.restored_growth(self._data_dir, total, restored_database_bytes=database)
        # One disk behind the two folders: the archive in the work folder gives its room back before the data comes.
        one_disk = storage_limit.one_disk_needs(self._data_dir, total, restored_database_bytes=database) > 0
        needed = (max(size, growth) if one_disk else size + growth) + storage_limit.disk_reserve_bytes()
        self._make(job, size, needed, built=size if one_disk else 0)

    def by_estimate(self) -> bool:
        """Once the archive could not be built for want of room: whether it is worth trying again, now that by the estimate
        the room is there, made by the backups that went for it if any had to. Once per start, and only when the work folder is on the data's disk: elsewhere they would
        free nothing it can use. Nothing goes when they would not be enough. Never raises."""
        if self.asked or self._estimated:
            return False
        self._estimated = True
        try:
            needed = one_disk_needs(self._data_dir, self._state.stage_id)
            if needed == 0:
                return False
            size = storage_limit.safety_backup_estimate(self._data_dir)
            # Two devices taken for one disk: the first backup that goes must give the work folder its room, or no other does.
            self._make(_coming(self._now), size, needed, work=None if storage_limit.copy_on_volume(self._data_dir) else work_jobs_dir(self._data_dir))
        except BackupNoSpaceError:
            return False
        except Exception as exc:  # noqa: BLE001 — isolation boundary: the restore then waits, as without the backups' room
            logger.error("The kept backups could not be asked for room", exc_info=exc)
            return False
        return True

    def _make(self, job: jobs.BackupJob, size: int, needed: int, *, built: int = 0, work: Path | None = None) -> None:
        """Free what is missing of ``needed``, or raise ``BackupNoSpaceError``: nothing goes unless it is enough. ``work``: a
        folder whose free room must grow with the first backup that goes, or the others stay. ``built``: what the archive takes
        of that room already, to be asked for again at the next start."""
        missing = needed - shutil.disk_usage(self._data_dir).free
        if missing <= 0:
            self._remind()  # a start before this one may have died between the removal and the reminder
            return
        self.asked = True
        self.needed, self.missing = needed + built, missing
        candidates = _may_go(self._data_dir, self._state, job, size, self._now, stopped=True)
        planned = _enough(candidates, missing)
        if planned is None:
            self.missing = missing - sum(item.size for item in candidates)
            raise BackupNoSpaceError(needed, needed - missing, disk="volume")
        # One nobody can remove is found before the first one goes: without it the others may be removed in vain.
        self.stuck = [item.job.job_id for item in candidates if not retention.can_remove(item)]
        candidates = [item for item in candidates if item.job.job_id not in self.stuck]
        planned = _enough(candidates, missing)
        if planned is None:
            self.missing = missing - sum(item.size for item in candidates)
            raise BackupNoSpaceError(needed, needed - missing, disk="volume")
        # Recorded before the first one goes: a start killed here must not forget that backups went.
        self._record(self.removed + len(planned))
        before = _free_at(work) if work is not None else 0
        for item in candidates:
            if self.missing <= 0:
                break
            if retention.remove_for_restore(item):
                self.removed += 1
                self.missing -= item.size
                if work is not None and _free_at(work) - before < item.size // 2:
                    logger.error("A kept backup removed for a restore gave the work folder no room: another disk, no other goes")
                    self.missing = missing
                    break
                work = None
            else:
                self.stuck.append(item.job.job_id)
        self._record(self.removed)
        self._remind()
        if self.missing > 0:
            raise BackupNoSpaceError(needed, needed - self.missing, disk="volume")
        self.needed = self.missing = None

    def _remind(self) -> None:
        """When this restore removed backups and no sound one is left, the reminder to back up is due at once."""
        if self._state.removed_backups + self.removed == 0:
            return
        try:
            left = _kept(self._data_dir)
        except Exception as exc:  # noqa: BLE001 — isolation boundary: the backups went, a hint never costs the restore too
            logger.warning("The backups left after a restore made room cannot be listed: no reminder", exc_info=exc)
            return
        if not any(last_backup.is_sound(item.job.origin, item.job.warnings) for item in left):
            last_backup.removed_by_restore(self._data_dir, self._now)
