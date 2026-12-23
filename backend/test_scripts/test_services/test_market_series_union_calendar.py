"""The union calendar: every asset on the days somebody quotes, each from its own first price (TJ-B0).

Today's preparation (``prepare_asset_series_set_from_readings``) starts where the youngest asset starts. The union
calendar keeps the earlier days, and each asset says from which day it has a price in the target currency.

Pure: no database, no network. Every case works out today's answer and its preconditions before it calls the new API, which is
reached through the module, so that a missing function fails the case and not the import of the file.
"""

import random
import re
from dataclasses import FrozenInstanceError
from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityExclusionReason, DataQualityStatus
from backend.app.schemas.prices import FAPricePoint, FAPriceQueryResult
from backend.app.services import market_series
from backend.test_scripts.test_services.test_series_preparation import DenseReading, dense_asset, every_calendar_day, native_point, quotes, weekdays

START = date(2026, 3, 2)  # a Monday
END = date(2026, 3, 27)  # a Friday
RANGE = DateRangeModel(start=START, end=END)
BASELINE = date(2026, 3, 1)  # the day before the range
BEFORE = date(2026, 2, 27)  # the Friday before the range: a history that starts here is a full one
WEEKDAYS = tuple(weekdays(START, END))


def readings_of(results: list[FAPriceQueryResult]) -> list[DenseReading]:
    return [DenseReading(result) for result in results]


def today_mode(results: list[FAPriceQueryResult], *, requested_range: DateRangeModel = RANGE, market_holidays: frozenset[date] = frozenset()):
    return market_series.prepare_asset_series_set_from_readings(readings_of(results), requested_range=requested_range, target_currency="EUR", market_holidays=market_holidays)


def union_mode(results: list[FAPriceQueryResult], *, requested_range: DateRangeModel = RANGE, **options):
    return market_series.prepare_union_calendar_series(readings_of(results), requested_range=requested_range, target_currency="EUR", **options)


def by_id(union) -> dict:
    return {item.prepared.valuations.asset_id: item for item in union.series}


def valuation_days_of(series) -> list[date]:
    return [point.valuation_date for point in series.valuations.points]


def valuation_days(item) -> list[date]:
    return valuation_days_of(item.prepared)


def valuation_on(item, day: date):
    return next(point for point in item.prepared.valuations.points if point.valuation_date == day)


def return_on(item, day: date):
    return next(point for point in item.prepared.returns.points if point.date == day)


def old_asset(asset_id: int = 1, *, start: str = "100") -> FAPriceQueryResult:
    """Quoted every weekday since before the range: 100 on 27 February, one more each weekday."""
    return dense_asset(asset_id, quotes(weekdays(BEFORE, END), start=start))


def young_asset(asset_id: int, first: date, *, start: str = "20") -> FAPriceQueryResult:
    return dense_asset(asset_id, quotes(weekdays(first, END), start=start))


# =============================================================================
# The calendar and the first price day
# =============================================================================


def test_the_union_calendar_keeps_days_before_the_youngest_asset():
    young_day = date(2026, 3, 17)
    results = [old_asset(), young_asset(2, young_day)]
    today = today_mode(results)
    assert today.baseline_date == young_day, "precondition: today's mode starts with the youngest asset"
    assert set(today.warnings) == {"baseline_inside_requested_range", "short_history:2"}

    union = union_mode(results)

    assert union.requested_range == RANGE
    assert union.target_currency == "EUR"
    assert union.calendar == WEEKDAYS
    old, young = by_id(union)[1], by_id(union)[2]
    assert valuation_days(old) == [BASELINE, *WEEKDAYS]
    assert return_on(old, date(2026, 3, 3)).value == pytest.approx(102 / 101 - 1)
    assert valuation_days(young) == [day for day in WEEKDAYS if day >= young_day]
    assert [point.date for point in young.prepared.returns.points] == [day for day in WEEKDAYS if day > young_day]
    # Being young is not a defect of the data.
    assert union.warnings == ()
    assert union.data_quality.warnings == []
    assert union.data_quality.data_quality_status == DataQualityStatus.OK


