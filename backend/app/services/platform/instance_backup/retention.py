"""The backups an instance keeps, and the clean-up that bounds them (lot FB-24).

A backup that ends ``done`` is kept: its job folder moves from ``backups/.jobs/<id>/`` to ``backups/<kept name>/``
(``jobs.py``, ``paths.kept_folder_name``), with its ``state.json`` beside the archive. ``list_kept`` reads those folders,
the newest first; it is where the Backup tab and the Files page get their table.

The clean-up has two rules, both optional (0 switches a rule off): a total size (``backup_cleanup_max_mb``: when the
kept archives weigh more, the oldest go until they fit) and an age (``backup_cleanup_max_days``: the older ones go).
Whatever the rules say, it never removes:

- **the latest backup**, so an instance always keeps one;
- **the latest sound one** (``last_backup.is_sound``: its database passed the integrity check, and it is no restore's
  safety backup), when the latest is not: the way back from a damaged database;
- the safety backup of a restore not finished yet (``apply.protected_backup``), its way back, and the backup that restore
  started from (``apply.protected_source``), which the administrator starts again from.

It runs after every backup, at every start, and at most once an hour in the scheduler's run (``scheduler.py``); a
self-hosted instance starts with both rules off, a managed one with 250 MB and 30 days (``config/backup.py``). A backup
that finds no room on the volume asks for it before it is placed (``make_room``): what the rules would take once it is
there goes first, only when that is enough.

Only a folder this module lists is removed: a kept name, a plain folder (never a link), a readable ``done`` state whose
id matches the name, an archive that is a regular file. A running job, a failed one, the ``.decrypt-*`` folders and the
loose files an older ``dev.py backup create`` left in ``backups/`` are none of its business and stay as they are.
"""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
import stat
from collections.abc import Callable, Sequence
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from sqlalchemy.exc import OperationalError

from backend.app.db import session as db_session
from backend.app.logging_config import get_logger
from backend.app.services.platform.instance_backup import jobs, last_backup
from backend.app.services.platform.instance_backup.manifest import BackupOrigin
from backend.app.services.platform.instance_backup.paths import backups_dir, database_path, is_kept_name, is_plain_dir, kept_dir, kept_folder_name

logger = get_logger(__name__)

#: A megabyte of the size rule: 1024 × 1024 bytes, as the rest of the app counts storage.
_MB = 1024 * 1024
#: Why a kept backup goes: one of the two rules, or the room of a restore's safety backup (``restore_room.py``).
CleanupReason = Literal["age", "space", "restore"]


@dataclass(frozen=True)
class KeptBackup:
    """A finished backup the instance keeps: its state, its folder, and the size of its archive on disk (bytes)."""

    job: jobs.BackupJob
    folder: Path
    size: int


@dataclass(frozen=True)
class CleanupPolicy:
    """The two rules of the clean-up; 0 switches a rule off."""

    max_mb: int = 0
    max_days: int = 0


def list_kept(data_dir: Path) -> list[KeptBackup]:
    """The backups kept in ``backups/``, the newest first. Anything that is not a finished backup in a kept folder (see the
    module) is left out; reading never raises."""
    root = backups_dir(data_dir)
    if not is_plain_dir(root):
        return []
    found: list[KeptBackup] = []
    try:
        entries = list(root.iterdir())
    except OSError:
        return []
    for folder in entries:
        kept = _read_kept(folder)
        if kept is not None:
            found.append(kept)
    found.sort(key=lambda item: item.job.created_at, reverse=True)
    return found


def newest_kept(data_dir: Path, origin: BackupOrigin) -> tuple[KeptBackup | None, bool]:
    """The newest kept backup made as ``origin``, and whether everything was read. ``list_kept`` leaves out what cannot be
    read, so «none» and «nobody can tell» look the same there: here ``(None, True)`` is the first, ``(None, False)`` the
    second. ``backups/`` as a link or a file, and a kept backup as a link, which are never looked into, count as not read.
    Never raises."""
    root = backups_dir(data_dir)
    try:
        if not is_plain_dir(root):
            return None, not os.path.lexists(root)
        entries = list(root.iterdir())
    except OSError:
        return None, False
    found: list[KeptBackup] = []
    everything_read = True
    for folder in entries:
        try:
            kept = _kept_in(folder) if _may_be_kept(folder) else None
            everything_read = everything_read and not (is_kept_name(folder.name) and folder.is_symlink())
        except (jobs.BackupJobUnreadableError, OSError, TypeError, ValueError):  # the last two: a field of a type no state has
            everything_read = False
            continue
        if kept is not None and kept.job.origin == origin:
            found.append(kept)
    return max(found, key=lambda item: item.job.created_at, default=None), everything_read


