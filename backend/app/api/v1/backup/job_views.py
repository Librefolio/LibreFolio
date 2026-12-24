"""What the routes of the instance backup share: a job as the API shows it, and the errors with their stable codes.

``instance.py`` (administrators, with a session) and ``panel.py`` (a hosting panel, with a token) run the same jobs of
``services/platform/instance_backup/jobs.py``; only the caller differs. A caller limited to one ``origin`` sees only the
jobs started with it: any other job id answers as one that does not exist.
"""

from fastapi import HTTPException, Response, status
from fastapi.responses import FileResponse

from backend.app.config import get_data_dir
from backend.app.logging_config import get_logger
from backend.app.schemas.backup import InstanceBackupContentParts, InstanceBackupEntry, InstanceBackupJob
from backend.app.services.platform import storage_limit
from backend.app.services.platform.instance_backup import jobs, retention
from backend.app.services.platform.instance_backup.envelope import FILE_SUFFIX
from backend.app.services.platform.instance_backup.manifest import BackupOrigin
from backend.app.services.platform.instance_backup.paths import BackupPathError
from backend.app.services.platform.instance_backup.sealed import FILE_SUFFIX as SEALED_SUFFIX
from backend.app.utils.runtime.http_errors import coded_http_error

logger = get_logger(__name__)

NOT_FOUND = {"description": "No backup job has this id, or its archive is gone (code `backup_job_not_found`)"}
START_RESPONSES = {
    409: {"description": "Another backup is running (code `backup_busy`). The detail adds `job_id` and `origin` of the running backup when the caller can read it: the Backup tab always, the hosting panel for a backup of its own (B-8)"},
    500: {"description": "The backup could not start: the backups folder of the data directory is a link or a file (code `backup_folder_unusable`), or it cannot be written (code `backup_failed`)"},
    507: {"description": "Not enough free space to start the backup (code `backup_no_space`), or, for a backup started by hand, the space limit would be passed even after the clean-up of the kept backups (code `storage_limit_exceeded`, with `required_mb` and `disk_missing_bytes`)"},
}
FILE_RESPONSES = {
    200: {"content": {"application/zip": {}, "application/octet-stream": {}, "application/x-tar": {}}, "description": "The backup archive: a .zip, the .lfbk envelope of a secure backup, or the .tar of a hosting panel's sealed one"},
    404: NOT_FOUND,
    409: {"description": "The job has not produced an archive: still running, or failed (code `backup_job_not_ready`)"},
}
DELETE_RESPONSES = {404: NOT_FOUND, 409: {"description": "The job is still running (code `backup_job_running`)"}}


def job_view(job: jobs.BackupJob) -> InstanceBackupJob:
    """The job as the API shows it: the archive's SHA-256 once done (L3), never the list of the files left out."""
    return InstanceBackupJob(
        job_id=job.job_id,
        status=job.status,
        phase=job.phase,
        done_bytes=job.done_bytes,
        total_bytes=job.total_bytes,
        created_at=job.created_at,
        finished_at=job.finished_at,
        file_name=job.file_name,
        file_size=job.file_size,
        file_sha256=job.file_sha256 if job.status == "done" else None,
        warnings=list(job.warnings),
        error_code=job.error_code,
        encrypted=job.encrypted,
        instance_key_included=job.instance_key_included,
        sealed=job.sealed,
        sealed_recipients=list(job.sealed_recipients),
    )


def entry_view(job: jobs.BackupJob) -> InstanceBackupEntry:
    """A kept backup as the administrators' list shows it: its job (as ``job_view``), its origin, and what it holds once
    restored when its state recorded it (A10)."""
    parts = None
    if job.content_bytes is not None:
        database, uploads, reports = job.content_database_bytes or 0, job.content_uploads_bytes or 0, job.content_broker_reports_bytes or 0
        parts = InstanceBackupContentParts(database_bytes=database, uploads_bytes=uploads, broker_reports_bytes=reports, other_bytes=max(0, job.content_bytes - database - uploads - reports))
    return InstanceBackupEntry(**job_view(job).model_dump(), origin=job.origin, content_bytes=job.content_bytes, content_parts=parts)


