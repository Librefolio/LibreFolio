"""What a run killed outright leaves in clear, removed at every start (lot B4b, B-23; decision N66).

A run killed outright (a power cut, ``kill -9``, a container stopped past its grace period) cannot clean up behind
itself, and three runs of the backup leave clear data on disk while they work:

- the check of a secure backup decrypts it into its copy (``.restore/stage/<id>/archive.zip``) until it is unpacked;
- ``dev.py backup inspect`` decrypts one into a folder ``backups/.decrypt-<random>/``;
- a backup writes the database's copy and the clear zip into its job folder (``backups/.jobs/<id>/``): a secure one
  keeps them there until it is encrypted.

Their work files are in the work folder (CLD-3b, ``config/work_dir.py``), which ``sweep_work_folder`` empties at every
start, before anything reads the data (the step ``work-folders``): the jobs still running are skipped, since the server
and the command line share the folder.

``sweep_backup_leftovers`` removes the rest at every start (the step ``backup-leftovers``, right after ``restore-commit``),
each under its own rule: nothing a running process holds (the run lock of the backups, the lock of the checks, an
``inspect`` younger than an hour), nothing through a link. It never raises: after ``restore-commit`` a step that raises
would stop every start of the server.
"""

from __future__ import annotations

import shutil
import stat
from datetime import UTC, datetime, timedelta
from pathlib import Path

from backend.app.config import get_data_dir
from backend.app.logging_config import get_logger
from backend.app.services.platform.instance_backup import jobs, restore_jobs, retention
from backend.app.services.platform.instance_backup.paths import (
    BACKUP_WORK_PREFIX,
    CHECK_WORK_PREFIX,
    INSPECT_WORK_PREFIX,
    STAGE_LOCK_FILE,
    STAGE_WORK_PREFIX,
    UPLOAD_FOLDER,
    backups_dir,
    check_state_path,
    checks_dir,
    is_job_id,
    is_plain_dir,
    lock_path,
    restore_dir,
    stages_dir,
    work_jobs_dir,
)
from backend.app.services.platform.instance_backup.staging import remove_stage

logger = get_logger(__name__)

#: The folders ``dev.py backup inspect`` decrypts a secure backup into, in ``backups/``.
DECRYPT_FOLDER_PREFIX = ".decrypt-"
#: How old such a folder must be before anyone removes it: a younger one may be another ``inspect``'s, still running.
DECRYPT_FOLDER_LIFETIME = timedelta(hours=1)


def remove_stale_decrypt_folders(backups: Path, *, now: datetime | None = None, prefix: str = DECRYPT_FOLDER_PREFIX) -> int:
    """Remove the ``<prefix>*`` folders of ``backups`` older than ``DECRYPT_FOLDER_LIFETIME``, with what they hold; how
    many. A younger one may be another run's; a link or a file of that name is never followed nor removed. The default
    prefix is the one an earlier version used in ``backups/``; ``inspect`` works in the work folder (``inspect-*``)."""
    if not is_plain_dir(backups):
        return 0
    cutoff = (now or datetime.now(UTC)).timestamp() - DECRYPT_FOLDER_LIFETIME.total_seconds()
    removed = 0
    for entry in backups.glob(f"{prefix}*"):
        try:
            info = entry.lstat()
        except OSError:
            continue
        if stat.S_ISDIR(info.st_mode) and info.st_mtime < cutoff:
            shutil.rmtree(entry, ignore_errors=True)
            removed += 1
    return removed