def test_an_asset_reports_its_first_price_day():
    young_day, rate_day = date(2026, 3, 17), date(2026, 3, 10)
    since_february = dense_asset(4, quotes(weekdays(date(2026, 2, 20), END), start="60"), first=date(2026, 2, 20))
    late_rate = dense_asset(3, quotes(weekdays(BEFORE, END), start="80"), usd={rate_day: "0.90"})
    results = [old_asset(), young_asset(2, young_day), late_rate, since_february]
    assert min(point.date for point in since_february.prices) < BASELINE, "precondition: this history has points older than the window"
    assert next(point for point in late_rate.prices if point.date == START).currency == "USD", "precondition: quoted from the start, with no rate"

    union = union_mode(results)

    assert {asset_id: item.first_price_day for asset_id, item in by_id(union).items()} == {1: BASELINE, 2: young_day, 3: rate_day, 4: BASELINE}
    for item in union.series:
        assert valuation_days(item)[0] == item.first_price_day
    # The days without a rate are cut for the foreign asset alone, not for the others.
    assert union.calendar == WEEKDAYS
    assert valuation_days(by_id(union)[3]) == [day for day in WEEKDAYS if day >= rate_day]
    assert valuation_on(by_id(union)[3], rate_day).target_close == Decimal("87") * Decimal("0.90")


def test_a_rate_that_starts_on_a_day_nobody_quotes_starts_the_asset_off_the_calendar():
    saturday, monday = date(2026, 3, 7), date(2026, 3, 9)
    foreign = dense_asset(2, quotes(weekdays(BEFORE, END), start="80"), usd={saturday: "0.90"})  # 85 on Friday the 6th, 86 on Monday
    results = [old_asset(), foreign]
    assert today_mode(results).baseline_date == saturday, "precondition: the first converted point is on the Saturday"

    union = union_mode(results)

    assert union.calendar == WEEKDAYS
    item = by_id(union)[2]
    assert item.first_price_day == saturday
    assert valuation_days(item) == [saturday, *weekdays(monday, END)]
    assert valuation_on(item, saturday).is_price_carried_forward
    assert return_on(item, monday).previous_valuation_date == saturday
    assert return_on(item, monday).value == pytest.approx(86 / 85 - 1)


def test_a_quote_without_a_rate_makes_no_calendar_day():
    lone_day = date(2026, 3, 4)
    home = dense_asset(1, quotes([day for day in weekdays(BEFORE, END) if day != lone_day]))
    foreign = dense_asset(2, quotes(weekdays(BEFORE, END), start="80"), usd={date(2026, 3, 10): "0.90"})
    assert lone_day in DenseReading(foreign).observation_dates, "precondition: only the foreign asset is quoted that day"

    union = union_mode([home, foreign])

    assert union.calendar == tuple(day for day in WEEKDAYS if day != lone_day)


@pytest.mark.parametrize(
    ("first_hole", "last_hole"),
    [
        pytest.param(date(2026, 3, 11), date(2026, 3, 11), id="a-wednesday"),
        # Carried through the weekend: the hole holds the middle day of the window, where a search by halves looks first.
        pytest.param(date(2026, 3, 13), date(2026, 3, 15), id="a-friday-and-its-weekend"),
    ],
)
def test_a_day_without_a_converted_point_after_the_first_price_is_left_out_for_everybody(first_hole, last_hole):
    # In the hole the foreign asset is quoted in a currency without a rate: it has points, but none in EUR.
    dense = dense_asset(2, quotes(weekdays(BEFORE, END), start="80"), usd={BASELINE: "0.90"})
    holed = [FAPricePoint(date=point.date, close=point.close, currency="GBP", source_plugin_key="fixture") if first_hole <= point.date <= last_hole else point for point in dense.prices]
    foreign = FAPriceQueryResult(asset_id=2, prices=holed)
    full_days = [day for day in WEEKDAYS if day != first_hole]
    today = today_mode([old_asset(), foreign])
    assert (today.baseline_date, today.joint_return_dates) == (BASELINE, full_days), "precondition: today's mode leaves the day out"

    # A third asset that has not started yet does not leave days out.
    union = union_mode([old_asset(), foreign, young_asset(3, date(2026, 3, 17))])

    assert union.calendar == tuple(full_days)
    assert by_id(union)[2].first_price_day == BASELINE
    for asset_id in (1, 2):
        assert valuation_days(by_id(union)[asset_id]) == [BASELINE, *full_days]
    next_day = min(day for day in WEEKDAYS if day > last_hole)
    assert return_on(by_id(union)[1], next_day).previous_valuation_date == first_hole - timedelta(days=1)


# =============================================================================
# A price of zero (TJ-B6)
# =============================================================================

PRICED = {day: str(80 + index) for index, day in enumerate(weekdays(date(2026, 2, 19), date(2026, 4, 3)))}
ZEROS = {
    # The day before the range is a Sunday: Friday's price is carried into it
    "carried-into-the-range": ({BEFORE}, True),
    "carried-all-along-a-range-without-a-quote": ({date(2026, 2, 26), BEFORE}, True),
    "the-first-day": ({START}, True),
    "a-day-inside": ({date(2026, 3, 11)}, True),
    "the-last-day": ({END}, True),
    "all-along": (set(PRICED), True),
    # Followed by a price before the range starts, or after its end
    "before-the-range": ({date(2026, 2, 26)}, False),
    "after-the-range": ({date(2026, 3, 30)}, False),
}


