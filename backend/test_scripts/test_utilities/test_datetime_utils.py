"""
Test datetime utilities.
All test is independent of the others, so help use pytest features.
"""

import random
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from backend.app.utils import datetime_utils
from backend.app.utils.datetime_utils import ensure_utc, parse_ISO_date, serialize_datetime_utc, utcnow
from backend.app.utils.day_spans import merged_spans

# ============================================================================
# TESTS: utcnow
# ============================================================================


def test_utcnow_returns_datetime():
    """Test that utcnow() returns a datetime object."""
    result = utcnow()
    assert isinstance(result, datetime)


def test_utcnow_has_timezone_info():
    """Test that utcnow() returns timezone-aware datetime."""
    result = utcnow()
    assert result.tzinfo is not None
    assert result.tzinfo == UTC


def test_utcnow_returns_current_time():
    """Test that utcnow() returns approximately current time."""
    before = datetime.now(UTC)
    result = utcnow()
    after = datetime.now(UTC)

    # Result should be between before and after (within same second)
    assert before <= result <= after


def test_utcnow_multiple_calls():
    """Test that multiple calls to utcnow() return increasing times."""
    first = utcnow()
    second = utcnow()

    # Second call should be same or later than first
    assert second >= first


def test_utcnow_tzinfo_is_utc():
    """Test that utcnow() specifically returns UTC timezone."""
    result = utcnow()
    assert result.tzinfo == UTC
    assert result.utcoffset().total_seconds() == 0


def test_ensure_utc_adds_timezone_to_naive_datetime():
    """Test that ensure_utc() assumes UTC for naive datetimes."""
    naive = datetime(2025, 1, 1, 12, 30, 45)

    result = ensure_utc(naive)

    assert result == datetime(2025, 1, 1, 12, 30, 45, tzinfo=UTC)


def test_ensure_utc_parses_iso_string():
    """Test that ensure_utc() parses ISO strings with Z suffix."""
    result = ensure_utc("2025-01-01T12:30:45Z")

    assert result == datetime(2025, 1, 1, 12, 30, 45, tzinfo=UTC)


def test_serialize_datetime_utc_normalizes_utc_suffix():
    """Test that serialize_datetime_utc() emits Z for UTC datetimes."""
    result = serialize_datetime_utc(datetime(2025, 1, 1, 12, 30, 45, tzinfo=UTC))

    assert result == "2025-01-01T12:30:45Z"


def test_serialize_datetime_utc_adds_utc_to_naive_datetime():
    """Test that serialize_datetime_utc() assumes UTC for naive datetimes."""
    result = serialize_datetime_utc(datetime(2025, 1, 1, 12, 30, 45))

    assert result == "2025-01-01T12:30:45Z"


def test_serialize_datetime_utc_preserves_non_utc_offset():
    """Test that serialize_datetime_utc() keeps non-UTC offsets unchanged."""
    result = serialize_datetime_utc(datetime(2025, 1, 1, 12, 30, 45, tzinfo=timezone(timedelta(hours=2))))

    assert result == "2025-01-01T12:30:45+02:00"


def test_parse_iso_date_accepts_string_and_date():
    """Test that parse_ISO_date() handles string and date inputs."""
    assert parse_ISO_date("2025-01-01") == date(2025, 1, 1)
    assert parse_ISO_date(date(2025, 1, 3)) == date(2025, 1, 3)


# ============================================================================
# TESTS: parse_utc_instant (D0-bis H2-17: one tolerant reader of a stored ISO instant)
# ============================================================================


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2001-02-03T04:05:06+00:00", datetime(2001, 2, 3, 4, 5, 6, tzinfo=UTC)),
        ("2001-02-03T04:05:06Z", datetime(2001, 2, 3, 4, 5, 6, tzinfo=UTC)),
        ("2001-02-03T06:05:06+02:00", datetime(2001, 2, 3, 4, 5, 6, tzinfo=UTC)),
        ("2001-02-03T04:05:06", datetime(2001, 2, 3, 4, 5, 6, tzinfo=UTC)),
    ],
    ids=["utc", "z-suffix", "offset-converted", "naive-read-as-utc"],
)
def test_parse_utc_instant_answers_the_instant_in_utc(text: str, expected: datetime):
    """An instant with no zone is read as UTC, the zone the backend writes; an offset is converted to UTC."""
    moment = datetime_utils.parse_utc_instant(text)
    assert moment == expected
    assert moment.utcoffset() == timedelta(0) and moment.tzinfo is UTC


