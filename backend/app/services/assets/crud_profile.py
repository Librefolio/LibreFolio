"""The profile and enricher bindings an asset create or patch writes: a voice by hand, or an enricher's value taken
(``{"from": …}``), checked before anything is saved.

Cut out of ``crud.py`` (lane K8 of 1.5), bodies unchanged: read by the create (``crud.py``) and the patch
(``crud_patch.py``).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.schemas.assets.assets import (
    FAAssetCreateItem,
    FAAssetPatchCode,
    FAAssetPatchIssue,
)
from backend.app.services.assets.profile.catalogue import ProfileValueError, normalize_value
from backend.app.services.assets.profile.store import USER_SOURCE, ProfileWrite, write_values
from backend.app.services.enrichers.bindings import save_config

#: The keys of a profile value that takes an enricher's value: ``{"from": "<code>", "seen": <value>}`` (plan §3.5).
_FROM_KEYS = frozenset({"from", "seen"})


def _is_from(value: object) -> bool:
    """Whether a profile value asks for an enricher's value (``{"from": …}``, optionally ``seen``) instead of giving one."""
    return isinstance(value, dict) and "from" in value and set(value) <= _FROM_KEYS and isinstance(value["from"], str)


@dataclass(frozen=True)
class _SourceTaken:
    """The value an enricher gives now for one voice, taken by a ``{"from": …}``: written in the enricher's name."""

    code: str
    value: object
    source_date: Optional[date]


async def _take_sources(profile: Optional[dict], config: Optional[dict]) -> tuple[dict[str, _SourceTaken], list[tuple[str, str]], list[tuple[str, object, object]]]:
    """Resolve the ``{"from": …}`` values of ``profile`` against the asset's bindings ``config`` (plan §3.5, §3.7).

    ``(taken, problems, changed)``: the values taken; ``(voice, reason)`` for one refused (a code not among the
    bindings, an enricher that gives no value); ``(voice, seen, now)`` where ``seen`` differs, in stored form, from the
    value read now. The enricher is read from the cache, or now: never under the write lock (the checking phase).
    """
    from backend.app.services.enrichers.refresh import SourceValue, source_value  # noqa: PLC0415 — the read module holds a TTL cache whose library starts a thread at import: this module is in the forkserver preload's import chain

    taken: dict[str, _SourceTaken] = {}
    problems: list[tuple[str, str]] = []
    changed: list[tuple[str, object, object]] = []
    for key, value in (profile or {}).items():
        if not _is_from(value):
            continue
        code = value["from"]
        binding = (config or {}).get(code)
        if binding is None:
            problems.append((key, f"'{code}' is not an enricher of this asset"))
            continue
        answer = await source_value(code, binding, key)
        if not isinstance(answer, SourceValue):
            problems.append((key, answer))
            continue
        taken[key] = _SourceTaken(code=code, value=answer.value, source_date=answer.source_date)
        if "seen" in value:
            try:
                seen = normalize_value(key, value["seen"])
            except ProfileValueError:
                seen = value["seen"]  # a «seen» that is no value of the voice: it differs from any value read
            if seen != answer.value:
                changed.append((key, seen, answer.value))
    return taken, problems, changed


def _profile_problems(profile: Optional[dict]) -> list[tuple[str, str]]:
    """``(voice, reason)`` for every value of ``profile`` the catalogue refuses; empty when every one fits."""
    problems: list[tuple[str, str]] = []
    for key, value in (profile or {}).items():
        if _is_from(value):
            continue  # an enricher's value, resolved by _take_sources
        try:
            normalize_value(key, value)
        except ProfileValueError as error:
            problems.append((key, error.reason))
    return problems


