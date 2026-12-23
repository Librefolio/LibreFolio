"""The things an administrator should look at, beside the security checks (lot CF-7d).

Settings shows them as dots and numbers only: on a tab, on a section of its menu and on the row to look at. So a notice
carries no text: which one it is, where it belongs and how serious it is. Three sources, each on its own: one that
cannot be read gives no notice, and the others stay.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from backend.app.config import get_data_dir
from backend.app.logging_config import get_logger
from backend.app.services.platform.instance_backup.apply import read_restore
from backend.app.services.platform.scheduler.state import SchedulerState, load_state
from backend.app.services.platform.storage_limit import BYTES_PER_MB
from backend.app.services.platform.storage_usage import measure_storage, read_limit

logger = get_logger(__name__)

#: A scheduler job is a notice from this many runs in a row that raised.
SCHEDULER_FAILURES_IN_A_ROW = 3
#: The space is a notice above this share of the limit.
STORAGE_NEAR_LIMIT_PERCENT = 90

NoticeId = Literal["scheduler.current_price", "scheduler.history_sync", "scheduler.profile_read", "storage.near_limit", "backup.restore_rolled_back"]


@dataclass(frozen=True)
class AdminNotice:
    notice_id: NoticeId
    tab: Literal["admin", "backup"]
    section: Literal["sync", "memory"] | None = None
    severity: Literal["warning", "error"] = "warning"


def scheduler_notices(state: SchedulerState, *, enabled: bool) -> list[AdminNotice]:
    """One notice per job that keeps failing. A switched-off scheduler has none: its counts can no longer go back to zero."""
    if not enabled:
        return []
    jobs: tuple[tuple[NoticeId, int], ...] = (
        ("scheduler.current_price", state.current_price.consecutive_failures),
        ("scheduler.history_sync", state.history_sync.consecutive_failures),
        ("scheduler.profile_read", state.profile_read.consecutive_failures),
    )
    return [AdminNotice(notice_id, "admin", "sync") for notice_id, failures in jobs if failures >= SCHEDULER_FAILURES_IN_A_ROW]


def storage_notices(data_dir: Path, limit_mb: int | None) -> list[AdminNotice]:
    """The space above its share of the limit. Without a limit the data directory is not walked at all."""
    if not limit_mb:
        return []
    used = measure_storage(data_dir).data_bytes
    return [AdminNotice("storage.near_limit", "admin", "memory")] if used * 100 > limit_mb * BYTES_PER_MB * STORAGE_NEAR_LIMIT_PERCENT else []


def restore_notices(data_dir: Path) -> list[AdminNotice]:
    """The last restore was rolled back. The one place that says when this notice is on (the Restore card shows the same)."""
    state = read_restore(data_dir)
    return [AdminNotice("backup.restore_rolled_back", "backup")] if state is not None and state.status == "rolled_back" else []


def read_admin_notices(*, scheduler_enabled: bool) -> list[AdminNotice]:
    """Every notice, in the order of the sources. Reads files, and the limit from the database: run it off the event loop."""
    data_dir = get_data_dir()
    sources: tuple[tuple[str, Callable[[], list[AdminNotice]]], ...] = (
        ("scheduler", lambda: scheduler_notices(load_state(), enabled=scheduler_enabled)),
        ("storage", lambda: storage_notices(data_dir, read_limit()[0])),
        ("restore", lambda: restore_notices(data_dir)),
    )
    notices: list[AdminNotice] = []
    for source, read in sources:
        try:
            notices.extend(read())
        except Exception as exc:  # noqa: BLE001 — isolation boundary: a notice is a hint, and no source may cost the security checks
            logger.warning("The administrator's notices of one source could not be read", source=source, exc_info=exc)
    return notices