def priced_but_on(days: set[date], close: str, position: str) -> dict[date, str]:
    """``PRICED`` with ``close`` on some days."""
    return {day: price for day, price in (PRICED | dict.fromkeys(days, close)).items() if day < START or "without-a-quote" not in position}


def two_preparations(results: list[FAPriceQueryResult]) -> dict[str, object]:
    """The joint calendar, from the dense series and from the readings."""
    return {"dense": market_series.prepare_asset_series_set(results, requested_range=RANGE, target_currency="EUR"), "readings": today_mode(results)}


RATES_OF = {"EUR": None, "USD": {date(2026, 2, 19): "0.9"}, "USD-without-a-rate": {}}


@pytest.mark.parametrize("close", ["0", "-5"])
@pytest.mark.parametrize("currency", RATES_OF)
@pytest.mark.parametrize("position", ZEROS)
def test_the_joint_calendar_leaves_out_an_asset_with_a_price_of_zero_on_a_day_read(position, currency, close):
    """In any currency, and before its rate is looked for: from a price that is not above zero no return can be computed. The
    others are prepared as if it had not been asked for. A zero that no day reads changes nothing."""
    days, read = ZEROS[position]
    bad = dense_asset(2, priced_but_on(days, close, position), usd=RATES_OF[currency], first=date(2026, 2, 19))
    clean = dense_asset(2, priced_but_on(set(), close, position), usd=RATES_OF[currency], first=date(2026, 2, 19))
    alone, untouched = two_preparations([old_asset()]), two_preparations([old_asset(), clean])

    for name, prepared in two_preparations([old_asset(), bad]).items():
        expected = alone[name] if read else untouched[name]
        reasons = {2: DataQualityExclusionReason.ZERO_PRICE} if read else {item.asset_id: item.reason for item in expected.data_quality.unusable_assets}
        assert {item.asset_id: item.reason for item in prepared.data_quality.unusable_assets} == reasons, name
        assert prepared.series == expected.series, name
        assert prepared.data_quality.unresolved_fx_pairs == expected.data_quality.unresolved_fx_pairs, name
        assert (prepared.fx_fingerprint, prepared.data_quality.incomplete_valuation_ranges, tuple(prepared.warnings)) == (expected.fx_fingerprint, expected.data_quality.incomplete_valuation_ranges, tuple(expected.warnings)), name


def apart_from_its_prices(union, bad: int) -> tuple:
    """What a preparation says of the calendar, of the other assets, and of the bad one's days."""
    series = by_id(union)
    item = series.pop(bad)
    days = (item.first_price_day, valuation_days(item), item.prepared.quote_dates, sorted(item.reference_closes))
    others = {asset_id: (other.prepared, dict(other.reference_closes), other.first_price_day, other.zero_price_days) for asset_id, other in series.items()}
    return union.calendar, union.calendar_id, union.data_quality.unusable_assets, union.data_quality.unresolved_fx_pairs, days, others


@pytest.mark.parametrize("close", ["0", "-5"])
@pytest.mark.parametrize("currency", ["EUR", "USD"])
@pytest.mark.parametrize("position", [name for name in ZEROS if name != "all-along"])
def test_the_union_calendar_goes_on_beyond_a_price_of_zero_and_names_its_days(position, currency, close):
    """Different from the joint calendar on purpose: the tracks are measured window by window, so an asset loses only the windows
    that hold the zero. Its days are what they are with any other price in its place."""
    days, _read = ZEROS[position]
    zero, priced = (union_mode([old_asset(), dense_asset(2, priced_but_on(days, value, position), usd=RATES_OF[currency], first=date(2026, 2, 19))]) for value in (close, "31.5"))

    assert apart_from_its_prices(zero, 2) == apart_from_its_prices(priced, 2)
    assert by_id(priced)[2].zero_price_days == ()
    # The Friday before the range is read on the day before it, the Sunday
    wanted = {"carried-into-the-range": (BASELINE,), "carried-all-along-a-range-without-a-quote": (BASELINE, *WEEKDAYS), "before-the-range": (), "after-the-range": ()}.get(position, tuple(sorted(days)))
    assert tuple(day for day in by_id(zero)[2].zero_price_days if day >= BASELINE) == wanted