def _read_kept(folder: Path) -> KeptBackup | None:
    """``folder`` as a kept backup, or ``None`` when it is not one or cannot be read."""
    if not _may_be_kept(folder):
        return None
    try:
        return _kept_in(folder)
    except (jobs.BackupJobUnreadableError, OSError):
        return None


def _may_be_kept(folder: Path) -> bool:
    """Whether ``folder`` is a plain folder with the name of a kept backup."""
    return is_kept_name(folder.name) and is_plain_dir(folder)


def _kept_in(folder: Path) -> KeptBackup | None:
    """The kept backup in ``folder`` (``_may_be_kept``), or ``None`` when what it holds is none. What cannot be read raises:
    ``BackupJobUnreadableError`` for its state, ``OSError`` for the rest."""
    try:
        job = jobs._read_state(folder)  # noqa: SLF001 — the same package reads the state it writes
    except jobs.BackupJobUnreadableError:
        raise
    except jobs.BackupJobNotFoundError:
        return None
    if job.status != "done" or not job.file_name or Path(job.file_name).name != job.file_name or not folder.name.endswith(f"-{job.job_id[:8]}"):
        return None
    try:
        info = (folder / job.file_name).lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        return None
    return KeptBackup(job=job, folder=folder, size=info.st_size)


def _always_kept(kept: Sequence[KeptBackup]) -> frozenset[Path]:
    """The folders no rule takes among ``kept``: the latest backup's, and the latest sound one's."""
    ordered = sorted(kept, key=lambda item: item.job.created_at, reverse=True)
    sound = [item for item in ordered if last_backup.is_sound(item.job.origin, item.job.warnings)]
    return frozenset(item.folder for item in (*ordered[:1], *sound[:1]))


def plan_cleanup(kept: Sequence[KeptBackup], policy: CleanupPolicy, now: datetime) -> list[tuple[KeptBackup, CleanupReason]]:
    """The backups to remove under ``policy`` at ``now``, each with the rule that takes it: never the latest, nor the latest
    sound one. The age rule goes first (a backup older than ``max_days`` days); then, while what is left weighs more than
    ``max_mb``, the oldest of it goes, until it fits or only those two are left."""
    ordered = sorted(kept, key=lambda item: item.job.created_at, reverse=True)
    always = _always_kept(ordered)
    plan: list[tuple[KeptBackup, CleanupReason]] = []
    left: list[KeptBackup] = []
    for item in ordered:
        if policy.max_days > 0 and item.folder not in always and now - item.job.created_at > timedelta(days=policy.max_days):
            plan.append((item, "age"))
        else:
            left.append(item)
    if policy.max_mb > 0:
        excess = sum(item.size for item in left) - policy.max_mb * _MB
        for item in reversed(left):
            if excess <= 0:
                break
            if item.folder not in always:
                plan.append((item, "space"))
                excess -= item.size
    return plan


def read_policy() -> CleanupPolicy:
    """The clean-up the administrator set (or the profile gives while nobody did), read from the database in this thread. A
    value that is not a whole number of zero or more, a database without the setting, a failure: that rule is off."""
    try:
        from sqlalchemy import select  # noqa: PLC0415 — only when a policy is read
        from sqlalchemy.orm import Session  # noqa: PLC0415

        from backend.app.db.models import GlobalSetting  # noqa: PLC0415
        from backend.app.schemas.settings import SETTINGS_REGISTRY  # noqa: PLC0415
        from backend.app.services.accounts.global_settings_service import effective_stored_value  # noqa: PLC0415

        keys = (SETTINGS_REGISTRY.global_.BACKUP_CLEANUP_MAX_MB.key, SETTINGS_REGISTRY.global_.BACKUP_CLEANUP_MAX_DAYS.key)
        with Session(db_session.get_sync_engine()) as session:
            rows = {row.key: row for row in session.execute(select(GlobalSetting).where(GlobalSetting.key.in_(keys))).scalars()}  # type: ignore[attr-defined]
        values = [_whole_number(effective_stored_value(key, rows.get(key)), rows.get(key)) for key in keys]
        return CleanupPolicy(max_mb=values[0], max_days=values[1])
    except OperationalError as exc:
        # A database that does not hold the settings yet (never started, or not migrated): expected, no traceback.
        logger.warning("The clean-up rules of the kept backups are not in the database: the clean-up stays off", error=str(exc.orig)[:200])
        return CleanupPolicy()
    except Exception as exc:  # noqa: BLE001 — a clean-up that cannot read its rules removes nothing; the cause is logged
        logger.warning("The clean-up rules of the kept backups cannot be read: the clean-up stays off", exc_info=exc)
        return CleanupPolicy()