@pytest.mark.parametrize("value", [None, "", "yesterday", 5, b"2001-02-03", "0001-01-01T00:00:00+01:00"], ids=["none", "empty", "not-a-date", "a-number", "bytes", "before-year-one-in-utc"])
def test_parse_utc_instant_of_anything_else_is_none(value: object):
    """A probe whose failure is the answer: never raises."""
    assert datetime_utils.parse_utc_instant(value) is None


# ============================================================================
# TESTS: days_through (D0-bis H2-18: every day from one date through another)
# ============================================================================


def test_days_through_lists_every_day_both_ends_included():
    assert datetime_utils.days_through(date(2024, 2, 27), date(2024, 3, 1)) == [date(2024, 2, 27), date(2024, 2, 28), date(2024, 2, 29), date(2024, 3, 1)]
    assert datetime_utils.days_through(date(2024, 1, 5), date(2024, 1, 5)) == [date(2024, 1, 5)]


def test_days_through_an_end_before_the_start_is_empty():
    assert datetime_utils.days_through(date(2024, 1, 5), date(2024, 1, 4)) == []


# ============================================================================
# TESTS: months_before (78 L8a: the 12-month window of the AI Export risk evidence)
# ============================================================================


@pytest.mark.parametrize(
    ("value", "months", "expected"),
    [
        (date(2026, 11, 23), 12, date(2025, 11, 23)),
        (date(2026, 3, 31), 1, date(2026, 2, 28)),
        (date(2024, 2, 29), 12, date(2023, 2, 28)),
        (date(2025, 2, 28), 12, date(2024, 2, 28)),
        (date(2026, 1, 15), 1, date(2025, 12, 15)),
        (date(2026, 5, 31), 0, date(2026, 5, 31)),
        (date(9999, 12, 31), 0, date(9999, 12, 31)),
        (date(2, 1, 1), 12, date(1, 1, 1)),
    ],
)
def test_months_before_keeps_the_day_held_at_the_end_of_a_shorter_month(value: date, months: int, expected: date):
    """The rule of the frontend's «1 year» presets (`subtractMonths(end, 12)`, `addMonths(today, -12)`)."""
    assert datetime_utils.months_before(value, months) == expected


def test_months_before_holds_at_the_start_of_the_calendar():
    assert datetime_utils.months_before(date(1, 6, 1), 12) == date.min


def test_months_before_refuses_a_negative_shift():
    with pytest.raises(ValueError, match="non-negative"):
        datetime_utils.months_before(date(2026, 1, 1), -1)


# ============================================================================
# TESTS: shift_date (W-B71)
# ============================================================================
#
# W-B71: three windows compute ``date ± timedelta`` on a date a request carries — promote-suggest
# (``promote_suggest_bulk``), events suggest (``suggest_events_bulk``) and the BRIM gap-fix's end of day
# (``get_balances_at_end_of``) — and raise OverflowError, a 500, at the calendar's edge. The cure is one helper,
# ``shift_date(value, days)``: the date moved by whole days, cut at date.min / date.max instead of raising.
#
# It does not exist yet, so every test that calls it looks it up first (``_shift_date``): the collection always
# succeeds, and each test fails naming what is missing. The two fixture guards pass today: they prove each expected
# value of the tables with plain ``timedelta`` arithmetic, and that each saturating case really overflows it, so once
# the helper exists a red here is about the helper, never about the table.

SHIFT_DATE_MISSING = "W-B71: backend/app/utils/datetime_utils.py has no shift_date(value, days) — the helper that moves a date by whole days and saturates at date.min / date.max instead of raising OverflowError, for the promote-suggest and events-suggest windows and the gap-fix's end of day"