@pytest.mark.parametrize("currency", ["EUR", "USD"])
def test_the_union_calendar_leaves_out_an_asset_whose_every_price_is_zero(currency):
    union, alone = union_mode([old_asset(), dense_asset(2, dict.fromkeys(PRICED, "0"), usd=RATES_OF[currency], first=date(2026, 2, 19))]), union_mode([old_asset()])

    assert {item.asset_id: item.reason for item in union.data_quality.unusable_assets} == {2: DataQualityExclusionReason.ZERO_PRICE}
    assert (union.series, union.calendar, union.data_quality.unresolved_fx_pairs) == (alone.series, alone.calendar, [])


@pytest.mark.parametrize(("friday", "is_a_quote"), [("50", True), ("0", False)], ids=["after-a-price", "after-another-zero"])
def test_a_zero_on_a_closed_day_is_a_quote_unless_it_repeats_the_day_before(friday, is_a_quote):
    """As for any close. The price that stands in for the zero is Friday's: looked at first, it would make every Saturday a repeat."""
    friday_day, saturday = date(2026, 3, 13), date(2026, 3, 14)
    union = union_mode([old_asset(), dense_asset(2, PRICED | {friday_day: friday, saturday: "0"}, first=date(2026, 2, 19))])

    item = by_id(union)[2]
    assert (saturday in item.prepared.quote_dates, saturday in union.calendar) == (is_a_quote, is_a_quote)
    assert [day in item.zero_price_days for day in (date(2026, 3, 12), friday_day, date(2026, 3, 16))] == [False, not is_a_quote, False]


@pytest.mark.parametrize("seed", range(40))
def test_random_zeros_change_only_the_prices_of_their_asset(seed):
    """Against the same rows with two cents in the place of each zero, on histories and rates that start on any day: the same days
    for the asset and the same everything for the others. The days named are those whose last close is a zero."""
    rng = random.Random(seed)
    rows = {day: str(Decimal(rng.randint(2_000, 9_000)) / 100) for day in every_calendar_day(date(2026, 2, 19), END) if rng.random() < rng.choice((0.4, 0.9))}
    first = rng.randrange(len(rows))
    zeros = sorted(rows)[first : first + rng.choice((1, 1, 2, 8))]
    usd = {day: str(Decimal(rng.randint(8_000, 9_900)) / 10_000) for day in rng.sample(every_calendar_day(date(2026, 2, 20), END), 3)} if rng.random() < 0.6 else None
    if usd:
        rows[min(usd)] = "50"  # the rate starts on a day with a price
        zeros = [day for day in zeros if day != min(usd)]
    foreign = random_full_history(rng, 1, "weekdays", foreign=True)
    reference_days = rng.sample(every_calendar_day(BASELINE, END), 6)
    zero, priced = (union_mode([foreign, dense_asset(2, rows | dict.fromkeys(zeros, value), usd=usd, first=date(2026, 2, 19))], reference_days=reference_days, market_holidays=HOLIDAYS) for value in ("0", "0.02"))

    if 2 not in by_id(priced):
        assert 2 not in by_id(zero)
        return
    assert apart_from_its_prices(zero, 2) == apart_from_its_prices(priced, 2)
    item = by_id(zero)[2]
    valued = {*valuation_days(item), *item.reference_closes}
    in_force = {day: max(row for row in rows if row <= day) for day in valued}
    assert valued & set(item.zero_price_days) == {day for day, row in in_force.items() if row in zeros}


# =============================================================================
# The identity of the calendar
# =============================================================================


def test_the_calendar_id_changes_with_its_days():
    first = [old_asset(1), old_asset(2, start="40")]
    other_prices = [young_asset(7, date(2026, 3, 17)), old_asset(5, start="350")]
    saturday = date(2026, 3, 14)
    one_day_more = [*first, dense_asset(3, {BEFORE: "10", saturday: "11"})]

    union = union_mode(first)

    assert re.fullmatch(r"[0-9a-f]{16}", union.calendar_id)
    assert union.calendar_id == market_series.calendar_fingerprint(union.calendar)
    for same_days in (union_mode(first[::-1]), union_mode(other_prices)):
        assert same_days.calendar == union.calendar
        assert same_days.calendar_id == union.calendar_id
    longer = union_mode(one_day_more)
    assert set(longer.calendar) - set(union.calendar) == {saturday}
    assert longer.calendar_id != union.calendar_id


def test_the_calendar_id_ignores_the_range_that_was_asked():
    friday, sunday = date(2026, 3, 20), date(2026, 3, 22)

    to_friday = union_mode([old_asset()], requested_range=DateRangeModel(start=START, end=friday))
    to_sunday = union_mode([old_asset()], requested_range=DateRangeModel(start=START, end=sunday))

    assert to_friday.calendar == to_sunday.calendar == tuple(weekdays(START, friday))
    assert to_friday.calendar_id == to_sunday.calendar_id


