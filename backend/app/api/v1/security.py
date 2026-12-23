"""
The «Security» checks of the admin settings (decision of 14/10, point 4): administrators only.

- ``GET /api/v1/security/checks``: every configuration check of ``services/platform/config_audit.py``, evaluated now —
  the ones the startup audit logs, workstreams A and E included —, then the stored plugin secrets the instance key can
  no longer read and the instance key check (is it the key the data was written with). Each with its severity; the tab shows those that are not ``ok``.
  The same answer carries the administrator's notices (``services/platform/admin_notices.py``, lot CF-7d): those the
  asking administrator has not seen.
- ``POST /api/v1/security/notices/seen``: the occurrences the administrator saw, by opening the place that shows them
  (lot CF-7e).
"""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.settings import require_admin
from backend.app.db.models import User
from backend.app.db.session import get_session_generator
from backend.app.schemas.security import AdminNoticeRead, AdminNoticesSeenRequest, SecurityCheckRead, SecurityChecksResponse
from backend.app.schemas.settings import SETTINGS_REGISTRY
from backend.app.services.accounts.global_settings_service import get_setting_value
from backend.app.services.platform.admin_notices import mark_seen, read_admin_notices, unseen_by
from backend.app.services.platform.config_audit import run_config_checks
from backend.app.services.platform.instance_key_check import check_instance_key
from backend.app.services.platform.plugin_secrets_check import check_plugin_secrets
from backend.app.utils.switch import switch_on

router = APIRouter(prefix="/security", tags=["Security"])


@router.get("/checks", response_model=SecurityChecksResponse, summary="The security checks of the instance (admin)")
async def list_security_checks(admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> SecurityChecksResponse:
    """Every check, evaluated now, with its severity (``ok``, ``info``, ``warning``, ``error``) and the key and the
    parameters of its message; never a secret value. ``notices`` are the things to look at that are no check: dots and
    numbers in Settings, without a message. The configuration checks and the notices read files: off the event loop."""
    checks = [*await asyncio.to_thread(run_config_checks), await check_plugin_secrets(session), await check_instance_key(session)]
    scheduler_enabled = switch_on(await get_setting_value(session, SETTINGS_REGISTRY.global_.SCHEDULER_ENABLED.key))
    notices = await unseen_by(session, admin.id, await asyncio.to_thread(read_admin_notices, scheduler_enabled=scheduler_enabled))
    return SecurityChecksResponse(
        items=[SecurityCheckRead(check_id=check.check_id, severity=check.severity, i18n_key=check.i18n_key, detail=dict(check.detail)) for check in checks],
        notices=[AdminNoticeRead(notice_id=notice.notice_id, tab=notice.tab, section=notice.section, severity=notice.severity, event=notice.event) for notice in notices],
    )


@router.post("/notices/seen", status_code=status.HTTP_204_NO_CONTENT, summary="Notices the administrator saw (admin)")
async def mark_notices_seen(body: AdminNoticesSeenRequest, admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> None:
    """These occurrences go off for the asking administrator, on every device. The others keep theirs, and the next
    occurrence of each is on again."""
    await mark_seen(session, admin.id, {notice.notice_id: notice.event for notice in body.notices})