# Shifts that stay inside the calendar: plain date arithmetic, whatever the month, the leap year or the edge they reach.
ORDINARY_SHIFTS = [
    pytest.param(date(2024, 6, 15), 0, date(2024, 6, 15), id="zero"),
    pytest.param(date(2026, 3, 10), -7, date(2026, 3, 3), id="a-week-back"),
    pytest.param(date(2026, 3, 10), 30, date(2026, 4, 9), id="thirty-days-on"),
    pytest.param(date(2024, 2, 28), 1, date(2024, 2, 29), id="onto-a-leap-day"),
    pytest.param(date(2024, 2, 29), 1, date(2024, 3, 1), id="off-a-leap-day"),
    pytest.param(date(2024, 3, 1), -1, date(2024, 2, 29), id="back-onto-a-leap-day"),
    pytest.param(date(2023, 2, 28), 1, date(2023, 3, 1), id="no-leap-day-in-2023"),
    pytest.param(date(1900, 2, 28), 1, date(1900, 3, 1), id="no-leap-day-in-1900"),
    pytest.param(date(2000, 2, 28), 1, date(2000, 2, 29), id="a-leap-day-in-2000"),
    pytest.param(date(2024, 4, 30), 1, date(2024, 5, 1), id="end-of-a-30-day-month"),
    pytest.param(date(2024, 5, 1), -1, date(2024, 4, 30), id="back-to-the-end-of-a-30-day-month"),
    pytest.param(date(2024, 1, 31), 30, date(2024, 3, 1), id="across-a-leap-february"),
    pytest.param(date(2024, 12, 31), 1, date(2025, 1, 1), id="end-of-the-year"),
    pytest.param(date(2025, 1, 1), -1, date(2024, 12, 31), id="back-across-the-year"),
    pytest.param(date(1, 1, 8), -7, date.min, id="exactly-onto-the-first-day"),
    pytest.param(date(9999, 12, 24), 7, date.max, id="exactly-onto-the-last-day"),
    pytest.param(date.min, 1, date(1, 1, 2), id="off-the-first-day"),
    pytest.param(date.max, -1, date(9999, 12, 30), id="off-the-last-day"),
    pytest.param(date.min, 0, date.min, id="zero-on-the-first-day"),
    pytest.param(date.max, 0, date.max, id="zero-on-the-last-day"),
]

# Shifts that would leave the calendar: cut at its edge, in the shift's direction. ±7 and ±30 are the promote-suggest
# window (tolerance_days 7 by default, 30 at most), ±1 the gap-fix's next day.
SATURATING_SHIFTS = [
    pytest.param(date.min, -1, date.min, id="a-day-before-the-first-day"),
    pytest.param(date.max, 1, date.max, id="a-day-after-the-last-day"),
    pytest.param(date(1, 1, 3), -7, date.min, id="a-week-back-from-the-third-day"),
    pytest.param(date(9999, 12, 28), 7, date.max, id="a-week-on-from-the-28th-of-december-9999"),
    pytest.param(date.min, -30, date.min, id="thirty-days-before-the-first-day"),
    pytest.param(date.max, 30, date.max, id="thirty-days-after-the-last-day"),
]


def _shift_date() -> Callable[[date, int], date]:
    """``datetime_utils.shift_date``, looked up by the test that calls it: while it is missing, that test fails naming it."""
    found = getattr(datetime_utils, "shift_date", None)
    if found is None:
        pytest.fail(SHIFT_DATE_MISSING, pytrace=False)
    return found


@pytest.mark.parametrize(("value", "days", "expected"), ORDINARY_SHIFTS)
def test_shift_date_is_plain_arithmetic_inside_the_calendar(value: date, days: int, expected: date):
    """W-B71 — red until shift_date exists: a shift that stays inside the calendar is exact, onto its edge days included."""
    shift_date = _shift_date()

    assert shift_date(value, days) == expected, f"W-B71: shift_date({value.isoformat()}, {days}) must be {expected.isoformat()}, as {value.isoformat()} + timedelta(days={days})"