def test_the_calendar_fingerprint_tells_every_day_apart():
    variants = [WEEKDAYS, WEEKDAYS[1:], WEEKDAYS[:-1], WEEKDAYS[:5] + WEEKDAYS[6:], WEEKDAYS[:1], ()]

    fingerprints = [market_series.calendar_fingerprint(days) for days in variants]

    assert all(re.fullmatch(r"[0-9a-f]{16}", value) for value in fingerprints)
    assert len(set(fingerprints)) == len(variants)
    assert market_series.calendar_fingerprint(list(WEEKDAYS)) == fingerprints[0]


# =============================================================================
# Carried prices
# =============================================================================


@pytest.mark.parametrize("stored_repeat", [False, True], ids=["no-row", "stored-holiday-row"])
def test_a_closed_market_carries_the_last_price_with_a_zero_return(stored_repeat):
    closed, eve, after = date(2026, 3, 11), date(2026, 3, 10), date(2026, 3, 12)
    closes = quotes(weekdays(BEFORE, END), start="40")
    assert (closes[eve], closes[after]) == ("47", "49")
    if stored_repeat:
        closes[closed] = closes[eve]
    else:
        del closes[closed]

    union = union_mode([old_asset(), dense_asset(2, closes)], market_holidays=frozenset({closed}))

    assert closed in union.calendar, "the other market is open"
    item = by_id(union)[2]
    point = valuation_on(item, closed)
    assert (point.is_price_carried_forward, point.effective_price_date, point.target_close) == (True, eve, Decimal("47"))
    assert return_on(item, closed).value == 0.0
    assert return_on(item, after).value == pytest.approx(49 / 47 - 1)


@pytest.mark.parametrize(
    ("other", "stale_points"),
    [
        # Quoted on 27 February and 16 March: stale from the 9th to the 13th, and from the 24th to the 27th.
        pytest.param(dense_asset(2, {BEFORE: "50", date(2026, 3, 16): "55"}), 9, id="full-history"),
        # One quote on the 10th: stale from the 18th.
        pytest.param(dense_asset(2, {date(2026, 3, 10): "50"}), 8, id="young"),
        # Its first converted day, the 10th, already carries an old price: a reference, not counted. Stale from the 11th.
        pytest.param(dense_asset(2, {BEFORE: "50"}, usd={date(2026, 3, 10): "0.90"}), 13, id="late-rate"),
    ],
)
def test_a_stale_carry_is_counted_as_today(other, stale_points):
    results = [old_asset(), other]
    today = today_mode(results).data_quality
    assert (today.carried_forward_price_points, today.carried_forward_price_asset_ids) == (stale_points, [2]), "precondition: today's mode counts them"

    quality = union_mode(results).data_quality

    assert (quality.carried_forward_price_points, quality.carried_forward_price_asset_ids) == (stale_points, [2])
    assert (quality.carried_forward_fx_points, quality.carried_forward_fx_pairs) == (today.carried_forward_fx_points, today.carried_forward_fx_pairs)


# =============================================================================
# With full histories: today's mode, exactly
# =============================================================================

HOLIDAYS = frozenset({date(2026, 3, 13), date(2026, 3, 18)})  # a Friday and a Wednesday
WINDOWS = [
    pytest.param(RANGE, id="four-weeks"),
    pytest.param(DateRangeModel(start=date(2026, 3, 14), end=date(2026, 3, 15)), id="a-weekend"),
    pytest.param(DateRangeModel(start=date(2026, 3, 18), end=date(2026, 3, 18)), id="a-holiday"),
]


def random_full_history(rng: random.Random, asset_id: int, kind: str, *, foreign: bool) -> FAPriceQueryResult:
    """An asset quoted since before the range: on weekdays, on every day with the closed days stored as repeats, on every day
    with a move, or now and then. A foreign one has a rate since February that steps on random days, weekends included."""
    days = every_calendar_day(BEFORE, END)
    cents = rng.randint(2_000, 20_000)
    closes: dict[date, str] = {}
    for day in days:
        closed = day.weekday() >= 5 or day in HOLIDAYS
        if day != BEFORE and ((kind == "weekdays" and closed) or (kind == "sparse" and rng.random() < 0.6)):
            continue
        if not (kind == "stored-repeats" and closed):
            cents += rng.choice([-1, 1]) * rng.randint(1, 90)
        closes[day] = str(Decimal(cents) / 100)
    if not foreign:
        return dense_asset(asset_id, closes)
    steps = [date(2026, 2, 20), *rng.sample(days[3:], 6)]
    return dense_asset(asset_id, closes, usd={day: str(Decimal(rng.randint(8_000, 9_900)) / 10_000) for day in steps})


