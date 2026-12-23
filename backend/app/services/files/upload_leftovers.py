"""The half-written uploads a run killed outright leaves, removed at every start (UP-1, release 1.5)."""

from __future__ import annotations

from backend.app.config import get_data_dir
from backend.app.logging_config import get_logger
from backend.app.utils.runtime.upload_files import remove_abandoned_uploads

logger = get_logger(__name__)

#: The folders of the data directory an upload is written into: the uploaded files and the broker reports.
UPLOAD_FOLDERS = ("custom-uploads", "broker_reports")


def sweep_upload_leftovers() -> None:
    """Remove the provisional files nobody is writing from the folders of the uploads (the step ``upload-leftovers``).

    Several workers share the folders: a file one of them is receiving is left to it. Never raises: it comes after
    ``restore-commit``, where a step that raises would stop every start.
    """
    for name in UPLOAD_FOLDERS:
        try:
            removed = remove_abandoned_uploads(get_data_dir() / name)
        except Exception as exc:  # noqa: BLE001 — isolation boundary: a clean-up never stops a start
            logger.error("The clean-up of half-written uploads failed", folder=name, error=type(exc).__name__)
            continue
        if removed:
            logger.info("Half-written uploads removed at startup", folder=name, removed=removed)
