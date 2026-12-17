"""
Date and time utilities for LibreFolio.

Provides timezone-aware datetime helpers and date manipulation functions.
"""

import calendar
from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from pydantic import BeforeValidator, PlainSerializer


def utcnow() -> datetime:
    """
    Get current UTC datetime with timezone info.

    Returns:
        datetime: Current datetime in UTC with tzinfo set to timezone.utc

    Example:
        >>> now = utcnow()
        >>> now.tzinfo
        datetime.timezone.utc

    Note:
        Always use this function instead of datetime.now() to ensure
        timezone-aware timestamps across the application.
    """
    return datetime.now(UTC)


def from_iso_text(text: str) -> datetime:
    """``datetime.fromisoformat`` that also reads a trailing ``Z`` after a date alone (``"2024-03-05Z"``), which Python
    3.13 refuses; a ``Z`` after a time it reads itself. A date alone comes back naive, as ``fromisoformat`` gives it.
    Raises ``ValueError`` as ``fromisoformat`` does."""
    return datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)


def ensure_utc(dt: datetime | str | None) -> datetime | None:
    """
    Ensure a datetime is timezone-aware (UTC).

    SQLite stores datetime as naive strings. When reading back,
    we need to add UTC timezone info if missing.

    Args:
        dt: A datetime (possibly naive), ISO string, or None

    Returns:
        A timezone-aware datetime in UTC, or None
    """
    if dt is None:
        return None

    if isinstance(dt, str):
        # Parse ISO string
        dt = from_iso_text(dt)

    if dt.tzinfo is None:
        # Naive datetime - assume UTC
        return dt.replace(tzinfo=UTC)

    return dt


def parse_utc_instant(value: object) -> datetime | None:
    """A stored ISO 8601 instant, aware and in UTC; ``None`` for anything that is not one. Never raises.

    The one tolerant reader of an instant the backend wrote itself (a state file, a job log, a mark): an instant with no
    zone is read as UTC, the zone the backend always writes, and an offset is converted to UTC (same instant). A probe
    whose failure is the answer: a damaged value costs only itself. ``ensure_utc`` is the strict reader, which raises.
    """
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value)
        return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)
    except (ValueError, OverflowError):  # OverflowError: an instant that leaves the calendar in UTC
        return None


def serialize_datetime_utc(dt: datetime | None) -> str | None:
    """
    Serialize datetime to ISO 8601 with Z suffix for UTC.

    This ensures frontend Zod validation passes (expects datetime with offset).
    """
    if dt is None:
        return None

    # Ensure timezone-aware
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)

    # Format with Z for UTC
    iso_str = dt.isoformat()

    # Replace +00:00 with Z for cleaner format
    if iso_str.endswith("+00:00"):
        iso_str = iso_str[:-6] + "Z"

    return iso_str


# Annotated type for datetime fields that need UTC serialization
# Use this in Pydantic schemas for created_at/updated_at fields
UTCDateTime = Annotated[datetime, BeforeValidator(ensure_utc), PlainSerializer(serialize_datetime_utc, return_type=str)]


def today_date() -> date:
    """
    Get current date (UTC).

    Returns:
        date: Current date in UTC

    Example:
        >>> today = today_date()
        >>> isinstance(today, date)
        True
    """
    return datetime.now(UTC).date()


def server_today() -> date:
    """Today by the server's calendar: its local date, as ``date.today()`` reads it (``today_date()`` above is UTC's).

    The day ``latest_range_end()`` follows. A broker import that keeps only settled rows compares with it (N74, the plugin
    guide's rule «the operation date, and only settled rows»): a row whose value date comes after it has not settled yet, and arrives with the next
    export.
    """
    return date.today()