@pytest.mark.parametrize(("value", "days", "expected"), SATURATING_SHIFTS)
def test_shift_date_saturates_at_the_calendars_edge(value: date, days: int, expected: date):
    """W-B71 — red until shift_date exists: a shift past the calendar's edge stops on it instead of raising OverflowError."""
    shift_date = _shift_date()

    try:
        result = shift_date(value, days)
    except OverflowError as exc:
        pytest.fail(f"W-B71: shift_date({value.isoformat()}, {days}) raised OverflowError ({exc}); past the calendar's edge it must stop on {expected.isoformat()}", pytrace=False)
    assert result == expected, f"W-B71: shift_date({value.isoformat()}, {days}) must stop on the calendar's edge, {expected.isoformat()}; got {result!r}"


def test_fixture_guard_ordinary_shifts_are_plain_arithmetic():
    """Fixture guard (passes before and after W-B71): every expected value of ORDINARY_SHIFTS is what ``timedelta`` gives."""
    for param in ORDINARY_SHIFTS:
        value, days, expected = param.values
        assert value + timedelta(days=days) == expected, param.id


def test_fixture_guard_saturating_shifts_overflow_plain_arithmetic():
    """Fixture guard (passes before and after W-B71): every SATURATING_SHIFTS case is one where ``timedelta`` raises
    OverflowError — the 500 W-B71 names — and expects the calendar's edge in the shift's direction."""
    for param in SATURATING_SHIFTS:
        value, days, expected = param.values
        with pytest.raises(OverflowError):
            value + timedelta(days=days)
        assert expected == (date.max if days > 0 else date.min), param.id


# ============================================================================
# TESTS: day_before (MF-SEC8-2b)
# ============================================================================
#
# A row stored on date.min (0001-01-01: an older version, or a hand edit; N74 refuses new rows before 1900) has no day
# before it, and ``date.min - timedelta(days=1)`` raises OverflowError. ``day_before`` answers None there: no day
# before, so nothing was held then. It is read from the module when the test runs: on a module without it (HEAD
# b44bdd333) only these tests fail, with AttributeError, never the module's collection.


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        pytest.param(date(2025, 1, 2), date(2025, 1, 1), id="within_a_month"),
        pytest.param(date(2025, 1, 1), date(2024, 12, 31), id="across_a_year"),
        pytest.param(date(2024, 3, 1), date(2024, 2, 29), id="across_a_leap_day"),
        pytest.param(date(1, 1, 2), date.min, id="onto_date_min"),
    ],
)
def test_day_before_is_the_previous_calendar_day(day, expected):
    """Red on HEAD b44bdd333 (no ``day_before``: AttributeError). Any day after date.min: the calendar day before it,
    a ``date`` — date.min itself included, as the day before 0001-01-02."""
    result = datetime_utils.day_before(day)

    assert result == expected
    assert type(result) is date


def test_day_before_date_min_is_none():
    """Red on HEAD b44bdd333 (no ``day_before``: AttributeError). date.min has no day before it: None, never an
    OverflowError."""
    assert datetime_utils.day_before(date.min) is None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])


def _day(n: int) -> date:
    """Day ``n`` of the fixture calendar (``_day(0)`` = 2026-10-01)."""
    return date(2026, 10, 1) + timedelta(days=n)


# =============================================================================
# merged_spans (utils/day_spans.py) — the one place that joins day spans (data quality, asked FX windows, BRIM coverage)
# =============================================================================


def _days_of(spans) -> set[date]:
    return {first + timedelta(days=offset) for first, last in spans for offset in range((last - first).days + 1)}


def _runs_of(days: set[date]) -> list[tuple[date, date]]:
    """The maximal runs of consecutive days, by walking the sorted days: an oracle that shares nothing with the merge."""
    runs: list[tuple[date, date]] = []
    for day in sorted(days):
        if runs and day - runs[-1][1] == timedelta(days=1):
            runs[-1] = (runs[-1][0], day)
        else:
            runs.append((day, day))
    return runs