def sweep_backup_leftovers(data_dir: Path | None = None) -> None:
    """Remove what runs killed outright left in clear: the checks a stopped server left running and the decrypted
    archives in the copies, the ``inspect`` folders older than an hour, the work files of the backups that died with
    their process, the jobs past their hour, and (FB-24) the kept backups the clean-up rules take. Never raises: a part
    that fails is logged, and the others still run.
    """
    data_dir = data_dir or get_data_dir()
    counts = {"checks_interrupted": 0, "decrypted_archives": 0, "decrypt_folders": 0, "jobs_interrupted": 0, "jobs_expired": 0, "safety_backups": 0, "backups_cleaned": 0}

    def restore() -> None:
        counts["checks_interrupted"] = restore_jobs.prune(data_dir)
        counts["decrypted_archives"] = restore_jobs.remove_stray_decrypted_archives(data_dir)

    def decrypt_folders() -> None:
        counts["decrypt_folders"] = remove_stale_decrypt_folders(backups_dir(data_dir))

    def backup_jobs() -> None:
        counts["jobs_interrupted"] = jobs.end_interrupted_jobs(data_dir)
        counts["jobs_expired"] = jobs.remove_expired_jobs(data_dir)

    def safety_backups() -> None:
        counts["safety_backups"] = len(retention.remove_stray_safety_backups(data_dir))

    def kept_backups() -> None:
        counts["backups_cleaned"] = len(retention.apply_cleanup(data_dir))

    for part, run in (("restore", restore), ("decrypt_folders", decrypt_folders), ("jobs", backup_jobs), ("safety_backups", safety_backups), ("kept_backups", kept_backups)):
        try:
            run()
        except Exception as exc:
            logger.error("A cleanup of backup leftovers failed", part=part, error=type(exc).__name__)
    if any(counts.values()):
        logger.info("Backup leftovers removed at startup", **counts)


def sweep_work_folder(data_dir: Path | None = None, *, now: datetime | None = None) -> int:
    """Empty the ``jobs/`` folder of the work folder (CLD-3b): how many entries were removed. Skipped, since the server
    and the command line share it: the backup folders while a backup runs (its run lock is held), the uploads and the
    decrypted archives while a check runs (the lock of the checks), an ``inspect`` folder younger than
    ``DECRYPT_FOLDER_LIFETIME``. Never the work folder itself; nothing through a link. A missing folder is nothing to do.

    CLD-3c: the copy of a checked archive (``stage-<id>``) is kept for the restore not finished yet
    (``apply.protected_stage``, every copy when its state cannot be read) and while a check runs. Any other copy goes, and
    with it its report and the state of its check: a check whose copy is gone can no longer be confirmed.
    """
    data_dir = data_dir or get_data_dir()
    folder = work_jobs_dir(data_dir)
    if not is_plain_dir(folder):
        return 0
    from backend.app.services.platform.instance_backup.apply import EVERY_STAGE, protected_stage  # noqa: PLC0415 — apply imports this package

    backup_runs = jobs._lock_held(lock_path(data_dir))
    check_runs = jobs._lock_held(stages_dir(data_dir) / STAGE_LOCK_FILE)
    protected = protected_stage(data_dir)
    cutoff = (now or datetime.now(UTC)).timestamp() - DECRYPT_FOLDER_LIFETIME.total_seconds()
    removed = 0
    for entry in list(folder.iterdir()):
        name = entry.name
        if (name.startswith(BACKUP_WORK_PREFIX) and backup_runs) or ((name == UPLOAD_FOLDER or name.startswith(CHECK_WORK_PREFIX) or name.startswith(STAGE_WORK_PREFIX)) and check_runs):
            continue
        stage_id = name.removeprefix(STAGE_WORK_PREFIX) if name.startswith(STAGE_WORK_PREFIX) else None
        if stage_id is not None and protected in (stage_id, EVERY_STAGE):
            continue
        try:
            info = entry.lstat()
        except FileNotFoundError:
            continue
        if name.startswith(INSPECT_WORK_PREFIX) and info.st_mtime >= cutoff:
            continue
        if stat.S_ISDIR(info.st_mode):
            shutil.rmtree(entry, ignore_errors=True)
        else:
            entry.unlink(missing_ok=True)
        if stage_id is not None and is_job_id(stage_id):
            _forget_check(data_dir, stage_id)
        removed += 1
    if removed:
        logger.info("Work folder emptied at startup", removed=removed, backup_running=backup_runs, check_running=check_runs)
    return removed


def _forget_check(data_dir: Path, stage_id: str) -> None:
    """The report and the state of a check whose copy the start removed (CLD-3c); never raises."""
    try:
        remove_stage(data_dir, stage_id)
        if is_plain_dir(restore_dir(data_dir)) and is_plain_dir(checks_dir(data_dir)):
            check_state_path(data_dir, stage_id).unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("The check of a copy the start removed could not be forgotten: it goes when it expires", stage_id=stage_id, exc_info=exc)
