"""Who may sign in with a password (plan 06_oidcAccess of release 1.5): everyone, administrators only, or nobody.

With a sign-in provider configured, an administrator chooses it in the ``password_login`` global setting, or the operator
pins it with ``LIBREFOLIO_PASSWORD_LOGIN``. ``state_with`` is the one place that says which mode counts and why, for the
setting of this instance (``password_login_state``) or of a backup about to be restored (``stage_peek``). A saved
``off`` stays ``off`` even when no administrator can come in from the provider any more, after a restore or with another
address of the provider: ``LIBREFOLIO_PASSWORD_LOGIN=on`` is the way back in, never a door that reopens alone.

A closed password no longer opens a session, nor can it be changed, reset or chosen at registration. It still confirms who
somebody is: a change of email address, a link to the provider. The command line is never closed: it is the way back in.
"""

from __future__ import annotations

import functools
from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import get_settings
from backend.app.config.accounts import PASSWORD_LOGIN_MODES, password_login_override
from backend.app.config.oidc import oidc_issuer
from backend.app.db.models import User, UserIdentity
from backend.app.schemas.settings import SETTINGS_REGISTRY, PasswordLoginMode, PasswordLoginReason
from backend.app.services.accounts.auth_service import has_password
from backend.app.services.accounts.global_settings_service import get_setting_value

logger = structlog.get_logger(__name__)

#: The code of every refusal of a closed password but the sign-in's, which never tells it from a wrong one.
PASSWORD_LOGIN_CLOSED = "PASSWORD_LOGIN_CLOSED"
PASSWORD_LOGIN_CLOSED_MESSAGE = "This account cannot use a password here"


@dataclass(frozen=True)
class PasswordLoginState:
    """``mode`` is the one that counts, ``chosen`` the one the setting or the variable says, ``reason`` why they are so."""

    chosen: PasswordLoginMode
    mode: PasswordLoginMode
    reason: PasswordLoginReason
    locked: bool = False


def may_use_password(mode: PasswordLoginMode, *, is_superuser: bool) -> bool:
    """Whether an account may use a password under ``mode``."""
    return mode == "on" or (mode == "admins" and is_superuser)


def password_opens(user: User, mode: PasswordLoginMode) -> bool:
    """Whether a password is a way in for ``user`` under ``mode``: it has one, and may use it."""
    return has_password(user.hashed_password) and may_use_password(mode, is_superuser=user.is_superuser)


@functools.cache
def _report_invalid(problem: str) -> None:
    """Log a value that cannot be read once per process: the start stops on a variable, a stored value shows only here."""
    logger.error("Invalid account configuration", problem=problem, consequence="only administrators sign in with a password until it is fixed")


def configured_issuer() -> str | None:
    """The configured provider's address; None without one; ``""``, which no link matches, when it cannot be read."""
    try:
        return oidc_issuer()
    except ValueError as exc:
        _report_invalid(str(exc))
        return ""


async def links_to_provider(session: AsyncSession, user_ids: Sequence[int]) -> dict[int, UserIdentity]:
    """The link of each of ``user_ids`` to today's provider, for the accounts that have one: the other way in."""
    statement = select(UserIdentity).where(UserIdentity.issuer == (configured_issuer() or ""), UserIdentity.user_id.in_(user_ids))  # type: ignore[attr-defined,arg-type]
    return {link.user_id: link for link in (await session.execute(statement)).scalars()}


async def _proven(session: AsyncSession, issuer: str, user_id: int) -> bool:
    """Whether ``user_id`` is an active administrator linked to ``issuer`` who has already come in from there."""
    statement = select(UserIdentity.id).join(User, User.id == UserIdentity.user_id).where(UserIdentity.issuer == issuer, UserIdentity.last_login_at.is_not(None), User.id == user_id, User.is_active.is_(True), User.is_superuser.is_(True))  # type: ignore[union-attr,attr-defined,arg-type]
    return (await session.execute(statement.limit(1))).first() is not None