@pytest.mark.parametrize("window", WINDOWS)
@pytest.mark.parametrize("seed", range(8))
def test_full_histories_give_exactly_the_series_of_today(seed, window):
    rng = random.Random(seed)
    results = [
        random_full_history(rng, 1, "stored-repeats", foreign=False),
        random_full_history(rng, 2, "stored-repeats", foreign=True),
        *(random_full_history(rng, asset_id, rng.choice(["weekdays", "every-day", "sparse"]), foreign=rng.random() < 0.5) for asset_id in range(3, 3 + rng.randint(1, 3))),
    ]
    rng.shuffle(results)
    baseline = window.start - timedelta(days=1)
    today = today_mode(results, requested_range=window, market_holidays=HOLIDAYS)
    assert today.baseline_date == baseline, "precondition: every asset has a price before the range"
    assert today.data_quality.incomplete_valuation_ranges == []
    today_series = {item.valuations.asset_id: item for item in today.series}
    closed = {day for day in every_calendar_day(window.start, window.end) if day.weekday() >= 5 or day in HOLIDAYS}
    assert closed.isdisjoint(today_series[1].quote_dates), "precondition: the stored repeats are read as carries"

    union = union_mode(results, requested_range=window, market_holidays=HOLIDAYS)

    assert union.calendar == tuple(today.joint_return_dates)
    series = by_id(union)
    assert set(series) == set(today_series)
    for asset_id, item in series.items():
        assert item.first_price_day == baseline
        assert item.prepared.valuations == today_series[asset_id].valuations, asset_id
        assert item.prepared.returns == today_series[asset_id].returns, asset_id
    assert union.data_quality == today.data_quality
    assert union.fx_fingerprint == today.fx_fingerprint
    assert union.warnings == tuple(today.warnings)


# =============================================================================
# Reference days
# =============================================================================


def test_a_reference_day_is_valued_without_entering_the_calendar():
    saturday, sunday, young_day = date(2026, 3, 14), date(2026, 3, 15), date(2026, 3, 17)
    # 100 on 27 February, 110 on Friday the 13th; the rate steps on Saturday the 14th.
    foreign = dense_asset(1, quotes(weekdays(BEFORE, END)), usd={BASELINE: "0.90", saturday: "0.95"})
    results = [foreign, young_asset(2, young_day)]
    reference_days = (saturday, BASELINE, young_day, sunday, END)

    plain = union_mode(results)
    union = union_mode(results, reference_days=reference_days)

    old, young = by_id(union)[1], by_id(union)[2]
    # The 17th closes at 112 and the 27th at 120.
    assert dict(old.reference_closes) == {BASELINE: Decimal("90"), saturday: Decimal("104.5"), sunday: Decimal("104.5"), young_day: Decimal("106.4"), END: Decimal("114")}
    # No key before the asset's first price.
    assert dict(young.reference_closes) == {young_day: Decimal("20"), END: Decimal("28")}
    # Asking for them changes nothing else.
    assert union.calendar == plain.calendar == WEEKDAYS
    assert union.calendar_id == plain.calendar_id
    assert [item.prepared for item in union.series] == [item.prepared for item in plain.series]
    assert union.data_quality == plain.data_quality
    assert union.fx_fingerprint == plain.fx_fingerprint
    assert [dict(item.reference_closes) for item in plain.series] == [{}, {}]


def test_a_reference_day_before_the_rate_starts_has_no_value():
    rate_day = date(2026, 3, 10)
    foreign = dense_asset(1, quotes(weekdays(BEFORE, END)), usd={rate_day: "0.90"})  # 107 on the 10th

    union = union_mode([foreign], reference_days=(START, rate_day))

    assert dict(by_id(union)[1].reference_closes) == {rate_day: Decimal("96.3")}


@pytest.mark.parametrize("outside", [BASELINE - timedelta(days=1), END + timedelta(days=1)], ids=["before", "after"])
def test_a_reference_day_outside_the_days_read_is_refused(outside):
    with pytest.raises(ValueError):
        union_mode([old_asset()], reference_days=(START, outside))


# =============================================================================
# Assets that cannot be used, and the edges of the input
# =============================================================================


def test_an_unusable_asset_is_reported_and_adds_no_day():
    no_price = FAPriceQueryResult(asset_id=3, prices=[])
    no_rate = dense_asset(4, quotes(every_calendar_day(BEFORE, END), start="80"), usd={})
    results = [no_rate, old_asset(), no_price]
    today = today_mode(results)
    assert {item.asset_id: item.reason for item in today.data_quality.unusable_assets} == {3: DataQualityExclusionReason.MISSING_PRICE, 4: DataQualityExclusionReason.MISSING_FX}

    union = union_mode(results)

    assert union.data_quality.unusable_assets == today.data_quality.unusable_assets
    assert set(by_id(union)) == {1}
    assert union.calendar == WEEKDAYS

    alone = union_mode([no_rate, no_price])
    assert (alone.calendar, alone.series) == ((), ())
    assert alone.data_quality.unusable_assets == today.data_quality.unusable_assets