def latest_range_end() -> date:
    """The latest day a requested date range may reach: tomorrow, by the server's calendar (R13-SEC7-1).

    Portfolio, lots and AI Export ranges are walked day by day, so an end far in the future held the instance for
    minutes. One day past today is the slack for a user east of the server, whose today is already the server's
    tomorrow; a later day holds no data. It is read where a range enters: ``PortfolioCalculationEngine.calculate``,
    ``PortfolioService.get_summary`` / ``get_report``, ``LotsAnalysisService.get_lots_analysis``, risk's portfolio scope
    (``risk.scope.load_scope_inputs``) and ``AiExportSnapshotService.prepare_request``.

    The server's local date, like ``date.today()`` in those modules (``today_date()`` above is UTC's): ``server_today()``
    plus one day.
    """
    return server_today() + timedelta(days=1)


def shift_date(value: date, days: int) -> date:
    """``value`` moved by ``days``, held at the calendar's ends (``date.min``, ``date.max``) instead of raising
    ``OverflowError`` (W-B71).

    For a window around a date a request or a parsed report names — the promote and event suggestions (± a tolerance),
    the days around a report set's coverage and checkpoints — whose date may sit at an edge of the calendar: such a date
    is refused when a transaction is saved (N74), but a suggestion or a check reads it, and
    ``date(1, 1, 1) - timedelta(days=1)`` raised (a 500).
    """
    try:
        return value + timedelta(days=days)
    except OverflowError:
        return date.max if days > 0 else date.min


def months_before(value: date, months: int) -> date:
    """The same day ``months`` calendar months before ``value``, held at the end of a shorter month.

    2026-03-31 less one month is 2026-02-28; 2024-02-29 less twelve months is 2023-02-28. The rule of the «1 year»
    presets of the frontend (``aiExportOptions.subtractMonths``, the Dashboard's ``addMonths(today, -12)``), so a
    window cut here and one cut there start on the same day (78 L8: the risk evidence of AI Export). Held at
    ``date.min`` instead of raising when the shift leaves the calendar, as ``shift_date`` is.
    """
    if months < 0:
        raise ValueError("months_before takes a non-negative number of months")
    index = value.year * 12 + (value.month - 1) - months
    if index < 12:  # before year 1
        return date.min
    year, month_index = divmod(index, 12)
    month = month_index + 1
    return date(year, month, min(value.day, calendar.monthrange(year, month)[1]))


def day_before(day: date) -> date | None:
    """The calendar day before ``day``; None for ``date.min`` (0001-01-01), which has none (MF-SEC8-2b).

    Not ``shift_date(day, -1)``: saturating would answer ``date.min`` itself, and a caller asking what was held at the
    end of the day before would count the movements of ``date.min`` as already held then. Use ``shift_date`` for a
    window's edge, which may stop at the calendar's end; use ``day_before`` where "the day before" must exist — the
    holdings an income or a cost on that day is allocated to (FIFO economic events, Yield on Cost), read as nothing held
    when it does not. A row stored on ``date.min`` by an older version made ``day - timedelta(days=1)`` raise.
    """
    return None if day == date.min else day - timedelta(days=1)


def days_through(start: date, end: date) -> list[date]:
    """Every calendar day from ``start`` through ``end``, both included; empty when ``end`` is before ``start``."""
    return [start + timedelta(days=offset) for offset in range((end - start).days + 1)]


def parse_ISO_date(v) -> date:
    if isinstance(v, date):
        return v
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, str):
        try:
            return date.fromisoformat(v)
        except ValueError as e:
            raise ValueError(f"Input must be an ISO date string (YYYY-MM-DD). Error: {e}") from e
    raise TypeError(f"Input must be a str, date or datetime, got {type(v)}")


def zoneinfo_or_utc(name: str | None) -> "ZoneInfo":  # noqa: F821 — the zoneinfo type, imported in the body
    """The IANA zone ``name``, or UTC when it is empty or not a zone: the one rule of the scheduler's time zone
    (``scheduler_timezone``), shared by the scheduler and the profile store (plan 68, B6)."""
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError  # noqa: PLC0415 — a leaf module: zoneinfo only where a zone is read

    try:
        return ZoneInfo(str(name)) if name else ZoneInfo("UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")
