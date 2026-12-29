"""The hosting panel's status of the instance (``GET /panel/status``, lot H-61, R1).

Owner: workstream H (platform). A hosting panel that created an instance with ``LIBREFOLIO_ADMIN_EMAIL`` reads here
whether its customer has activated it: the state of the initial administrator's setup (workstream A,
``bootstrap_admin_service.admin_setup_status``) and, while a link works, until when; and, since H-62, the instance's
``mode`` and its ``restore`` (state, reason, waiting, the backup's date and the stage; ``owner_assignment`` as the reason of a committed restore whose owner has no account yet, CL-6, and in ``owner_refusal`` one word that says why; ``unreadable`` with its reason
when the state of the restore cannot be read, D7), and ``users_used`` / ``users_limit`` (H5-1, the cloud's request C5:
how many places the users take and how many the instance may hold), and, since CL-9, the owner's chosen ``owner_language``; and, since CLD-14, ``data_changed_at``, when the data last changed (``services/platform/data_mark.py``; reading the status never moves it); and, since CLD-6, ``owner_link``: whether the link the owner must open was emailed and whether it expired, never the link; and ``owner_email_confirmed``: whether the owner opened a link sent to the address the variable has now. Nothing else: no email, no username. The route wants ``LIBREFOLIO_PANEL_STATUS_TOKEN`` (``services/platform/hosting_panel/access.py``):
unset, it answers 404. It answers on a blocked instance (``api/v1/instance_block.py``).
"""

import asyncio
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.backup.restore import _IN_PROGRESS
from backend.app.config import get_data_dir
from backend.app.config.platform import awaiting_restore
from backend.app.db.models import User, UserSettings
from backend.app.db.session import get_session_generator
from backend.app.schemas.hosting_panel import PanelMetricsResponse, PanelOwnerLink, PanelRestoreSummary, PanelSpaceNeeded, PanelStatusResponse
from backend.app.services.accounts import instance_owner, user_limit_service
from backend.app.services.accounts.bootstrap_admin_service import AdminSetupState, admin_setup_status
from backend.app.services.accounts.registration_service import user_usage
from backend.app.services.email.messages import supported_email_language
from backend.app.services.platform import data_mark
from backend.app.services.platform.hosting_panel import metrics
from backend.app.services.platform.hosting_panel.access import PanelCaller, PanelScope, panel_access
from backend.app.services.platform.instance_backup import apply as restore_apply
from backend.app.services.platform.instance_backup import space_needed
from backend.app.services.platform.instance_backup.owner import owner_choice_required
from backend.app.services.platform.instance_key_check import instance_key_state
from backend.app.utils.datetime_utils import utcnow

panel_router = APIRouter()

_RESPONSES: dict[int | str, dict] = {
    401: {
        "description": "No credential, not the status token of this instance, or a ticket that cannot be verified (code `panel_status_unauthorized`); a signed ticket refused has its own code: `panel_ticket_expired`, `panel_ticket_not_yet_valid` (with `Retry-After`), `panel_ticket_wrong_audience`, `panel_ticket_wrong_scope`, `panel_ticket_invalid`, `panel_ticket_replayed`, `panel_ticket_unknown_key`"
    },
    404: {"description": "The status route is off: neither `LIBREFOLIO_PANEL_STATUS_TOKEN` nor `LIBREFOLIO_PANEL_PUBLIC_KEYS`"},
    429: {"description": "Too many refused panel credentials from this address (code `panel_too_many_attempts`, with `Retry-After`)"},
    503: {"description": "The status token or the ticket settings of this instance cannot be used, or the registry of used tickets cannot be reached (code `panel_status_unavailable`)"},
}


@panel_router.get("/status", response_model=PanelStatusResponse, responses=_RESPONSES)
async def get_panel_status(
    _caller: Annotated[PanelCaller, Depends(panel_access(PanelScope.STATUS))],
    session: Annotated[AsyncSession, Depends(get_session_generator)],
) -> PanelStatusResponse:
    """The state of the initial administrator's setup: none, pending (with the link's expiry), done or expired; the
    instance's mode, and its restore (H-62): its state and why it waits, without who confirmed it; and how many places
    its users take, with the limit (H5-1): two counts, never a name or an address; and where the change of the owner's address
    stands (A5-1b, H5-4): pending its confirmation, blocked, or none; and when the data last changed (CLD-14); and
    whether the owner's pending link was emailed and still works (CLD-6); and whether the owner proved that they read the
    mailbox of the address the host names now."""
    status = await admin_setup_status(session, now=utcnow())
    expires_at = status.setup_expires_at if status.state.value == AdminSetupState.PENDING.value else None
    usage = await user_usage(session)
    return PanelStatusResponse(
        admin_setup=status.state.value,
        setup_expires_at=expires_at,
        mode="awaiting_restore" if awaiting_restore() else "normal",
        restore=await _restore_summary(session),
        users_used=usage.used,
        # An unusable LIBREFOLIO_MAX_USERS reads as a limit of 0 for the registration (closed); the audit stops the start with it,
        # and the status never fails on it (CL-1): no valid limit, no number.
        users_limit=usage.max_users or None,
        owner_email_change=await instance_owner.owner_change_status(session),
        instance_key=await instance_key_state(session),
        users_over_limit=await user_limit_service.over_limit_state(session) is not None,
        owner_language=await _owner_language(session),
        data_changed_at=await asyncio.to_thread(data_mark.read_mark),
        space_needed=await _space_needed(),
        owner_link=await _owner_link(session),
        owner_email_confirmed=await _owner_email_confirmed(session),
    )