def test_no_readings_give_an_empty_calendar():
    today = today_mode([])

    union = union_mode([])

    assert (union.calendar, union.series, union.warnings) == ((), (), ())
    assert union.calendar_id == market_series.calendar_fingerprint(())
    assert union.data_quality == today.data_quality
    assert union.fx_fingerprint == today.fx_fingerprint


def test_an_asset_asked_twice_is_refused():
    with pytest.raises(ValueError):
        union_mode([old_asset(1), old_asset(1, start="40")])


def test_the_result_cannot_be_changed():
    point = FAPriceQueryResult(asset_id=1, prices=[native_point(day, "10") for day in every_calendar_day(BASELINE, END)])

    union = union_mode([point])

    with pytest.raises(FrozenInstanceError):
        union.calendar = ()
    with pytest.raises(FrozenInstanceError):
        union.series[0].first_price_day = END


# =============================================================================
# Some assets of a set, from the beginning of the range (TJ-B5)
# =============================================================================


def read_up_to(results: list[FAPriceQueryResult], last: date) -> list[DenseReading]:
    """The readings of the days up to ``last``: what a second, shorter reading of the prices gives."""
    return readings_of([result.model_copy(update={"prices": [point for point in result.prices if point.date <= last]}) for result in results])


def from_the_beginning(results: list[FAPriceQueryResult], asset_ids: set[int], *, market_holidays: frozenset[date] = frozenset()):
    """The set on its joint calendar, and some of its assets prolonged on the days before it, by asset, with their report."""
    joint = today_mode(results, market_holidays=market_holidays)
    before = market_series.days_before_the_joint_calendar(joint)
    extended, quality = market_series.series_from_the_beginning(joint, read_up_to([result for result in results if result.asset_id in asset_ids], before.end), market_holidays=market_holidays)
    return joint, extended, quality


@pytest.mark.parametrize("seed", range(12))
def test_a_benchmark_from_the_beginning_is_the_one_of_the_union_calendar(seed):
    """Two benchmarks of a set whose youngest asset starts inside the range: the readings of the two alone, and only of the days
    before the joint calendar, give what the readings of the whole set give on the union calendar."""
    rng = random.Random(seed)
    young_day = rng.choice(WEEKDAYS[1:-1])
    benchmarks = [random_full_history(rng, 1, rng.choice(["weekdays", "stored-repeats", "sparse"]), foreign=False), random_full_history(rng, 2, rng.choice(["weekdays", "sparse"]), foreign=True)]
    others = [random_full_history(rng, 3, "every-day", foreign=False), random_full_history(rng, 4, rng.choice(["weekdays", "stored-repeats"]), foreign=True), young_asset(5, young_day)]
    results = [*benchmarks, *others]
    rng.shuffle(results)
    whole = union_mode(results, market_holidays=HOLIDAYS)

    joint, extended, _ = from_the_beginning(results, {1, 2}, market_holidays=HOLIDAYS)

    assert market_series.starts_inside_the_range(joint) and joint.baseline_date == young_day, "precondition: the joint calendar is late"
    assert set(extended) == {1, 2}
    for asset_id, series in extended.items():
        assert series.valuations == by_id(whole)[asset_id].prepared.valuations
        assert series.returns == by_id(whole)[asset_id].prepared.returns


@pytest.mark.parametrize("rate_day", [date(2026, 3, 11), date(2026, 3, 14)], ids=["on-a-weekday", "on-a-saturday"])
def test_a_rate_that_starts_late_delays_its_asset_and_not_the_benchmark(rate_day):
    """Asset 2 is quoted in dollars since before the range and its rate starts inside it. Until then its quotes make no day for the
    others: it alone trades on Sunday the 8th. The day the rate starts, on which the set begins, is valued whoever trades on it."""
    dollars = {**quotes(weekdays(BEFORE, END), start="80"), date(2026, 3, 8): "81.5"}
    results = [old_asset(1), dense_asset(2, dollars, usd={rate_day: "0.91"})]
    whole = union_mode(results)

    joint, extended, _ = from_the_beginning(results, {1})

    assert joint.baseline_date == rate_day, "precondition"
    assert date(2026, 3, 8) not in whole.calendar
    assert set(valuation_days_of(extended[1])) == {BASELINE, *whole.calendar, rate_day}
    assert [point for point in extended[1].valuations.points if point.valuation_date in {BASELINE, *whole.calendar}] == by_id(whole)[1].prepared.valuations.points


