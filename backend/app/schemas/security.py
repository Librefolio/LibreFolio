"""The «Security» checks of the admin settings (decision of 14/10, point 4).

The configuration checks of ``services/platform/config_audit.py`` evaluated on demand: those the startup audit logs,
contributed by every workstream, and the stored plugin secrets the instance key can no longer read. Each one carries
the key of its message for the admin interface and that message's parameters; never its English log summary, never a
secret value.
"""

from typing import Literal

from pydantic import Field

from backend.app.schemas.common import StrictModel


class SecurityCheckRead(StrictModel):
    """One check, as the «Security» tab translates it."""

    check_id: str = Field(..., description="Stable id, such as accounts.login_limit or platform.jwt_secret")
    severity: Literal["ok", "info", "warning", "error"] = Field(..., description="ok: nothing to do; the tab shows the others")
    i18n_key: str = Field(..., description="The key of the message for the admin interface")
    detail: dict[str, str | int] = Field(default_factory=dict, description="The parameters of that message; never a secret value")


NoticeIdRead = Literal["scheduler.current_price", "scheduler.history_sync", "scheduler.profile_read", "storage.near_limit", "backup.restore_rolled_back", "backup.stale"]


class AdminNoticeRead(StrictModel):
    """One thing to look at beside the checks, shown as a dot or a number only (lot CF-7d): which one, where, how serious."""

    notice_id: NoticeIdRead
    tab: Literal["admin", "backup"] = Field(..., description="The Settings tab it belongs to: admin is «Global settings»")
    section: Literal["sync", "memory"] | None = Field(default=None, description="The section of that tab's menu; null for a tab without one")
    severity: Literal["warning", "error"] = Field(..., description="The colour of its dot")
    event: str = Field(..., description="Which occurrence this is: send it back to POST /security/notices/seen")


class AdminNoticeSeen(StrictModel):
    """One occurrence the administrator saw, as the checks answered it."""

    notice_id: NoticeIdRead
    event: str = Field(..., min_length=1, max_length=64)


class AdminNoticesSeenRequest(StrictModel):
    """What the page showed the administrator who opened it."""

    notices: list[AdminNoticeSeen] = Field(..., min_length=1, max_length=16)


class SecurityChecksResponse(StrictModel):
    """Every check, evaluated now, in the order of the platform's list, and the other things an administrator should look at."""

    items: list[SecurityCheckRead]
    notices: list[AdminNoticeRead] = Field(default_factory=list, description="A scheduler job failing three times in a row, the space above 90 % of its limit, a restore rolled back, more than 30 days without a backup; only those this administrator has not seen")