class TestMergedSpans:
    def _merge(self, spans, **kwargs):
        return merged_spans(spans, **kwargs)

    def test_touching_next_day_merges(self):
        assert self._merge([(_day(1), _day(3)), (_day(4), _day(6))]) == [(_day(1), _day(6))]

    def test_a_one_day_gap_does_not_merge(self):
        assert self._merge([(_day(1), _day(3)), (_day(5), _day(6))]) == [(_day(1), _day(3)), (_day(5), _day(6))]

    def test_overlap_merges(self):
        assert self._merge([(_day(1), _day(5)), (_day(3), _day(8))]) == [(_day(1), _day(8))]

    def test_a_span_inside_another_keeps_the_outer_end(self):
        assert self._merge([(_day(1), _day(10)), (_day(2), _day(3))]) == [(_day(1), _day(10))]

    def test_unsorted_input_and_one_day_spans(self):
        spans = [(_day(10), _day(12)), (_day(1), _day(3)), (_day(4), _day(5)), (_day(20), _day(21)), (_day(30), _day(30)), (_day(31), _day(31))]
        assert self._merge(spans) == [(_day(1), _day(5)), (_day(10), _day(12)), (_day(20), _day(21)), (_day(30), _day(31))]

    def test_empty_and_generator(self):
        assert self._merge([]) == []
        assert self._merge(span for span in [(_day(1), _day(2))]) == [(_day(1), _day(2))]

    def test_a_reversed_span_raises_by_default(self):
        with pytest.raises(ValueError):
            self._merge([(_day(1), _day(3)), (_day(5), _day(4))])

    def test_a_reversed_span_is_left_out_with_skip_reversed(self):
        assert self._merge([(_day(5), _day(4))], skip_reversed=True) == []
        assert self._merge([(_day(0), _day(2)), (_day(9), _day(3)), (_day(4), _day(6))], skip_reversed=True) == [(_day(0), _day(2)), (_day(4), _day(6))]

    def test_a_valid_input_gives_the_same_with_and_without_skip_reversed(self):
        spans = [(_day(7), _day(9)), (_day(1), _day(2)), (_day(3), _day(3))]
        assert self._merge(spans) == self._merge(spans, skip_reversed=True) == [(_day(1), _day(3)), (_day(7), _day(9))]

    def test_it_is_the_maximal_runs_of_the_days_covered(self):
        """Proof by oracle: the merge of any spans is exactly the maximal runs of consecutive days the spans cover —
        sorted, disjoint, never two touching, the same days — checked on 400 seeded random inputs."""
        rng = random.Random(14)
        for _ in range(400):
            spans = []
            for _ in range(rng.randint(0, 8)):
                first = rng.randint(0, 40)
                spans.append((_day(first), _day(first + rng.randint(0, 6))))
            merged = self._merge(spans)
            assert merged == _runs_of(_days_of(spans)), spans
            assert merged == self._merge(list(reversed(spans))), "the order of the input does not matter"
            assert merged == self._merge(merged), "merging again changes nothing"


# =============================================================================
# UtcDateTime — the timestamp column (db/utc_datetime.py, D-UTC)
# =============================================================================


