"""Whether the administrators are due a reminder to back the instance up (lot L7).

Overdue: more than 30 days since the last sound backup, or since the count started while there is none
(``instance_backup/last_backup.py``, which keeps the two dates). The one place that says it: the notice of
``GET /security/checks`` (the dot on the Backup tab) and the row of that tab (``GET /backup/instance/jobs``).

A date that cannot be read is not «never backed up»: there is then no reminder at all.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from backend.app.services.platform.instance_backup import last_backup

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


def reminder(last: last_backup.LastBackup, now: datetime) -> BackupReminder:
    """What is due at ``now`` for the dates ``last``. Both are times with a zone."""
    since = last.sound_at or last.counting_since
    elapsed = now - since
    # The whole periods gone by: the next one begins just after its thirtieth day, as overdue does.
    periods = (elapsed - timedelta.resolution) // REMINDER_PERIOD
    days_ago = max((now - last.sound_at).days, 0) if last.sound_at else None
    return BackupReminder(last.sound_at, days_ago, elapsed > REMINDER_PERIOD, f"{since.isoformat()}:{periods}")


def read_reminder(data_dir: Path) -> BackupReminder | None:
    """The reminder of this instance now; ``None`` while its dates cannot be read. Sync I/O: off the event loop."""
    last = last_backup.read(data_dir)
    return None if last is None else reminder(last, datetime.now(UTC))
