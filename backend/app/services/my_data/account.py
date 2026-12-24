"""The four files of ``account/``: what the instance keeps about the user, to read and not to import back.

Every field is chosen by hand, so that a column added to a table later is not published by itself. The password's hash and
the session counter are left out: they are no data of the user's, and would only help someone who found the file.

Of a secret (a plugin's API key) the file says only whether it is set. The stored value is encrypted; it is neither
decrypted nor copied.
"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    Asset,
    AssetProfileUpdate,
    Broker,
    BrokerUserAccess,
    PluginUserSetting,
    User,
    UserIdentity,
    UserOnboardingProgress,
    UserOnboardingStepProgress,
    UserSettings,
)
from backend.app.services.plugin_settings.service import read_catalogue


def _moment(value: Any) -> str | None:
    """A date or a time as ISO text."""
    return value.isoformat() if value is not None else None


def _json(text: str | None) -> Any:
    """The value a column keeps as JSON text; the text itself when it is not JSON."""
    if text is None:
        return None
    try:
        return json.loads(text)
    except ValueError:  # the file shows what is stored, readable or not
        return text


async def _account(session: AsyncSession, user: User) -> dict[str, Any]:
    stmt = select(BrokerUserAccess, Broker.name).join(Broker, Broker.id == BrokerUserAccess.broker_id).where(BrokerUserAccess.user_id == user.id).order_by(Broker.name)
    links = (await session.execute(select(UserIdentity).where(UserIdentity.user_id == user.id).order_by(UserIdentity.created_at, UserIdentity.id))).scalars()
    return {
        "username": user.username,
        "email": user.email,
        "email_verified_at": _moment(user.email_verified_at),
        "administrator": user.is_superuser,
        "created_at": _moment(user.created_at),
        "updated_at": _moment(user.updated_at),
        "login_count": user.login_count,
        "last_seen_version": user.last_seen_version,
        "sign_in_providers": [{"provider": link.issuer, "identifier": link.subject, "linked_at": _moment(link.created_at), "last_login_at": _moment(link.last_login_at)} for link in links],
        "brokers": [{"broker": name, "role": access.role.value, "share_percentage": str(access.share_percentage), "since": _moment(access.created_at)} for access, name in (await session.execute(stmt)).all()],
    }


async def _settings(session: AsyncSession, user_id: int) -> dict[str, Any]:
    settings = (await session.execute(select(UserSettings).where(UserSettings.user_id == user_id))).scalar_one_or_none()
    guides = (await session.execute(select(UserOnboardingProgress).where(UserOnboardingProgress.user_id == user_id).order_by(UserOnboardingProgress.flow))).scalars()
    steps = (await session.execute(select(UserOnboardingStepProgress).where(UserOnboardingStepProgress.user_id == user_id).order_by(UserOnboardingStepProgress.flow, UserOnboardingStepProgress.step_id))).scalars()

    def progress(row: UserOnboardingProgress | UserOnboardingStepProgress) -> dict[str, Any]:
        return {"status": str(row.status), "version": row.version, "completed_at": _moment(row.completed_at), "skipped_at": _moment(row.skipped_at)}

    return {
        "language": settings.language if settings else None,
        "base_currency": settings.base_currency if settings else None,
        "avatar_url": settings.avatar_url if settings else None,
        "interface": _json(settings.ui_preferences) if settings else None,
        "guides": [{"guide": str(row.flow), **progress(row)} for row in guides],
        "guide_steps": [{"guide": str(row.flow), "step": row.step_id, **progress(row)} for row in steps],
    }


async def _plugin_settings(session: AsyncSession, user: User) -> list[dict[str, Any]]:
    """The values the user gave to the plugins, and every personal secret a plugin asks for, set or not."""
    catalogue = await read_catalogue(session, user)
    declared = {(entry.family, entry.plugin_code, field.key): field.secret for entry in catalogue.plugins for field in entry.fields if field.scope == "user"}
    rows = {(row.family, row.plugin_code, row.field_key): row for row in (await session.execute(select(PluginUserSetting).where(PluginUserSetting.user_id == user.id))).scalars()}
    listed: list[dict[str, Any]] = []
    for key in sorted(set(rows) | {key for key, secret in declared.items() if secret}):
        family, plugin_code, field_key = key
        row = rows.get(key)
        entry: dict[str, Any] = {"family": family, "plugin": plugin_code, "setting": field_key}
        if declared.get(key, False) or (row is not None and row.secret_ciphertext is not None):
            entry["is_set"] = row is not None
        else:
            entry["value"] = _json(row.value_json)
        listed.append(entry | {"updated_at": _moment(row.updated_at) if row is not None else None})
    return listed


async def _asset_corrections(session: AsyncSession, user_id: int) -> list[dict[str, Any]]:
    """What the user wrote by hand in the profile of an asset (its costs, its countries…), oldest first."""
    stmt = select(AssetProfileUpdate, Asset).join(Asset, Asset.id == AssetProfileUpdate.asset_id).where(AssetProfileUpdate.user_id == user_id).order_by(AssetProfileUpdate.read_on, AssetProfileUpdate.id)
    return [
        {
            "asset": asset.display_name,
            "isin": asset.identifier_isin,
            "ticker": asset.identifier_ticker,
            "field": update.key,
            "value": _json(update.value),
            "valid_from": _moment(update.read_on),
            "written_at": _moment(update.created_at),
        }
        for update, asset in (await session.execute(stmt)).all()
    ]


async def account_files(session: AsyncSession, user_id: int) -> dict[str, str]:
    """The files of ``account/`` as JSON text, by name."""
    user = await session.get(User, user_id)
    if user is None:
        raise LookupError("The account of this export no longer exists")
    contents: dict[str, Any] = {
        "account.json": await _account(session, user),
        "settings.json": await _settings(session, user_id),
        "plugin_settings.json": await _plugin_settings(session, user),
        "asset_corrections.json": await _asset_corrections(session, user_id),
    }
    return {name: json.dumps(content, ensure_ascii=False, indent=2) + "\n" for name, content in contents.items()}