def state_with(stored: object) -> PasswordLoginState:
    """The mode in force here, and why, when the saved setting is ``stored``. Never raises: a variable or a saved mode that
    cannot be read is ``admins`` (``invalid``); the caller reports the saved one, which may not be this instance's.

    - ``variable``: ``LIBREFOLIO_PASSWORD_LOGIN`` is set, and always wins.
    - ``no_provider``: no provider is configured, so the saved setting does not count: ``on``.
    - ``managed``: ``off`` is saved, which a managed instance never applies: ``admins``.
    - ``setting``: the saved setting counts as it is.
    """
    readable = stored in PASSWORD_LOGIN_MODES
    chosen = cast(PasswordLoginMode, stored if readable else "on")
    try:
        pinned = password_login_override()
    except ValueError as exc:
        _report_invalid(str(exc))
        return PasswordLoginState(chosen="on", mode="admins", reason="invalid", locked=True)
    if pinned is not None:
        mode = cast(PasswordLoginMode, pinned)
        return PasswordLoginState(chosen=mode, mode=mode, reason="variable", locked=True)
    if configured_issuer() is None:
        return PasswordLoginState(chosen=chosen, mode="on", reason="no_provider")
    if not readable:
        return PasswordLoginState(chosen="on", mode="admins", reason="invalid")
    if chosen == "off" and get_settings().LIBREFOLIO_PROFILE == "managed":
        return PasswordLoginState(chosen=chosen, mode="admins", reason="managed")
    return PasswordLoginState(chosen=chosen, mode=chosen, reason="setting")


async def password_login_state(session: AsyncSession) -> PasswordLoginState:
    """The mode in force on this instance and why (``state_with``)."""
    stored = await get_setting_value(session, SETTINGS_REGISTRY.global_.PASSWORD_LOGIN.key)
    state = state_with(stored)
    if state.reason == "invalid" and not state.locked:
        _report_invalid(f"password_login={stored!r}: expected one of {', '.join(PASSWORD_LOGIN_MODES)}")
    return state


async def password_allowed(session: AsyncSession, *, is_superuser: bool) -> bool:
    """Whether an account may use a password now."""
    return may_use_password((await password_login_state(session)).mode, is_superuser=is_superuser)


async def choice_refusal(session: AsyncSession, mode: PasswordLoginMode, user_id: int) -> str | None:
    """The code of why the administrator ``user_id`` cannot save ``mode`` now, or None.

    ``admins`` needs an active administrator with a password, ``off`` that administrator's own sign-in from today's
    provider; a managed instance has no ``off``.
    """
    if mode == "admins":
        hashes = (await session.execute(select(User.hashed_password).where(User.is_active.is_(True), User.is_superuser.is_(True)))).scalars()  # type: ignore[attr-defined]
        return None if any(has_password(hashed) for hashed in hashes) else "PASSWORD_LOGIN_NO_ADMIN"
    if mode == "off":
        if get_settings().LIBREFOLIO_PROFILE == "managed":
            return "PASSWORD_LOGIN_OFF_MANAGED"
        return None if await _proven(session, configured_issuer() or "", user_id) else "PASSWORD_LOGIN_NOT_PROVEN"
    return None


async def left_out(session: AsyncSession, modes: Sequence[PasswordLoginMode] = PASSWORD_LOGIN_MODES) -> dict[PasswordLoginMode, list[User]]:
    """For each mode, the active accounts it would leave without a way in: no password they may use, and no link to
    today's provider. By username."""
    linked = select(UserIdentity.id).where(UserIdentity.user_id == User.id, UserIdentity.issuer == (configured_issuer() or "")).exists()
    without_link = list((await session.execute(select(User).where(User.is_active.is_(True), ~linked).order_by(User.username))).scalars())  # type: ignore[attr-defined]
    return {mode: [user for user in without_link if not password_opens(user, mode)] for mode in modes}