def policy_of_data_dir(data_dir: Path, *, stopped: bool = False) -> CleanupPolicy:
    """The clean-up rules in the database of ``data_dir``, read directly and never through the process's engine: a restore asks
    them for the data directory it restores into, before its database is opened. As ``storage_limit.limit_of_data_dir`` does,
    the database is opened immutable, so that nothing is written beside it, and what a server has not checkpointed yet is
    not seen; with ``stopped`` (a start, which no server shares the data with) it is seen. Rules that cannot be read are
    off. Never raises."""
    try:
        from types import SimpleNamespace  # noqa: PLC0415 — only when a restore lacks room

        from backend.app.db.models import GlobalSetting  # noqa: PLC0415
        from backend.app.schemas.settings import SETTINGS_REGISTRY  # noqa: PLC0415
        from backend.app.services.accounts.global_settings_service import effective_stored_value  # noqa: PLC0415

        database = database_path(data_dir).resolve()
        if not database.is_file():
            return CleanupPolicy()
        keys = (SETTINGS_REGISTRY.global_.BACKUP_CLEANUP_MAX_MB.key, SETTINGS_REGISTRY.global_.BACKUP_CLEANUP_MAX_DAYS.key)
        with closing(sqlite3.connect(f"{database.as_uri()}?{'mode=ro' if stopped else 'immutable=1'}", uri=True)) as connection:
            found = connection.execute(f'SELECT key, value, updated_by_user_id FROM "{GlobalSetting.__tablename__}" WHERE key IN (?, ?)', keys).fetchall()
        rows = {key: SimpleNamespace(value=value, updated_by_user_id=user) for key, value, user in found}
        values = [_whole_number(effective_stored_value(key, rows.get(key)), rows.get(key)) for key in keys]  # type: ignore[arg-type]
        return CleanupPolicy(max_mb=values[0], max_days=values[1])
    except Exception as exc:  # noqa: BLE001 — isolation boundary: rules that cannot be read remove nothing; the cause is logged
        logger.warning("The clean-up rules of the data directory cannot be read: a restore removes no backup by them", exc_info=exc)
        return CleanupPolicy()


def _whole_number(effective: str | None, row: object | None) -> int:
    """The number a setting holds, ``effective`` (a profile's value) first, then its row; 0 for anything else."""
    text = effective if effective is not None else (getattr(row, "value", None) if row is not None else None)
    if text is None:
        return 0
    text = str(text).strip()
    return int(text) if re.fullmatch(r"\d{1,9}", text) else 0


def _protected(data_dir: Path) -> Callable[[KeptBackup], bool]:
    """Which kept backups the clean-up never removes: the safety backup of a restore not finished yet, or every safety
    backup when the state of the restore cannot be read or there is none (``apply.protected_backup``); and the backup that
    restore started from (``apply.protected_source``)."""
    from backend.app.services.platform.instance_backup.apply import EVERY_SAFETY_BACKUP, protected_backup, protected_source  # noqa: PLC0415 — apply reads this package

    protected, source = protected_backup(data_dir), protected_source(data_dir)
    if protected == EVERY_SAFETY_BACKUP:
        return lambda item: item.job.origin == last_backup.SAFETY_ORIGIN or item.job.job_id == source
    return lambda item: item.folder.name == protected or item.job.job_id == source


def remove_stray_safety_backups(data_dir: Path) -> tuple[str, ...]:
    """Remove the safety backups the last restore made and no longer needs (CLD-3c): one a start made and was killed
    before it wrote the journal that names it, the retry then settled; or the one it did not get to remove. Only once
    the state says a restore was settled (``committed`` or ``rolled_back``): a pending restore may be making its safety
    backup in another process, before its journal names it; and without any state (none, or an unreadable one set aside
    by ``--recover previous``) a safety backup may be the only copy of the data of before, so it stays as a kept backup.
    Only those made since that restore was confirmed: an older one belongs to an earlier restore, and may be the only
    copy of the data of before it (the archive restored after ``--recover previous``), so it stays as a kept backup.
    None when the state of the restore cannot be read; the ids removed. Never raises."""
    from backend.app.services.platform.instance_backup.apply import ACTIVE, RestoreStateUnreadableError, read_restore  # noqa: PLC0415 — apply reads this package

    try:
        try:
            state = read_restore(data_dir)
        except RestoreStateUnreadableError:
            return ()
        if state is None or state.status in ACTIVE:
            return ()
        return remove_safety_backups_since(data_dir, state.confirmed_at)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a clean-up never stops a start
        logger.error("The clean-up of the stray safety backups failed", exc_info=exc)
    return ()