def test_from_the_joint_calendar_on_the_series_is_the_one_of_the_set():
    """Asset 3 is quoted on Saturdays too, and asset 2, the youngest, starts on Tuesday the 17th."""
    young_day, saturdays = date(2026, 3, 17), {date(2026, 3, 7): "71", date(2026, 3, 21): "72"}
    results = [old_asset(1), young_asset(2, young_day), dense_asset(3, {**quotes(weekdays(BEFORE, END), start="70"), **saturdays})]

    joint, extended, quality = from_the_beginning(results, {1})

    of_the_set = next(item for item in joint.series if item.returns.asset_id == 1)
    days = valuation_days_of(extended[1])
    assert days == [BASELINE, *sorted({*WEEKDAYS, *saturdays})], "every day somebody is quoted, once"
    assert extended[1].valuations.points[days.index(young_day) :] == of_the_set.valuations.points
    assert extended[1].returns.points[days.index(young_day) :] == of_the_set.returns.points
    assert [point.previous_valuation_date for point in extended[1].returns.points] == days[:-1]
    assert extended[1].quote_dates == of_the_set.quote_dates
    assert quality.data_quality_status == DataQualityStatus.OK


def test_without_a_common_day_the_benchmark_has_the_whole_range():
    """Asset 3 is first quoted on the 26th, where asset 2 has no price, and nobody trades on the last day: the set has no series,
    the benchmark has its own."""
    last = date(2026, 3, 26)
    holed = dense_asset(2, quotes(weekdays(BEFORE, last)))
    holed = holed.model_copy(update={"prices": [point for point in holed.prices if point.date != last]})
    results = [dense_asset(1, quotes(weekdays(BEFORE, last))), holed, dense_asset(3, {last: "20"})]

    joint, extended, quality = from_the_beginning(results, {1})

    assert (joint.baseline_date, joint.joint_valuation_dates) == (None, []), "precondition"
    assert market_series.starts_inside_the_range(joint)
    assert market_series.days_before_the_joint_calendar(joint) == RANGE
    assert valuation_days_of(extended[1]) == [BASELINE, *weekdays(START, last)]
    assert [point.date for point in extended[1].returns.points] == weekdays(START, last)
    assert quality.data_quality_status == DataQualityStatus.OK


@pytest.mark.parametrize(
    ("results", "expected"),
    [([old_asset(1), old_asset(2)], False), ([], False), ([old_asset(1), young_asset(2, START)], True), ([old_asset(1), young_asset(2, END)], True)],
    ids=["full-histories", "nobody", "from-the-first-day", "from-the-last-day"],
)
def test_the_joint_calendar_starts_inside_the_range_only_without_a_day_before_it(results, expected):
    assert market_series.starts_inside_the_range(today_mode(results)) is expected


def test_the_report_of_the_added_days_speaks_of_them_alone():
    """The benchmark is quoted on 27 February, 19 and 26 March, the youngest starts on the 17th: a price is old after a week. The
    days from the 9th to the 17th are of the first part, the 18th of the set."""
    results = [dense_asset(1, {BEFORE: "100", date(2026, 3, 19): "101", date(2026, 3, 26): "102"}), young_asset(2, date(2026, 3, 17)), old_asset(3)]

    joint, _, quality = from_the_beginning(results, {1})

    assert (joint.data_quality.carried_forward_price_points, quality.carried_forward_price_points) == (1, 7)
    assert quality.carried_forward_price_asset_ids == [1]


def test_the_days_an_absent_asset_is_quoted_join_the_calendar():
    """The Saturday and the holiday on which somebody not read trades: the asset read is valued at its last close, and an asset not
    started yet is not valued."""
    closed, saturday = date(2026, 3, 4), date(2026, 3, 7)
    results = [dense_asset(1, quotes([day for day in weekdays(BEFORE, END) if day != closed])), young_asset(2, date(2026, 3, 10))]
    plain = union_mode(results)
    assert not {closed, saturday} & set(plain.calendar), "precondition"

    union = union_mode(results, quoted_days=frozenset({closed, saturday}))

    assert set(union.calendar) == {*plain.calendar, closed, saturday}
    assert valuation_days(by_id(union)[1]) == [BASELINE, *union.calendar]
    assert [float(return_on(by_id(union)[1], day).value) for day in (closed, saturday)] == [0.0, 0.0]
    assert by_id(union)[2].prepared.valuations == by_id(plain)[2].prepared.valuations
    assert union_mode(results, quoted_days=frozenset(plain.calendar)) == plain, "a day somebody read is quoted on is no news"