def start_job(origin: BackupOrigin, password: str | None = None, recipients: tuple[str, ...] | None = None) -> InstanceBackupJob:
    """Start a backup in the background; its first state. 409 while another runs, 507 on a full disk, 500 when it cannot
    start.

    ``password``: a secure backup (the Backup tab only; the hosting panel's backups never take one). ``recipients``: a
    sealed backup (the hosting panel's, L3).
    """
    if origin == "ui":
        _make_room_for_a_manual_backup()
    try:
        job = jobs.start_backup(origin=origin, password=password, recipients=recipients) if recipients else jobs.start_backup(origin=origin, password=password)
    except jobs.BackupBusyError as exc:
        refusal = coded_http_error(status.HTTP_409_CONFLICT, "backup_busy", "Another backup is running")
        running = exc.running
        # B-8: the running backup, to a caller that can read it, so the Backup tab follows one whose start answer was lost:
        # the tab reads every job, the hosting panel only its own.
        if running is not None and (origin == "ui" or running.origin == origin):
            refusal.detail = {**refusal.detail, "job_id": running.job_id, "origin": running.origin}
        raise refusal from None
    except BackupPathError:
        logger.error("Instance backup could not start: the backups folder of the data directory is not a plain folder", origin=origin)
        raise coded_http_error(status.HTTP_500_INTERNAL_SERVER_ERROR, "backup_folder_unusable", "The backups folder of the data directory is not a plain folder") from None
    except OSError as exc:
        if jobs.out_of_space(exc):
            logger.warning("Instance backup could not start: not enough free space", origin=origin)
            raise coded_http_error(status.HTTP_507_INSUFFICIENT_STORAGE, "backup_no_space", "Not enough free space to start the backup") from None
        logger.error("Instance backup could not start", origin=origin, error=f"{type(exc).__name__}: {exc.strerror or exc}")
        raise coded_http_error(status.HTTP_500_INTERNAL_SERVER_ERROR, "backup_failed", "The backup could not start") from None
    return job_view(job)


def _make_room_for_a_manual_backup() -> None:
    """The space limit (C8): a backup started by hand that would take the data past it first tries the automatic clean-up of
    the kept backups, and is refused (507, ``storage_limit_exceeded``) if it would still pass it. What it adds is estimated
    as what the archive carries (``backup_estimate_bytes``), not compressed. A disk that lacks room by that estimate is no
    reason to refuse, nor to clean up: the job weighs the real archive, makes room for it by the clean-up's rules or ends
    ``backup_no_space`` (``jobs._place_kept``). The backups of a hosting panel and of the command line are never refused:
    they are made, and the clean-up follows them."""
    problem = storage_limit.problem_for_added(storage_limit.backup_estimate_bytes())
    if problem is None or problem.reason == "disk":
        return
    removed = retention.apply_cleanup(get_data_dir())
    problem = storage_limit.problem_for_added(storage_limit.backup_estimate_bytes())
    if problem is None or problem.reason == "disk":
        logger.info("A backup started by hand fits the space limit after the clean-up", removed=len(removed))
        return
    logger.warning("Backup refused: no room for it", reason=problem.reason, limit_mb=problem.limit_mb, required_bytes=problem.required_bytes, disk_missing_bytes=problem.disk_missing_bytes, cleaned=len(removed))
    raise HTTPException(status_code=status.HTTP_507_INSUFFICIENT_STORAGE, detail=storage_limit.storage_limit_detail(problem))


def _not_found(message: str = "No such backup job") -> HTTPException:
    return coded_http_error(status.HTTP_404_NOT_FOUND, "backup_job_not_found", message)


def _job(job_id: str, origin: BackupOrigin | None) -> jobs.BackupJob:
    """The job ``job_id``, when ``origin`` is None or the job's own: otherwise, and when there is none, 404."""
    try:
        job = jobs.get_job(job_id)
    except jobs.BackupJobNotFoundError:
        raise _not_found() from None
    if origin is not None and job.origin != origin:
        raise _not_found()
    return job


def read_job(job_id: str, *, origin: BackupOrigin | None = None) -> InstanceBackupJob:
    """The state of a job; 404 when there is none (or not of ``origin``)."""
    return job_view(_job(job_id, origin))


def job_file(job_id: str, *, origin: BackupOrigin | None = None) -> FileResponse:
    """The archive of a finished job, never cached; 404 when there is none (or not of ``origin``), 409 before its end."""
    if origin is not None:
        _job(job_id, origin)
    try:
        path, name = jobs.job_archive(job_id)
    except jobs.BackupJobNotFoundError:
        raise _not_found("No such backup archive") from None
    except jobs.BackupJobStateError:
        raise coded_http_error(status.HTTP_409_CONFLICT, "backup_job_not_ready", "The backup has no archive yet") from None
    # A secure backup's envelope is not a zip: a browser or a mail filter must not take it for one. A sealed one is a tar.
    media_type = "application/x-tar" if name.endswith(SEALED_SUFFIX) else "application/octet-stream" if name.endswith(FILE_SUFFIX) else "application/zip"
    return FileResponse(path, media_type=media_type, filename=name, headers={"Cache-Control": "no-store"})


def remove_job(job_id: str, *, origin: BackupOrigin | None = None) -> Response:
    """Delete a finished job and its archive; 404 when there is none (or not of ``origin``), 409 while it runs."""
    if origin is not None:
        _job(job_id, origin)
    try:
        jobs.delete_job(job_id)
    except jobs.BackupJobNotFoundError:
        raise _not_found() from None
    except jobs.BackupJobStateError:
        raise coded_http_error(status.HTTP_409_CONFLICT, "backup_job_running", "The backup is still running") from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)