class TestUtcDateTimeColumn:
    """Aware UTC in Python, the plain column's text in SQLite, a naive value refused: on a private in-memory SQLite."""

    @staticmethod
    def _table():
        from sqlalchemy import Column, Integer, MetaData, Table  # noqa: PLC0415

        from backend.app.db.utc_datetime import UtcDateTime  # noqa: PLC0415

        return Table("stamps", MetaData(), Column("id", Integer, primary_key=True), Column("at", UtcDateTime, nullable=True))

    def _engine(self):
        self.stamps = self._table()
        from sqlalchemy import create_engine  # noqa: PLC0415

        engine = create_engine("sqlite://")
        self.stamps.metadata.create_all(engine)
        return engine

    def test_the_stored_text_is_the_plain_columns_utc_clock_without_an_offset(self):
        """No migration: a row written by the plain ``DateTime`` column and one written here are the same text."""
        from sqlalchemy import Column, DateTime, Integer, MetaData, Table, insert, text  # noqa: PLC0415

        engine = self._engine()
        moment = datetime(2026, 11, 10, 8, 30, 15, 123456, tzinfo=UTC)
        plain = Table("plain", MetaData(), Column("id", Integer, primary_key=True), Column("at", DateTime))
        plain.metadata.create_all(engine)
        with engine.begin() as connection:
            connection.execute(insert(self.stamps).values(id=1, at=moment))
            connection.execute(insert(plain).values(id=1, at=moment.replace(tzinfo=None)))
            ours = connection.execute(text("SELECT at FROM stamps")).scalar_one()
            theirs = connection.execute(text("SELECT at FROM plain")).scalar_one()
        assert ours == theirs == "2026-11-10 08:30:15.123456"

    def test_it_reads_back_aware_utc_and_an_old_row_too(self):
        from sqlalchemy import insert, select, text  # noqa: PLC0415

        engine = self._engine()
        with engine.begin() as connection:
            connection.execute(insert(self.stamps).values(id=1, at=datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)))
            connection.execute(text("INSERT INTO stamps (id, at) VALUES (2, '2025-06-07 08:09:10.000000')"))
            connection.execute(insert(self.stamps).values(id=3, at=None))
            rows = dict(connection.execute(select(self.stamps.c.id, self.stamps.c.at)).all())
        assert rows[1] == datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC) and rows[1].tzinfo is not None
        assert rows[2] == datetime(2025, 6, 7, 8, 9, 10, tzinfo=UTC), "a row written before D-UTC reads back as the same UTC moment, aware"
        assert rows[3] is None

    def test_another_zone_is_stored_as_the_utc_clock(self):
        from sqlalchemy import insert, select, text  # noqa: PLC0415

        engine = self._engine()
        rome = timezone(timedelta(hours=1))
        with engine.begin() as connection:
            connection.execute(insert(self.stamps).values(id=1, at=datetime(2026, 11, 10, 9, 0, tzinfo=rome)))
            stored = connection.execute(text("SELECT at FROM stamps")).scalar_one()
            read = connection.execute(select(self.stamps.c.at)).scalar_one()
        assert stored.startswith("2026-11-10 08:00:00")
        assert read == datetime(2026, 11, 10, 8, 0, tzinfo=UTC)

    def test_a_naive_datetime_is_refused_on_write(self):
        from sqlalchemy import insert  # noqa: PLC0415
        from sqlalchemy.exc import StatementError  # noqa: PLC0415

        engine = self._engine()
        with pytest.raises(StatementError, match="refuses a naive datetime"), engine.begin() as connection:
            connection.execute(insert(self.stamps).values(id=1, at=datetime(2026, 1, 1)))

    def test_a_value_that_is_not_a_datetime_is_refused(self):
        from sqlalchemy import insert  # noqa: PLC0415
        from sqlalchemy.exc import StatementError  # noqa: PLC0415

        engine = self._engine()
        with pytest.raises(StatementError, match="stores a datetime"), engine.begin() as connection:
            connection.execute(insert(self.stamps).values(id=1, at="2026-01-01 00:00:00"))

    def test_every_timestamp_field_of_the_models_is_a_utc_datetime(self):
        """The guard: a new ``datetime`` field cannot go back to the plain column, which reads naive."""
        from sqlalchemy import DateTime  # noqa: PLC0415
        from sqlmodel import SQLModel  # noqa: PLC0415

        from backend.app.db import models  # noqa: F401, PLC0415
        from backend.app.db.utc_datetime import UtcDateTime  # noqa: PLC0415

        plain = [f"{table.name}.{column.name}" for table in SQLModel.metadata.tables.values() for column in table.columns if isinstance(column.type, DateTime) and not isinstance(column.type, UtcDateTime)]
        assert plain == [], f"these columns read naive datetimes: declare sa_type=UtcDateTime: {plain}"