def remove_safety_backups_since(data_dir: Path, since: datetime, *, keep: str | None = None) -> tuple[str, ...]:
    """Remove the kept safety backups made at ``since`` or later, but the folder ``keep``: those of one restore, confirmed
    at ``since``. The ids removed; a folder that cannot be removed is logged and stays."""
    removed: list[str] = []
    for item in list_kept(data_dir):
        if item.job.origin != last_backup.SAFETY_ORIGIN or item.job.created_at < since or item.folder.name == keep:
            continue
        try:
            shutil.rmtree(item.folder)
        except OSError as exc:
            logger.warning("A safety backup no restore needs could not be removed", job_id=item.job.job_id, exc_info=exc)
            continue
        removed.append(item.job.job_id)
        logger.info("Safety backup no restore needs removed", job_id=item.job.job_id, size_bytes=item.size)
    return tuple(removed)


def apply_cleanup(data_dir: Path, policy: CleanupPolicy | None = None, *, now: datetime | None = None) -> tuple[str, ...]:
    """Remove the kept backups ``policy`` (default: the rules in the database) takes at ``now``; the ids removed. Never
    raises: a folder that cannot be removed is logged and the others still go."""
    try:
        policy = policy if policy is not None else read_policy()
        if policy.max_mb <= 0 and policy.max_days <= 0:
            return ()
        protected = _protected(data_dir)
        kept = [item for item in list_kept(data_dir) if not protected(item)]
        return _remove(plan_cleanup(kept, policy, now or datetime.now(UTC)))
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a clean-up never stops a backup, a start or a scheduler run
        logger.error("The clean-up of the kept backups failed", exc_info=exc)
    return ()


def make_room(data_dir: Path, coming: jobs.BackupJob, size: int, missing: int, policy: CleanupPolicy | None = None, *, now: datetime | None = None) -> bool:
    """Free ``missing`` bytes of the volume for the finished backup ``coming``, whose archive weighs ``size``: remove what the
    clean-up would take once it is kept, and only when that is enough; otherwise nothing goes. Whether something went.

    ``coming`` counts in the rules, but not as one of the backups there are: the latest and the latest sound of those stay
    until it is placed, since a move that fails must not leave the instance without a backup. Never raises."""
    try:
        policy = policy if policy is not None else read_policy()
        protected = _protected(data_dir)
        kept = [item for item in list_kept(data_dir) if not protected(item)]
        plan = _plan_with(data_dir, kept, coming, size, policy, now or datetime.now(UTC))
        if sum(item.size for item, _reason in plan) < missing:
            return False
        return bool(_remove(plan))
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a clean-up that fails leaves the backup its own refusal
        logger.error("The clean-up of the kept backups before a new one failed", job_id=coming.job_id, exc_info=exc)
    return False


def _plan_with(data_dir: Path, kept: Sequence[KeptBackup], coming: jobs.BackupJob, size: int, policy: CleanupPolicy, now: datetime) -> list[tuple[KeptBackup, CleanupReason]]:
    """What the rules take among ``kept`` once ``coming`` is one of them, but never the latest nor the latest sound of ``kept``."""
    new = KeptBackup(job=coming, folder=kept_dir(data_dir, kept_folder_name(coming.created_at, coming.origin, coming.job_id)), size=size)
    stay = _always_kept(kept) | {new.folder}
    return [(item, reason) for item, reason in plan_cleanup([*kept, new], policy, now) if item.folder not in stay]


def taken_for(data_dir: Path, kept: Sequence[KeptBackup], coming: jobs.BackupJob, size: int, policy: CleanupPolicy, now: datetime) -> list[KeptBackup]:
    """What the rules may remove among ``kept`` for the safety backup ``coming`` of ``size`` bytes (``restore_room.py``)."""
    return [item for item, _reason in _plan_with(data_dir, kept, coming, size, policy, now)]


def can_remove(item: KeptBackup) -> bool:
    """Whether the folder of a kept backup may be removed, asked before any goes for a restore; a no is logged as a removal
    that failed. A yes is no promise: the file system decides."""
    if os.access(item.folder, os.R_OK | os.W_OK | os.X_OK) and os.access(item.folder.parent, os.W_OK | os.X_OK):
        return True
    logger.warning("A kept backup could not be removed", job_id=item.job.job_id, reason="restore", error="folder_not_writable")
    return False


def remove_for_restore(item: KeptBackup) -> bool:
    """Remove a kept backup for the room of a restore's safety backup: whether it went."""
    return bool(_remove([(item, "restore")]))


def _remove(plan: Sequence[tuple[KeptBackup, CleanupReason]]) -> tuple[str, ...]:
    """Remove the folders of a plan; the ids removed. One that cannot be removed is logged and the others still go."""
    removed: list[str] = []
    for item, reason in plan:
        try:
            shutil.rmtree(item.folder)
        except OSError as exc:
            logger.warning("A kept backup could not be removed", job_id=item.job.job_id, reason=reason, exc_info=exc)
            continue
        removed.append(item.job.job_id)
        logger.info("Kept backup removed", job_id=item.job.job_id, reason=reason, size_bytes=item.size, origin=item.job.origin)
    return tuple(removed)