def _since_problems(profile: Optional[dict], since: Optional[dict[str, date]], today: date) -> list[tuple[str, str]]:
    """``(voice, reason)`` for every day of ``profile_since`` the profile cannot take (PF-M1); empty when every one fits.

    ``no_value``: the voice is not in ``profile``; ``from_source``: its value is an enricher's (a source's row has no day of
    its own); ``future``: the day is after ``today``, the scheduler's calendar (the one the store judges on)."""
    problems: list[tuple[str, str]] = []
    for key, day in (since or {}).items():
        if key not in (profile or {}):
            problems.append((key, "no_value"))
        elif _is_from((profile or {})[key]):
            problems.append((key, "from_source"))
        elif day > today:
            problems.append((key, "future"))
    return problems


def _profile_issues(index: int, asset_id: int, profile: Optional[dict], since: Optional[dict[str, date]] = None, today: Optional[date] = None) -> list[FAAssetPatchIssue]:
    """The issues of one patch item's profile: ``profileValueInvalid`` per voice of ``profile`` the catalogue refuses,
    ``profileSinceInvalid`` per day of ``profile_since`` it cannot take (``today``: the scheduler's, needed with a day)."""
    issues = [FAAssetPatchIssue(asset_id=asset_id, index=index, code=FAAssetPatchCode.PROFILE_VALUE_INVALID, message=f"Profile voice '{key}' of asset {asset_id}: {reason}", params={"voice": key}, field=f"profile.{key}") for key, reason in _profile_problems(profile)]
    if since:
        assert today is not None, "a day «true from» is judged on the scheduler's today"
        issues.extend(
            FAAssetPatchIssue(asset_id=asset_id, index=index, code=FAAssetPatchCode.PROFILE_SINCE_INVALID, message=f"Profile voice '{key}' of asset {asset_id}: the day it is true from is refused ({reason})", params={"voice": key, "reason": reason}, field=f"profile_since.{key}")
            for key, reason in _since_problems(profile, since, today)
        )
    return issues


async def _create_profile_writes(item: FAAssetCreateItem, user_id: Optional[int], today: Optional[date] = None) -> list[ProfileWrite]:
    """The profile writes of one created asset: its ``profile``'s, the ``{"from": …}`` ones taken from the item's
    enrichers. Every value is checked here, before the asset is added: a refused value never leaves an asset written
    half (``ValueError``). ``today`` (the scheduler's) judges the days of ``profile_since``."""
    config = {code: binding.model_dump() for code, binding in (item.enrichers or {}).items()}
    taken, refused, _ = await _take_sources(item.profile, config)
    problems = _profile_problems(item.profile) + refused
    problems += [(f"since.{key}", reason) for key, reason in _since_problems(item.profile, item.profile_since, today)] if item.profile_since and today is not None else []
    if problems:
        raise ValueError("; ".join(f"profile.{key}: {reason}" for key, reason in problems))
    return _profile_writes(item.profile, user_id, taken, item.profile_since)


async def _write_created_profile(session: AsyncSession, asset_id: int, writes: list[ProfileWrite], item: FAAssetCreateItem, today: Optional[date]) -> None:
    """Write a created asset's profile values and its enricher bindings, in the transaction of the asset."""
    if writes and today is not None:
        await write_values(session, asset_id, writes, today=today)
    if item.enrichers:
        await save_config(session, asset_id, {code: binding.model_dump() for code, binding in item.enrichers.items()})


def _profile_writes(profile: Optional[dict], user_id: Optional[int], taken: Optional[dict[str, _SourceTaken]] = None, since: Optional[dict[str, date]] = None) -> list[ProfileWrite]:
    """The writes of one item's ``profile``: a value by hand in the user's name, on the day ``since`` says it is true from
    (PF-M1; today when it says none); a value taken from an enricher (``{"from": …}``) in the enricher's name, also with
    the value of now (``force_source``)."""
    profile = profile or {}
    by_hand = [ProfileWrite(key=key, value=value, source=USER_SOURCE, user_id=user_id, since=(since or {}).get(key)) for key, value in profile.items() if not _is_from(value)]
    from_sources = [ProfileWrite(key=key, value=source.value, source=source.code, source_date=source.source_date, force_source=True) for key, source in (taken or {}).items()]
    return by_hand + from_sources
