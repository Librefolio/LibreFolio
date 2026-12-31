"""The store of the asset profile (plan 68, §3.1, §3.4, §3.7): write a voice only when it changes, read it as steps.

Every value enters through ``catalogue.normalize_value`` and is stored as its JSON text in ``asset_profile_updates``.

- **Order.** The rows of one voice are ordered by (``read_on``, ``id``). «Now» is the last of them; the steps are built
  in that order, so a card and a chart never disagree. ``read_on`` is the day the value is **true from**. A new row takes
  as ``read_on`` the later of today (in the scheduler's time zone) and the ``read_on`` of the voice's row now: without a
  day, a new row is the last one, also on the day the scheduler's time zone moves the date back.
- **True from a day** (PF-M1). A value written by hand may say the day it is true from (``ProfileWrite.since``, not in the
  future): it is compared with the value in force **on that day** (not with «now»), and its row is born with that day. A
  past day puts the row inside the history, so «now» does not move unless the day is later than the row now. A
  row by hand or from before the profile is corrected with ``correct_update`` (its value in place; a new day by removing and
  writing it again, so it is the last of its day); a row of a source is never touched, the correction is a row by hand.
  The panel «Ultime variazioni» is in **writing order** (``created_at``): a correction of the past is the newest change.
- **Different from now.** A value is written only when its stored form differs from the voice's value now, whoever
  wrote either («chiunque l'abbia scritto»): the source alone never makes a row.
- **One datum per day for a source** (87 B8, «as the price and FX providers do»). A source's value whose day is the
  day of the voice's last row, written by that same source, overwrites that row (value, ``source_date``, a new
  ``created_at``; ``read_on`` stays) instead of adding one. The day is the source's date when both say one («dati
  al»), else the day of the reading. Only the last row is overwritten; another source adds its row (a source switched
  off or on stays in the history), a row by hand is never overwritten, and two edits by hand stay two rows. One exception, ``force_source`` (the
  user's «use the source's value», ``{"from": …}``): the row is written in the source's name with the same value too,
  unless now is already that value from that source.
- **Steps.** A read asks one or more assets, some voices (all when none), and a ``DateRangeModel`` or a
  ``MinStartDateRangeModel``; it gets, per asset and voice, the steps that hold in the range, one per stretch (never one
  per day): ``date`` … ``through``, the value and its source. Two neighbouring rows with the same value **and** the same
  source make one step. Several rows on one day: the last one holds that day. ``start: "min"`` is the first ``read_on``
  of the asset among the voices asked; nothing stored, or a first day after ``end``, answers nothing. ``carry_back``
  stretches each voice's first step back to ``start`` (the portfolio engine and the risk ask it, plan I18: «for a date
  we do not have, the oldest we have»), and a voice whose first row comes after ``end`` answers one step over the whole
  range with its first value; without it the steps begin where the history begins. A voice with no rows has nothing to
  carry.
- **Empty on purpose.** ``None`` is a value: stored as NULL, read as a step whose value is ``None``.
- **Forget.** Rows are deleted to forget a change; «now» and the steps then follow from the rows left.
- **Merge.** A voice only the source asset holds moves to the target whole, its rows keeping their ids (``move_voices``).
- **Changes.** The changes of an asset, newest first (writing order), each with the value before it (validity order); the panel leaves out the source
  rows of the volatile voices but those written by hand and the first source row that replaces one.

Writes run under SQLite's write lock (``db.session.begin_writes``): compare and insert are in one write transaction,
so two equal reads arriving together make one row (plan §3.7). The lock holds until the caller commits: between
``write_values`` and the commit nothing waits on the network. What the caller read before ``write_values`` is not
what it compares with: «now» is read again under the lock.

«The same value» is one rule for writing and for steps: the stored form of ``catalogue.normalize_value`` read back from
the row, so a row whose JSON text was written another way (key order, ``"0.6"`` for ``"0.6000"``) is still the same
value. Every reader gets the value in that stored form too. A voice the catalogue does not list is refused
(``catalogue.ProfileValueError``) when written and when asked.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, tzinfo
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import AssetProfileUpdate
from backend.app.db.session import begin_writes
from backend.app.schemas.common import DateRangeModel, MinStartDateRangeModel
from backend.app.schemas.settings import SETTINGS_REGISTRY
from backend.app.services.accounts.global_settings_service import get_setting_value
from backend.app.services.assets.profile.catalogue import CATALOGUE, get_voice, normalize_value
from backend.app.services.financial_math.series_steps import steps_from_rows
from backend.app.utils.datetime_utils import ensure_utc, utcnow, zoneinfo_or_utc

#: Rows of «Ultime variazioni» per page.
CHANGES_PAGE_SIZE = 20
#: The source of a value written by hand.
USER_SOURCE = "user"
#: The source of a value copied from ``classification_params`` by migration 006.
LEGACY_SOURCE = "legacy"
#: The writers that are no source: their rows are never overwritten (87 B8).
_NOT_A_SOURCE = frozenset({USER_SOURCE, LEGACY_SOURCE})


class ProfileStoreError(Exception):
    """A request the store refuses as a whole: nothing was written or deleted."""


class ProfileUpdatesNotFound(ProfileStoreError):
    """Some of the rows asked to be forgotten are not rows of that asset. ``update_ids`` lists them."""

    def __init__(self, asset_id: int, update_ids: Sequence[int]):
        super().__init__(f"asset {asset_id}: no profile rows {sorted(update_ids)}")
        self.asset_id = asset_id
        self.update_ids = tuple(sorted(update_ids))


class ProfileUpdatesNewer(ProfileStoreError):
    """Some of the rows asked to be forgotten were written after ``as_of``: the page that asked had not seen them."""

    def __init__(self, asset_id: int, update_ids: Sequence[int]):
        super().__init__(f"asset {asset_id}: profile rows {sorted(update_ids)} are newer than the page that asked")
        self.asset_id = asset_id
        self.update_ids = tuple(sorted(update_ids))


@dataclass(frozen=True, slots=True)
class ProfileWrite:
    """One value to write: a voice, its raw value (``None``: empty on purpose), who gives it.

    ``source`` is an enricher's code, ``user`` or ``legacy``; ``user_id`` the author of a ``user`` row. ``force_source``
    writes the row in the source's name even with the value now (the user's «use the source's value»). ``since`` is the
    day a value by hand is true from (PF-M1); never for a source's value, never in the future (``ProfileStoreError``).
    """

    key: str
    value: Any
    source: str
    user_id: int | None = None
    source_date: date | None = None
    force_source: bool = False
    since: date | None = None


@dataclass(frozen=True, slots=True)
class ProfileRow:
    """A stored row, its value decoded from JSON (``None``: empty on purpose)."""

    id: int
    asset_id: int
    key: str
    value: Any
    source: str
    user_id: int | None
    read_on: date
    source_date: date | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class ProfileStep:
    """One step of a voice: from ``date`` to ``through`` (both included) the value is ``value``, given by ``source``.

    ``update_id`` is the row the step starts with. ``date`` is cut to the range read; ``opened_on`` (that row's
    ``read_on``) and ``source_date`` (its date at the source) never are: they say when the value was really read, and of
    what day the source says it is (D1c, the tab's «dati al»).
    """

    date: date
    through: date
    value: Any
    source: str
    update_id: int
    opened_on: date | None = None
    source_date: date | None = None


@dataclass(frozen=True, slots=True)
class ProfileChange:
    """A row of «Ultime variazioni»: the row, and the voice's value before it (``has_previous`` False for its first).

    ``before`` is the voice's row before it, from the whole history (hidden rows included): who wrote that value and
    when, for «Cosa è cambiato» (plan 68, E6a). None for the voice's first row."""

    row: ProfileRow
    previous: Any
    has_previous: bool
    before: ProfileRow | None = None


@dataclass(frozen=True, slots=True)
class ProfileChangesPage:
    """One page of changes, newest first, and how many there are in all."""

    items: list[ProfileChange]
    total: int


# =============================================================================
# THE SAME VALUE
# =============================================================================


def _dumps(stored: Any) -> str:
    """The JSON text of a stored form: compact, keys in the order the stored form has them (maps already sorted)."""
    return json.dumps(stored, ensure_ascii=False, separators=(",", ":"))


def _same_value_text(key: str, text: str | None) -> str | None:
    """The one «same value» rule (writes and steps): the row's text, read back through the catalogue's stored form.

    A row written another way (key order, ``"0.6"`` for ``"0.6000"``) gives the text the catalogue would write. A text
    the catalogue no longer accepts (a rule tightened later) stays as it is: it is still compared, never refused here.
    """
    if text is None:
        return None
    try:
        return _dumps(normalize_value(key, json.loads(text)))
    except (ValueError, TypeError):
        # Parsing probe: a value the catalogue refuses today is compared by its own text, not lost
        return text


def _value(record: AssetProfileUpdate) -> Any:
    """The row's value in its stored form (``_same_value_text``), whatever the way its text was written; None for a value
    left empty on purpose."""
    text = _same_value_text(record.key, record.value)
    return None if text is None else json.loads(text)


def _row(record: AssetProfileUpdate) -> ProfileRow:
    return ProfileRow(
        id=record.id,
        asset_id=record.asset_id,
        key=record.key,
        value=_value(record),
        source=record.source,
        user_id=record.user_id,
        read_on=record.read_on,
        source_date=record.source_date,
        created_at=record.created_at,
    )


def _checked_keys(keys: Iterable[str] | None) -> list[str] | None:
    """The voices asked, each one checked against the catalogue; None for all."""
    if keys is None:
        return None
    checked = list(dict.fromkeys(keys))
    for key in checked:
        get_voice(key)
    return checked


_ORDER = (AssetProfileUpdate.asset_id, AssetProfileUpdate.key, AssetProfileUpdate.read_on, AssetProfileUpdate.id)


# =============================================================================
# TODAY AND NOW
# =============================================================================


async def profile_zone(session: AsyncSession) -> tzinfo:
    """The scheduler's time zone (``scheduler_timezone``; UTC when it is not set or not valid): the calendar of the
    profile's days."""
    return zoneinfo_or_utc(await get_setting_value(session, SETTINGS_REGISTRY.global_.SCHEDULER_TIMEZONE.key))


async def profile_today(session: AsyncSession, now: datetime | None = None) -> date:
    """Today in the scheduler's time zone (``scheduler_timezone``; UTC when it is not set or not valid)."""
    return (now or utcnow()).astimezone(await profile_zone(session)).date()


async def _rows_of(session: AsyncSession, asset_ids: Sequence[int], keys: Sequence[str] | None, *, until: date | None = None) -> list[AssetProfileUpdate]:
    statement = select(AssetProfileUpdate).where(AssetProfileUpdate.asset_id.in_(asset_ids))
    if keys is not None:
        statement = statement.where(AssetProfileUpdate.key.in_(keys))
    if until is not None:
        statement = statement.where(AssetProfileUpdate.read_on <= until)
    return list((await session.execute(statement.order_by(*_ORDER))).scalars().all())


def _last_by_key(records: Iterable[AssetProfileUpdate]) -> dict[str, AssetProfileUpdate]:
    """The last record of each voice; ``records`` are in (``read_on``, ``id``) order within a voice."""
    last: dict[str, AssetProfileUpdate] = {}
    for record in records:
        last[record.key] = record
    return last


async def current_rows(session: AsyncSession, asset_id: int, keys: Iterable[str] | None = None) -> dict[str, ProfileRow]:
    """«Now» of each voice of ``asset_id`` (of ``keys``, or all): its last row in (``read_on``, ``id``) order."""
    records = await _rows_of(session, [asset_id], _checked_keys(keys))
    return {key: _row(record) for key, record in _last_by_key(records).items()}


async def current_rows_of(session: AsyncSession, asset_ids: Sequence[int], keys: Iterable[str] | None = None) -> dict[int, dict[str, ProfileRow]]:
    """«Now» of each voice of each asset (of ``keys``, or all); an asset with no row is left out."""
    asset_ids = list(dict.fromkeys(asset_ids))
    if not asset_ids:
        return {}
    by_asset: dict[int, list[AssetProfileUpdate]] = {}
    for record in await _rows_of(session, asset_ids, _checked_keys(keys)):
        by_asset.setdefault(record.asset_id, []).append(record)
    return {asset_id: {key: _row(record) for key, record in _last_by_key(records).items()} for asset_id, records in by_asset.items()}


# =============================================================================
# WRITE
# =============================================================================


async def write_values(session: AsyncSession, asset_id: int, writes: Sequence[ProfileWrite], *, today: date) -> list[ProfileRow]:
    """Write each value that differs from now (or a ``force_source`` one); the rows written, in order. Not committed.

    One datum per day for a source (87 B8): a source's value whose day is the day of the voice's last row, by the same
    source, overwrites that row (``_same_day``) instead of adding one; the row overwritten is among those returned.

    A value by hand with ``since`` earlier than today is compared with the value in force on that day and written on it
    (PF-M1): it never becomes the «now» the writes after it compare with, unless it is the last row of the voice.

    Every value and day is checked first (``catalogue.ProfileValueError``, ``ProfileStoreError``): one refused write
    writes nothing.
    """
    prepared = _prepared(writes, today)
    if not prepared:
        return []
    await begin_writes(session, AssetProfileUpdate)
    keys = list(dict.fromkeys(write.key for write, _ in prepared))
    # «now» per voice: its last row, replaced by each write of this call, so a second write of the same voice compares
    # with the first
    latest = _last_by_key(await _rows_of(session, [asset_id], keys))
    written: list[AssetProfileUpdate] = []
    for write, stored in prepared:
        text = None if stored is None else _dumps(stored)
        if write.since is not None and write.since < today:
            await _add_dated(session, asset_id, write, text, written)
            continue
        current = latest.get(write.key)
        if current is None:
            if text is None:
                continue  # emptying a voice that holds nothing changes nothing
        else:
            same_value = _same_value_text(write.key, current.value) == text
            if same_value and not write.force_source:
                continue
            if same_value and current.source == write.source:
                continue  # «use the source's value» when now is already that value from that source
        read_on = today if current is None else max(today, current.read_on)
        if current is not None and _same_day(current, write, read_on):
            current.value = text
            current.source_date = write.source_date
            current.created_at = utcnow()  # written again: newer than a page that read it before (`forget_updates`)
            if not any(record is current for record in written):
                written.append(current)
            continue
        record = AssetProfileUpdate(
            asset_id=asset_id,
            key=write.key,
            value=text,
            source=write.source,
            user_id=write.user_id,
            read_on=read_on,
            source_date=write.source_date,
        )
        session.add(record)
        written.append(record)
        latest[write.key] = record
    await session.flush()
    return [_row(record) for record in written]


def _prepared(writes: Sequence[ProfileWrite], today: date) -> list[tuple[ProfileWrite, Any]]:
    """Every write with its value in stored form; each value and day checked before anything is written."""
    prepared = [(write, normalize_value(write.key, write.value)) for write in writes]
    for write in writes:
        _check_since(write.source, write.since, today)
    return prepared


def _check_since(source: str, since: date | None, today: date) -> None:
    """The day a value is true from: only for a value by hand, and not after today (``ProfileStoreError``)."""
    if since is None:
        return
    if source not in _NOT_A_SOURCE:
        raise ProfileStoreError(f"a day «true from» belongs to a value by hand, not to the source {source!r}")
    if since > today:
        raise ProfileStoreError(f"the day {since.isoformat()} a value is true from is in the future (today is {today.isoformat()})")


async def _add_dated(session: AsyncSession, asset_id: int, write: ProfileWrite, text: str | None, written: list[AssetProfileUpdate]) -> None:
    """Add the row of a value by hand «true from» a past day, unless the value in force on that day is already it.

    The value in force on a day is the last row of the voice on or before it, in (``read_on``, ``id``) order, the rows of
    this call included: a value dated before the voice's first row has nothing in force. «Now» is not read here: a dated
    write never takes its place for the writes that follow."""
    assert write.since is not None
    if written:
        await session.flush()  # the rows of this call are on the database for the query below
    in_force = _last_by_key(await _rows_of(session, [asset_id], [write.key], until=write.since)).get(write.key)
    if in_force is None:
        if text is None:
            return  # emptying a voice that holds nothing on that day changes nothing
    elif _same_value_text(write.key, in_force.value) == text:
        return
    record = AssetProfileUpdate(asset_id=asset_id, key=write.key, value=text, source=write.source, user_id=write.user_id, read_on=write.since, source_date=write.source_date)
    session.add(record)
    written.append(record)


def _same_day(current: AssetProfileUpdate, write: ProfileWrite, read_on: date) -> bool:
    """A source's write that falls on the day of that same source's last row of the voice (87 B8): the source's date when
    both say one («dati al»), else the day of the reading. A row by hand (or from before the profile) is never
    overwritten, and a write by hand always adds a row: the rule is the price providers', for a source's data. Another
    source adds its row, so a source switched off or on stays in the history (B2b)."""
    if current.source in _NOT_A_SOURCE or current.source != write.source:
        return False
    if current.source_date is not None or write.source_date is not None:
        return current.source_date == write.source_date
    return current.read_on == read_on


# =============================================================================
# READ AS STEPS
# =============================================================================


async def _first_days(session: AsyncSession, asset_ids: Sequence[int], keys: Sequence[str] | None) -> dict[int, date]:
    """The first ``read_on`` of each asset among ``keys`` (all voices when None): what ``start: "min"`` stands for."""
    statement = select(AssetProfileUpdate.asset_id, func.min(AssetProfileUpdate.read_on)).where(AssetProfileUpdate.asset_id.in_(asset_ids))
    if keys is not None:
        statement = statement.where(AssetProfileUpdate.key.in_(keys))
    rows = (await session.execute(statement.group_by(AssetProfileUpdate.asset_id))).all()
    return {asset_id: first for asset_id, first in rows if first is not None}


async def first_read_days(session: AsyncSession, asset_ids: Sequence[int], keys: Iterable[str] | None = None) -> dict[int, date]:
    """The first ``read_on`` of each asset among ``keys`` (all voices when None); an asset with no row is left out."""
    return await _first_days(session, list(dict.fromkeys(asset_ids)), _checked_keys(keys))


def _last_of_each_day(records: Sequence[AssetProfileUpdate]) -> list[AssetProfileUpdate]:
    """One record per voice and day, the last in (``read_on``, ``id``) order: several rows on one day are normal (plan
    §3.7), and ``series_steps.steps_from_rows`` takes one row per day."""
    kept: dict[tuple[str, date], AssetProfileUpdate] = {}
    for record in records:
        kept[(record.key, record.read_on)] = record
    return list(kept.values())


async def read_steps(
    session: AsyncSession,
    asset_ids: Sequence[int],
    date_range: DateRangeModel | MinStartDateRangeModel,
    keys: Iterable[str] | None = None,
    *,
    carry_back: bool = False,
) -> dict[int, dict[str, list[ProfileStep]]]:
    """The steps of each asset and voice in ``date_range``; an asset or a voice with no step in it is left out."""
    checked = _checked_keys(keys)
    asset_ids = list(dict.fromkeys(asset_ids))
    if not asset_ids:
        return {}
    end = date_range.end if date_range.end is not None else date_range.start
    if isinstance(date_range, MinStartDateRangeModel):
        starts = await _first_days(session, asset_ids, checked)
    else:
        starts = dict.fromkeys(asset_ids, date_range.start)
    # carry_back reads past ``end`` too: a voice whose history begins after the range still lends its first value to it
    records = await _rows_of(session, list(starts), checked, until=None if carry_back else end)
    by_asset: dict[int, list[AssetProfileUpdate]] = {}
    for record in records:
        by_asset.setdefault(record.asset_id, []).append(record)
    result: dict[int, dict[str, list[ProfileStep]]] = {}
    for asset_id, asset_records in by_asset.items():
        if starts[asset_id] <= end and (voices := _asset_steps(asset_records, starts[asset_id], end, carry_back=carry_back)):
            result[asset_id] = voices
    return result


def _asset_steps(records: Sequence[AssetProfileUpdate], start: date, end: date, *, carry_back: bool) -> dict[str, list[ProfileStep]]:
    """The steps of one asset's voices from ``start`` to ``end``; ``records`` in (``read_on``, ``id``) order per voice,
    past ``end`` too when ``carry_back``."""
    steps = steps_from_rows(
        _last_of_each_day([record for record in records if record.read_on <= end]),
        day=lambda record: record.read_on,
        values=lambda record: (_same_value_text(record.key, record.value), record.source),
        key=lambda record: record.key,
        range_start=start,
        range_end=end,
    )
    voices: dict[str, list[ProfileStep]] = {}
    for step in steps:
        voices.setdefault(step.row.key, []).append(_step(step.row, step.date, step.through))
    if carry_back:
        for voice_steps in voices.values():
            if voice_steps[0].date > start:
                voice_steps[0] = dataclasses.replace(voice_steps[0], date=start)
        # A voice whose first row comes after the range: its first value holds the whole range (plan I18, «for a date we
        # do not have, the oldest we have»)
        for record in records:
            if record.key not in voices:
                voices[record.key] = [_step(record, start, end)]
    return voices


def _step(record: AssetProfileUpdate, first: date, through: date) -> ProfileStep:
    return ProfileStep(date=first, through=through, value=_value(record), source=record.source, update_id=record.id, opened_on=record.read_on, source_date=record.source_date)


async def rows_fingerprint(session: AsyncSession, asset_ids: Iterable[int], keys: Iterable[str]) -> tuple[int, int, datetime | None]:
    """What a cache of a reader of ``keys`` for ``asset_ids`` keys on: the rows' count, the sum of their ids and the
    latest ``created_at``. A new row moves all three; a forgotten one moves the count; an id given again after a forget
    (no AUTOINCREMENT, A2) moves ``created_at``."""
    ids = sorted(set(asset_ids))
    if not ids:
        return (0, 0, None)
    statement = select(func.count(AssetProfileUpdate.id), func.coalesce(func.sum(AssetProfileUpdate.id), 0), func.max(AssetProfileUpdate.created_at))
    statement = statement.where(AssetProfileUpdate.asset_id.in_(ids), AssetProfileUpdate.key.in_(_checked_keys(keys) or []))
    count, total, latest = (await session.execute(statement)).one()
    return (int(count), int(total), latest)


# =============================================================================
# CORRECT
# =============================================================================

#: «The value is not part of the correction» (``None`` is a value: empty on purpose).
KEEP: Any = object()


async def correct_update(
    session: AsyncSession,
    asset_id: int,
    update_id: int,
    *,
    value: Any = KEEP,
    since: date | None = None,
    user_id: int | None,
    today: date,
    as_of: datetime | None = None,
) -> ProfileRow:
    """Correct a row of ``asset_id``: its value, the day it is true from, or both; the row the value is in now. Not committed.

    - A row **by hand** (or from before the profile, ``legacy``): its value is changed in place, with the corrector's
      name and a new ``created_at`` (a page that read it before can no longer correct it without reading again). A new
      day is a row removed and written again, so it is the last one of its day.
    - A row of a **source** is never touched: the correction is a row by hand, the value given (the row's own when none)
      on the day given (the row's day when none), written after it, so it holds that day.

    All or nothing: a row that is not that asset's raises ``ProfileUpdatesNotFound``, one written after ``as_of``
    ``ProfileUpdatesNewer``, a day in the future ``ProfileStoreError``, a value the voice refuses
    ``catalogue.ProfileValueError``; nothing is changed.
    """
    await begin_writes(session, AssetProfileUpdate)
    record = (await session.execute(select(AssetProfileUpdate).where(AssetProfileUpdate.asset_id == asset_id, AssetProfileUpdate.id == update_id))).scalar_one_or_none()
    if record is None:
        raise ProfileUpdatesNotFound(asset_id, [update_id])
    if as_of is not None and ensure_utc(record.created_at) > ensure_utc(as_of):
        raise ProfileUpdatesNewer(asset_id, [update_id])
    _check_since(USER_SOURCE, since, today)
    if value is KEEP:
        text = _same_value_text(record.key, record.value)
    else:
        stored = normalize_value(record.key, value)
        text = None if stored is None else _dumps(stored)
    day = since if since is not None else record.read_on
    if record.source in _NOT_A_SOURCE and day == record.read_on:
        record.value = text
        record.source = USER_SOURCE
        record.user_id = user_id
        record.created_at = utcnow()  # written again: newer than a page that read it before
        await session.flush()
        return _row(record)
    if record.source in _NOT_A_SOURCE:
        await session.delete(record)  # written again below, so it is the last of its new day
    corrected = AssetProfileUpdate(asset_id=asset_id, key=record.key, value=text, source=USER_SOURCE, user_id=user_id, read_on=day)
    session.add(corrected)
    await session.flush()
    return _row(corrected)


# =============================================================================
# FORGET
# =============================================================================


async def forget_updates(session: AsyncSession, asset_id: int, update_ids: Sequence[int], *, as_of: datetime | None = None) -> int:
    """Delete those rows of ``asset_id``; how many. Not committed.

    All or nothing: an id that is not a row of that asset raises ``ProfileUpdatesNotFound``, a row created after
    ``as_of`` raises ``ProfileUpdatesNewer``, and nothing is deleted.
    """
    wanted = set(update_ids)
    if not wanted:
        return 0
    await begin_writes(session, AssetProfileUpdate)
    statement = select(AssetProfileUpdate.id, AssetProfileUpdate.created_at).where(AssetProfileUpdate.asset_id == asset_id, AssetProfileUpdate.id.in_(wanted))
    found = dict((await session.execute(statement)).all())
    missing = wanted - set(found)
    if missing:
        raise ProfileUpdatesNotFound(asset_id, sorted(missing))
    if as_of is not None:
        newer = [update_id for update_id, created_at in found.items() if created_at > ensure_utc(as_of)]
        if newer:
            raise ProfileUpdatesNewer(asset_id, newer)
    result = await session.execute(delete(AssetProfileUpdate).where(AssetProfileUpdate.asset_id == asset_id, AssetProfileUpdate.id.in_(wanted)).execution_options(synchronize_session=False))
    return result.rowcount


# =============================================================================
# CHANGES
# =============================================================================


async def recent_changes(session: AsyncSession, asset_id: int, *, key: str | None = None, page: int = 0, page_size: int = CHANGES_PAGE_SIZE) -> ProfileChangesPage:
    """The changes of ``asset_id``, newest first, one page. ``previous`` and ``before`` are the row before it in validity
    order (``read_on``, ``id``).

    Without ``key``, the panel, in **writing order** (``created_at``, ``id``): a correction of the past is the newest
    change (PF-D5). Every voice, but for a volatile voice only the rows written by hand and the first source row after one.
    With ``key``, the history of that voice, in **validity order** as its lane shows it: all its rows.
    """
    records = await _rows_of(session, [asset_id], None if key is None else _checked_keys([key]))
    changes: list[ProfileChange] = []
    previous: dict[str, AssetProfileUpdate] = {}
    for record in records:
        before = previous.get(record.key)
        previous[record.key] = record
        if key is None and not _shown_in_panel(record, before):
            continue
        prior = _row(before) if before is not None else None
        changes.append(ProfileChange(row=_row(record), previous=prior.value if prior is not None else None, has_previous=prior is not None, before=prior))
    if key is None:
        # Across voices: the moment each row was written, then its id (``created_at`` of a row just written is aware, one read
        # back is naive: both are UTC)
        changes.sort(key=lambda change: (ensure_utc(change.row.created_at), change.row.id))
    changes.reverse()
    first = page * page_size
    return ProfileChangesPage(items=changes[first : first + page_size], total=len(changes))


def _shown_in_panel(record: AssetProfileUpdate, before: AssetProfileUpdate | None) -> bool:
    """Whether the panel shows a row: every row of a voice that keeps still; for a volatile voice, only the rows written
    by hand and the source row that replaces one (plan §3.7, «Ultime variazioni»)."""
    voice = CATALOGUE.get(record.key)
    if voice is None or not voice.volatile:
        return True
    return record.source == USER_SOURCE or (before is not None and before.source == USER_SOURCE)


# =============================================================================
# MERGE
# =============================================================================


async def move_voices(session: AsyncSession, source_id: int, target_id: int) -> dict[str, Any]:
    """Merge of two assets (plan 68, A5): move to ``target_id`` each voice ``source_id`` holds now with a value and the
    target has no row of; the voices moved and their value now. Not committed.

    A voice moves whole, by changing only ``asset_id``: its rows keep their ids and days, so its order is unchanged and
    two histories of one voice never mix. A voice the target has rows of — even emptied on purpose — stays the target's.
    The rest of the source's profile goes with the source (``CASCADE``).
    """
    source_now = await current_rows(session, source_id)
    target_keys = set((await session.execute(select(AssetProfileUpdate.key).where(AssetProfileUpdate.asset_id == target_id).distinct())).scalars().all())
    moved = {key: row.value for key, row in source_now.items() if row.value is not None and key not in target_keys}
    if moved:
        statement = update(AssetProfileUpdate).where(AssetProfileUpdate.asset_id == source_id, AssetProfileUpdate.key.in_(list(moved)))
        await session.execute(statement.values(asset_id=target_id).execution_options(synchronize_session=False))
    return moved