async def _owner_link(session: AsyncSession) -> PanelOwnerLink | None:
    """The state of the link the owner is expected to open (CLD-6); None when none waits."""
    link = await instance_owner.owner_link_status(session)
    if link is None:
        return None
    return PanelOwnerLink(purpose=link.purpose, sent=link.sent, expires_at=link.expires_at, expired=link.expired)


async def _owner_email_confirmed(session: AsyncSession) -> bool | None:
    """Whether the owner opened a link sent to the address the host names now; None when nothing can be said, as while a
    restore is under way or still owes the owner their account: what the restored data says of its links is no proof yet.
    The restore is read before the links: read after, a hand-over ended in between would vouch for links read before it."""
    try:
        state = await asyncio.to_thread(restore_apply.read_restore, get_data_dir())
    except restore_apply.RestoreStateUnreadableError:
        return None
    if state is not None and state.status in _IN_PROGRESS:
        return None
    if await asyncio.to_thread(restore_apply.owner_assignment_problem, get_data_dir()) is not None:
        return None
    return await instance_owner.owner_email_confirmed(session)


async def _space_needed() -> PanelSpaceNeeded | None:
    """The room the jobs stopped for want of space need, per disk (CLD-3d); None when none is stopped."""
    need = await asyncio.to_thread(space_needed.read, get_data_dir())
    if need is None:
        return None
    return PanelSpaceNeeded(volume_bytes=need.volume_bytes, work_dir_bytes=need.work_dir_bytes, measured_at=need.measured_at)


async def _owner_language(session: AsyncSession) -> Literal["en", "it", "fr", "es"] | None:
    """The language in the settings of the instance's owner (CL-9); None without an owner, a settings row, or a supported language."""
    chosen = (await session.execute(select(UserSettings.language).join(User, User.id == UserSettings.user_id).where(User.is_instance_owner == True))).scalar_one_or_none()  # noqa: E712 — SQL `= 1`, the term of the partial index
    return cast(Literal["en", "it", "fr", "es"] | None, supported_email_language(chosen))


async def _restore_summary(session: AsyncSession) -> PanelRestoreSummary | None:
    """The restore of the data directory, or None when none was ever recorded. A state that cannot be read is the state
    ``unreadable`` with B's reason (D7: the panel always reads it, never a 500; never «none», a restore may wait behind
    it). ``owner_refusal`` tells why the owner has no account; it never replaces ``reason``, and with ``no_account`` the
    instance serves, so ``reason`` stays empty."""
    try:
        state = await asyncio.to_thread(restore_apply.read_restore, get_data_dir())
        owner_problem = await asyncio.to_thread(restore_apply.owner_assignment_problem, get_data_dir())
    except restore_apply.RestoreStateUnreadableError as exc:
        return PanelRestoreSummary(state="unreadable", reason=exc.reason)
    if state is None:
        return None
    # CL-6: committed, but the owner of the restored data has no account yet (pending, or refused): the instance serves no data
    reason = "owner_assignment" if state.status == "committed" and owner_problem is not None else state.reason
    without_owner = state.status == "committed" and owner_choice_required() and await instance_owner.recorded_owner(session) is None
    return PanelRestoreSummary(
        state="in_progress" if state.status in _IN_PROGRESS else state.status,
        reason=reason,
        waiting=state.waiting,
        backup_created_at=state.backup_created_at,
        stage_id=state.stage_id,
        owner_refusal=restore_apply.owner_refusal(state, without_owner=without_owner),
    )


_METRICS_RESPONSES: dict[int | str, dict] = {
    401: {
        "description": "No credential, a static token (no token opens this route), or a ticket that cannot be verified (code `panel_metrics_unauthorized`); a signed ticket refused has its own code: `panel_ticket_expired`, `panel_ticket_not_yet_valid` (with `Retry-After`), `panel_ticket_wrong_audience`, `panel_ticket_wrong_scope`, `panel_ticket_invalid`, `panel_ticket_replayed`, `panel_ticket_unknown_key`"
    },
    404: {"description": "The metrics route is off: `LIBREFOLIO_PANEL_PUBLIC_KEYS` is not set"},
    429: {"description": "Too many refused panel credentials from this address (code `panel_too_many_attempts`, with `Retry-After`)"},
    503: {"description": "The ticket settings of this instance cannot be used, or the registry of used tickets cannot be reached (code `panel_metrics_unavailable`)"},
}


@panel_router.get("/metrics", response_model=PanelMetricsResponse, responses=_METRICS_RESPONSES)
async def get_panel_metrics(
    _caller: Annotated[PanelCaller, Depends(panel_access(PanelScope.METRICS))],
    session: Annotated[AsyncSession, Depends(get_session_generator)],
) -> PanelMetricsResponse:
    """Read-only figures of the instance for the hosting provider (CL-M1): when the process started, the space and the
    database and uploads sizes, the checks of the Security tab that are not ok (id and severity only), the last price
    refresh and the failures of the last 24 hours, how many brokers, transactions and assets, and the price providers in
    use. A signed ticket of scope `metrics` only; never a user, a name, a path or a secret. A figure that cannot be
    measured is `null`, and the route never answers 500 for it. It answers on a blocked instance and does not count as
    user activity."""
    return await metrics.collect_panel_metrics(session)
