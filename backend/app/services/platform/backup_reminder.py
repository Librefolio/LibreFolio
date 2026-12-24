"""Whether the administrators are due a reminder to back the instance up (lot L7).

Overdue: more than 30 days since the last sound backup, or since the count started while there is none
(``instance_backup/last_backup.py``, which keeps the two dates). The one place that says it: the notice of
``GET /security/checks`` (the dot on the Backup tab) and the row of that tab (``GET /backup/instance/jobs``).

Overdue at once, too, when a restore removed the kept backups to make room and left no sound one (lot L10), until the next
sound backup.

A date that cannot be read is not «never backed up»: there is then no reminder at all.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from backend.app.services.platform.instance_backup import last_backup, retention

REMINDER_PERIOD = timedelta(days=30)


@dataclass(frozen=True)
class BackupReminder:
    #: When the last sound backup was completed; ``None``: never since the count started.
    last_backup_at: datetime | None
    #: Whole days since then; ``None`` without a backup.
    days_ago: int | None
    overdue: bool
    #: Which occurrence of the reminder this is, while overdue: the same for 30 days, then another one.
    event: str
    #: Why it is overdue at once: a restore removed every kept backup (``all``), or left only ones not to rely on
    #: (``unsound_left``); ``None``: it did not.
    removed_by_restore: Literal["all", "unsound_left"] | None = None


def reminder(last: last_backup.LastBackup, now: datetime, *, any_left: bool = False) -> BackupReminder:
    """What is due at ``now`` for the dates ``last``, both times with a zone; ``any_left``: a backup is still kept."""
    since = last.removed_by_restore_at or last.sound_at or last.counting_since
    elapsed = now - since
    # The whole periods gone by: the next one begins just after its thirtieth day, as overdue does.
    periods = (elapsed - timedelta.resolution) // REMINDER_PERIOD
    days_ago = max((now - last.sound_at).days, 0) if last.sound_at else None
    if last.removed_by_restore_at is not None:
        return BackupReminder(last.sound_at, days_ago, True, f"removed:{since.isoformat()}:{periods}", "unsound_left" if any_left else "all")
    return BackupReminder(last.sound_at, days_ago, elapsed > REMINDER_PERIOD, f"{since.isoformat()}:{periods}")


def read_reminder(data_dir: Path) -> BackupReminder | None:
    """The reminder of this instance now; ``None`` while its dates cannot be read. Sync I/O: off the event loop."""
    last = last_backup.read(data_dir)
    if last is None:
        return None
    # The kept backups are listed only when a restore removed some: the other reminders need the dates alone. A restore's
    # own safety backup is not one the administrator has.
    any_left = last.removed_by_restore_at is not None and any(item.job.origin != last_backup.SAFETY_ORIGIN for item in retention.list_kept(data_dir))
    return reminder(last, datetime.now(UTC), any_left=any_left)
