"""TJ-P0b, the two additions to the rule of a day with new money (``test_portfolio_twrr_new_money.py`` holds the rule).

1. A day that starts from a value of exactly 0 and brings money in returns V1 / (V1 - G) - 1, from the price paid to the
   close: the first day of the history, and the day an emptied account is filled again. The number does not depend on how
   the period is asked, and the card, the line (its first point too) and the risk page agree on it.
2. The day's costs that nothing explains join G: a FEE or a TAX without a link (a refund with its own sign), and the slip
   of an FX conversion, the sum of its two legs at the day's rate when both are of that day. A cost linked to a purchase or
   a deposit of the day is a cost of the new money: in G, whole. Linked to a sale, an income, a withdrawal or an operation
   of another day it stays out, but for the sale of what was bought that day. Without a net inflow nothing changes.
3. The risk page: when the period opens on such a day and an asset held that day has a quote of its own, the day is an
   observation, so the baseline is the day before it. Otherwise the baseline stays the first day, and what that day cost
   is chained into the first observation.
4. The history of an asset's lots: the first day still has no TWRR, the later days include its return.
5. The MWRR of a period that opens on such a day (C8) starts from what was paid, that day's close less its G, so the first
   day counts in it as in the TWRR; «—» when that is zero or less. The rule on plain numbers:
   ``test_financial_math/test_period_mwrr_from_zero.py``. The simple ROI does not move.

Invented numbers: V1, F and G are worked out in the comments, and each expected value is both the formula on them and its
literal. The books, their private SQLite files and the emptied caches are those of ``test_portfolio_twrr_new_money.py``.

Isolation: PURE. Runs in ``./dev.py test services portfolio-twrr-zero-start``.
"""

from __future__ import annotations

import math
from dataclasses import replace
from decimal import Decimal

import pytest

from backend.app.schemas.common import DateRangeModel, OpenDateRangeModel
from backend.app.schemas.portfolio.report import PortfolioReportQuery, PortfolioReportResponse
from backend.app.schemas.risk.results import RiskAnalyticResult
from backend.app.schemas.risk.scope import RiskAnalyticRequest, RiskQueryRequest
from backend.app.services.ai_export.components.payloads.portfolio_broker import build_performance_bucket_rows
from backend.app.services.ai_export.temporal.uniform import uniform_calendar_buckets
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.risk.base import RiskExecutionContext
from backend.app.services.risk.service import RiskService
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_financial_math import test_lots_history_purchase_gain as lots
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _climbing, _day, _deposit, _Row, _step_on, _Stored, _stored

# The fixtures of the books: the first two run around every test here too
_empty_caches, _no_holiday_build, contexts = books._empty_caches, books._no_holiday_build, books.contexts

D = Decimal
T = books.T
#: The day a period is asked from: not at all, long before the history, on its first day.
NO_START, BEFORE, FIRST_DAY = None, -30, 0


async def _report(stored: _Stored, start: int | None, last_day: int, broker: str | None = None) -> PortfolioReportResponse:
    date_range = OpenDateRangeModel(start=None if start is None else _day(start), end=_day(last_day))
    broker_ids = [stored.brokers[broker]] if broker else None
    return await PortfolioService(stored.db).get_report(stored.user_id, PortfolioReportQuery(broker_ids=broker_ids, date_range=date_range, target_currency="EUR", include_summary=True, include_history=True))


async def _risk(stored: _Stored, start: int, last_day: int, *codes: str, benchmark: str | None = None) -> dict[str, RiskAnalyticResult]:
    analytics = [RiskAnalyticRequest(instance_id=code, analytic_code=code, parameters={"comparison_asset_id": stored.assets[benchmark]} if code == "comparison" else {}) for code in codes]
    request = RiskQueryRequest(scope={"kind": "portfolio"}, date_range=DateRangeModel(start=_day(start), end=_day(last_day)), target_currency="EUR", mode="historical", analytics=analytics)
    return {item.analytic_code: item for item in (await RiskService(stored.db).execute(user_id=stored.user_id, request=request)).items}


def _return_of(v0: str, v1: str, inflow: str, gain: str) -> Decimal:
    """The rule by hand: from zero, the purchases alone; without a net inflow, the plain return; else split at them."""
    start, end, money, made = D(v0), D(v1), D(inflow), D(gain)
    if money <= 0:
        result = (end - money - start) / start
    elif start == 0:
        result = end / (end - made) - 1
    else:
        result = (end - money - made) / start * end / (end - made) - 1
    return result.quantize(books.SIX_PLACES)


async def _assert_day(stored: _Stored, day: int, starts: tuple[int | None, ...], v0: str, v1: str, twrr: Decimal) -> None:
    """The card and the line's point of ``day`` read ``twrr``, whichever day the period is asked from."""
    whole = await _report(stored, NO_START, day)
    before = _step_on(whole, day - 1).nav_value.amount if day else D("0")
    assert (before, _step_on(whole, day).nav_value.amount) == (D(v0), D(v1)), "precondition: the values around the day"
    read = {}
    for start in starts:
        report = await _report(stored, start, day)
        read[start] = (report.summary.twrr_percent, _step_on(report, day).twrr)
    assert read == dict.fromkeys(starts, (twrr, twrr))


# =============================================================================
# 1. THE NINE MEASURED CASES
# =============================================================================


def _convert(day: int, euros: str, dollars: str, *, arrives: int | None = None) -> tuple[_Row, _Row]:
    return (
        _Row(T.FX_CONVERSION, day, amount=f"-{euros}", name="euros out"),
        _Row(T.FX_CONVERSION, day if arrives is None else arrives, amount=dollars, currency="USD", pair="euros out"),
    )


def _fee(day: int, amount: str, **extra) -> _Row:
    return _Row(T.FEE, day, amount=amount, **extra)


#: The first day: 5 000 in, all or almost all invested at 100 in A, which closes at 98.
FALLS_AT_ONCE = {"A": {0: 98}}
FIRST_DAY_ALL_INVESTED = _Book([_deposit(0, "5000"), _buy(0, "A", "50", "5000")], FALLS_AT_ONCE)
FIRST_DAY_LINKED_FEE = _Book([_deposit(0, "5000"), _buy(0, "A", "49", "4900"), _fee(0, "-5", charge_of="purchase")], FALLS_AT_ONCE)
FIRST_DAY_FREE_FEE = _Book([_deposit(0, "5000"), _buy(0, "A", "49", "4900"), _fee(0, "-5")], FALLS_AT_ONCE)
EMPTIED_THEN_FILLED = _Book([_deposit(0, "1000"), _Row(T.WITHDRAWAL, 1, amount="-1000"), _deposit(3, "5000"), _buy(3, "A", "50", "5000")], {"A": {0: 100, 3: 98}})
#: 50 EUR, then 5 000 more, converted at a loss of 50: 9 900 USD are worth 4 950 at the day's rate of 2.
COSTLY_CONVERSION = _Book([*books.SMALL_THEN_LARGE, *_convert(1, "5000", "9900")], usd_per_eur="2")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "day", "v0", "v1", "inflow", "gain", "twrr"),
    [
        # 145 in cash + 49 * 98; G = 49 * 98 - 4 900 - 5
        pytest.param(books.FREE_FEE, 1, "50", "4947", "5000", "-103", "-0.020396", id="1-fee-not-linked"),
        pytest.param(_Book([*books.SMALL_THEN_LARGE, _fee(1, "-5")]), 1, "50", "5045", "5000", "-5", "-0.000990", id="2-fee-and-nothing-bought"),
        pytest.param(_Book([_deposit(0, "1000"), _deposit(1, "10000"), _fee(1, "-10")]), 1, "1000", "10990", "10000", "-10", "-0.000909", id="3-custody-fee-and-an-idle-deposit"),
        pytest.param(_Book([_deposit(0, "1000"), _fee(1, "-10")]), 1, "1000", "990", "0", "-10", "-0.010000", id="4-fee-without-a-deposit"),
        pytest.param(COSTLY_CONVERSION, 1, "50", "5000", "5000", "-50", "-0.009901", id="5-slip-of-a-conversion"),
        pytest.param(FIRST_DAY_ALL_INVESTED, 0, "0", "4900", "5000", "-100", "-0.020000", id="6-first-day"),
        pytest.param(FIRST_DAY_LINKED_FEE, 0, "0", "4897", "5000", "-103", "-0.020600", id="7-first-day-linked-fee"),
        pytest.param(FIRST_DAY_FREE_FEE, 0, "0", "4897", "5000", "-103", "-0.020600", id="8-first-day-fee-not-linked"),
        pytest.param(EMPTIED_THEN_FILLED, 3, "0", "4900", "5000", "-100", "-0.020000", id="9-emptied-then-filled"),
    ],
)
async def test_the_nine_measured_cases(tmp_path, book, day, v0, v1, inflow, gain, twrr):
    assert _return_of(v0, v1, inflow, gain) == D(twrr)
    async with _stored(tmp_path, book) as stored:
        await _assert_day(stored, day, (NO_START, BEFORE, FIRST_DAY), v0, v1, D(twrr))


@pytest.mark.asyncio
async def test_a_period_that_opens_on_the_day_the_account_is_filled_reads_the_same(tmp_path):
    """Case 9 asked from day 2, still empty, and from day 3 itself."""
    async with _stored(tmp_path, EMPTIED_THEN_FILLED) as stored:
        await _assert_day(stored, 3, (2, 3), "0", "4900", D("-0.020000"))


# =============================================================================
# 2. WHAT JOINS THE DAY'S GAIN, AND WHAT DOES NOT
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "day", "v0", "v1", "inflow", "gain", "twrr"),
    [
        pytest.param(_Book([*books.SMALL_THEN_LARGE, _buy(1, "A", "49", "4900"), _Row(T.TAX, 1, amount="-5")], books.A_FALLS), 1, "50", "4947", "5000", "-103", "-0.020396", id="tax-not-linked"),
        # -98 of the purchase, -5 linked to it, -10 linked to nothing
        pytest.param(_Book([*books.LINKED_FEE.rows, _Row(T.TAX, 1, amount="-10")], books.A_FALLS), 1, "50", "4937", "5000", "-113", "-0.022376", id="one-linked-one-not"),
        # Money given back is a gain of the day: 5 055 / 5 050 - 1
        pytest.param(_Book([*books.SMALL_THEN_LARGE, _fee(1, "5")]), 1, "50", "5055", "5000", "5", "0.000990", id="refund-of-a-fee"),
        pytest.param(replace(books.FREE_FEE, share="0.5"), 1, "25", "2473.5", "2500", "-51.5", "-0.020396", id="half-owned-fee"),
        pytest.param(replace(COSTLY_CONVERSION, share="0.5"), 1, "25", "2500", "2500", "-25", "-0.009901", id="half-owned-conversion"),
        # 10 100 USD are worth 5 050
        pytest.param(_Book([*books.SMALL_THEN_LARGE, *_convert(1, "5000", "10100")], usd_per_eur="2"), 1, "50", "5100", "5000", "50", "0.009901", id="conversion-that-gains"),
        # 99 A at 100 USD, now 98: 4 851 EUR for 4 950, after the 50 lost on the conversion
        pytest.param(_Book([*COSTLY_CONVERSION.rows, _buy(1, "A", "99", "9900", currency="USD")], books.A_FALLS, currencies={"A": "USD"}, usd_per_eur="2"), 1, "50", "4901", "5000", "-149", "-0.029505", id="converted-then-invested"),
        pytest.param(_Book([_deposit(0, "5000"), _fee(0, "-5")]), 0, "0", "4995", "5000", "-5", "-0.001000", id="first-day-a-fee-alone"),
        # Follows its operation, a sale of units held before: 5 sold at 102 and 5 kept, +2 % less 5 of fee on 1 000
        pytest.param(_Book([*books.INVESTED, _deposit(1, "5000"), _Row(T.SELL, 1, "-5", "510", "A", name="sale"), _fee(1, "-5", charge_of="sale")], books.A_RISES), 1, "1000", "6015", "5000", "0", "0.015000", id="fee-of-an-old-sale-stays-out"),
        # No money came in: 50 lost on 5 050
        pytest.param(_Book([_deposit(0, "5050"), *_convert(1, "5000", "9900")], usd_per_eur="2"), 1, "5050", "5000", "0", "-50", "-0.009901", id="conversion-without-an-inflow"),
    ],
)
async def test_the_costs_that_nothing_explains_join_the_gain(tmp_path, book, day, v0, v1, inflow, gain, twrr):
    assert _return_of(v0, v1, inflow, gain) == D(twrr)
    async with _stored(tmp_path, book) as stored:
        await _assert_day(stored, day, (NO_START, FIRST_DAY), v0, v1, D(twrr))


#: 50 EUR, then 5 000 more, with a fee of 5 linked to that deposit.
FEE_OF_THE_DEPOSIT = _Book([_deposit(0, "50"), _deposit(1, "5000", name="deposit"), _fee(1, "-5", name="fee", charge_of="deposit")])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "day", "v0", "v1", "inflow", "gain", "twrr"),
    [
        # As the fee without a link, case 2: not -10 % of the 50
        pytest.param(FEE_OF_THE_DEPOSIT, 1, "50", "5045", "5000", "-5", "-0.000990", id="deposit-of-the-day"),
        pytest.param(replace(FEE_OF_THE_DEPOSIT, share="0.5"), 1, "25", "2522.5", "2500", "-2.5", "-0.000990", id="deposit-of-the-day-half-owned"),
        pytest.param(_Book([_deposit(0, "5000", name="deposit"), _fee(0, "-5", charge_of="deposit")]), 0, "0", "4995", "5000", "-5", "-0.001000", id="deposit-of-the-first-day"),
        # From here on the cost stays out, whole on the value of the day before
        pytest.param(_Book([_deposit(0, "1000", name="deposit"), _deposit(1, "10000"), _fee(1, "-10", charge_of="deposit")]), 1, "1000", "10990", "10000", "0", "-0.010000", id="deposit-of-another-day"),
        pytest.param(_Book([_deposit(0, "1000"), _buy(0, "A", "5", "500"), _deposit(1, "5000"), _fee(1, "-5", charge_of="purchase")], {"A": {0: 100, 1: 100}}), 1, "1000", "5995", "5000", "0", "-0.005000", id="purchase-of-another-day"),
        pytest.param(_Book([_deposit(0, "1000"), _deposit(1, "5000"), _Row(T.WITHDRAWAL, 1, amount="-100", name="out"), _fee(1, "-10", charge_of="out")]), 1, "1000", "5890", "4900", "0", "-0.010000", id="withdrawal-of-the-day"),
        # 20 of interest less its tax of 5: income of the 1 000 that were there
        pytest.param(_Book([_deposit(0, "1000"), _deposit(1, "5000"), _Row(T.INTEREST, 1, amount="20", name="interest"), _Row(T.TAX, 1, amount="-5", charge_of="interest")]), 1, "1000", "6015", "5000", "0", "0.015000", id="interest-of-the-day"),
        # 500 in and 1 000 out: the deposit is there, but no net inflow
        pytest.param(_Book([_deposit(0, "2000"), _deposit(1, "500", name="deposit"), _Row(T.WITHDRAWAL, 1, amount="-1000"), _fee(1, "-10", charge_of="deposit")]), 1, "2000", "1490", "-500", "-10", "-0.005000", id="deposit-smaller-than-the-withdrawal"),
    ],
)
async def test_a_linked_cost_follows_its_operation(tmp_path, book, day, v0, v1, inflow, gain, twrr):
    """``id``: what the cost is linked to."""
    assert _return_of(v0, v1, inflow, gain) == D(twrr)
    async with _stored(tmp_path, book) as stored:
        await _assert_day(stored, day, (NO_START, FIRST_DAY), v0, v1, D(twrr))


@pytest.mark.asyncio
async def test_a_fee_stored_before_its_deposit_is_still_linked(tmp_path):
    """The link decides, not the order of the day's rows."""
    first, deposit, fee = FEE_OF_THE_DEPOSIT.rows
    async with _stored(tmp_path, _Book([first, fee, deposit])) as stored:
        assert stored.rows["fee"].id < stored.rows["deposit"].id, "precondition: the fee is stored first"
        await _assert_day(stored, 1, (NO_START, FIRST_DAY), "50", "5045", D("-0.000990"))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "navs", "gains"),
    [
        pytest.param(COSTLY_CONVERSION, ("5000", "5000"), ("-50", "0"), id="both-legs-that-day"),
        # The dollars arrive the day after: the money on its way counts at what left, and no day has the two legs to compare
        pytest.param(_Book([*books.SMALL_THEN_LARGE, *_convert(1, "5000", "9900", arrives=2)], usd_per_eur="2"), ("5050", "5000"), ("0", "0"), id="legs-on-two-days"),
        # No rate at all: the dollars have no value, and one leg alone is not a loss of 5 000
        pytest.param(_Book([*books.SMALL_THEN_LARGE, *_convert(1, "5000", "9900")]), ("50", "50"), ("0", "0"), id="one-leg-without-a-rate"),
    ],
)
async def test_a_conversion_slips_only_when_its_two_legs_meet(tmp_path, book, navs, gains):
    """``purchase_gain`` and value of days 1 and 2."""
    async with _stored(tmp_path, book) as stored:
        run = await PortfolioCalculationEngine(stored.db).calculate(user_id=stored.user_id, date_to=_day(2), target_currency="EUR")
        states = [run.daily_states.state_on(_day(day)) for day in (1, 2)]
        assert [state.nav_value for state in states] == [D(nav) for nav in navs], "precondition: the values of the two days"
        assert [state.purchase_gain for state in states] == [D(gain) for gain in gains]


@pytest.mark.asyncio
async def test_income_on_an_empty_account_is_not_new_money(tmp_path):
    """Emptied on day 1; on day 3 come 20 of interest and a refund of 5, but no deposit: there is no money to measure them
    on, and the day returns 0, not 25 / 20 - 1."""
    rows = [_deposit(0, "1000"), _Row(T.WITHDRAWAL, 1, amount="-1000"), _Row(T.INTEREST, 3, amount="20"), _fee(3, "5")]
    async with _stored(tmp_path, _Book(rows)) as stored:
        await _assert_day(stored, 3, (NO_START, FIRST_DAY, 2), "0", "25", D("0"))


# =============================================================================
# 3. THE CARD, THE LINE AND THE RISK PAGE
# =============================================================================

#: 98 on day 0, then one more each day: 108 on day 10.
FALLS_THEN_CLIMBS = _Book(FIRST_DAY_ALL_INVESTED.rows, {"A": _climbing(0, 10, 98)})
FILLED_AGAIN_THEN_CLIMBS = _Book(EMPTIED_THEN_FILLED.rows, {"A": {0: 100, 1: 101, 2: 102, **{day: 95 + day for day in range(3, 14)}}})


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "opens", "last_day", "starts"),
    [
        pytest.param(FALLS_THEN_CLIMBS, 0, 10, (BEFORE, FIRST_DAY), id="first-day-of-the-history"),
        pytest.param(FILLED_AGAIN_THEN_CLIMBS, 3, 13, (BEFORE, FIRST_DAY, 2, 3), id="emptied-then-filled"),
    ],
)
async def test_the_card_the_line_and_the_risk_page_agree(tmp_path, contexts, book, opens, last_day, starts):
    """5 000 become 4 900 on the day they come in and 50 * 108 = 5 400 ten days later: +8 % for the money paid in, not the
    +10.2 % from the first close."""
    async with _stored(tmp_path, book) as stored:
        for start in starts:
            report = await _report(stored, start, last_day)
            await _risk(stored, start, last_day, "drawdown_summary")
            assert (_step_on(report, opens).twrr, _step_on(report, last_day).twrr) == (D("-0.02"), D("0.08")), start
            assert report.summary.twrr_percent == D("0.08"), start
            assert math.prod(1 + value for value in contexts[-1].primary_returns) - 1 == pytest.approx(0.08, abs=1e-9), start


@pytest.mark.asyncio
async def test_a_period_that_opens_on_a_day_with_a_value_before_it_starts_from_zero_percent(tmp_path):
    """The purchase of the opening day is inside the opening value: from day 1 of case 1 (4 950) to day 10 (5 400)."""
    book = _Book(books.ALL_INVESTED.rows, {"A": {0: 100, **_climbing(1, 10, 97)}})
    async with _stored(tmp_path, book) as stored:
        report = await _report(stored, 1, 10)
        assert _step_on(report, 1).twrr == 0
        assert report.summary.twrr_percent == _step_on(report, 10).twrr == (D("5400") / D("4950") - 1).quantize(books.SIX_PLACES)


# =============================================================================
# 4. WHERE THE RISK PAGE STARTS FROM
# =============================================================================


async def _assert_opening(stored: _Stored, seen: list[RiskExecutionContext], start: int, last_day: int, baseline: int, days: list[int], first_return: float) -> None:
    results = await _risk(stored, start, last_day, "drawdown_summary")
    context = seen[-1]
    assert context.primary_baseline_date == _day(baseline)
    assert list(context.primary_return_dates) == [_day(day) for day in days]
    assert results["drawdown_summary"].metadata.n_observations == len(days)
    assert context.annualization_factor == pytest.approx(len(days) * 365 / (days[-1] - baseline))
    assert context.primary_returns[0] == pytest.approx(first_return, abs=1e-6)
    # Whatever the first day did, it is in the series: the risk page compounds to the card
    card = (await _report(stored, start, last_day)).summary.twrr_percent
    assert math.prod(1 + value for value in context.primary_returns) - 1 == pytest.approx(float(card), abs=1e-9)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "start", "last_day", "opens", "first_return"),
    [
        pytest.param(FALLS_THEN_CLIMBS, FIRST_DAY, 10, 0, -0.02, id="bought-above-the-close"),
        pytest.param(FALLS_THEN_CLIMBS, BEFORE, 10, 0, -0.02, id="asked-from-before-the-history"),
        # Bought at the close: a return of 0 is an observation all the same
        pytest.param(_Book([_deposit(0, "1000"), _buy(0, "A", "10", "1000")], {"A": _climbing(0, 10)}), FIRST_DAY, 10, 0, 0.0, id="bought-at-the-close"),
        # What was held that day decides, not what is held at the end
        pytest.param(
            _Book([_deposit(0, "1000"), _buy(0, "OLD", "10", "1000"), _Row(T.SELL, 5, "-10", "1050", "OLD"), _buy(6, "NEW", "10", "560", name="new")], {"OLD": _climbing(0, 5), "NEW": _climbing(6, 10, 50)}),
            FIRST_DAY,
            10,
            0,
            0.0,
            id="asset-sold-since",
        ),
        pytest.param(FILLED_AGAIN_THEN_CLIMBS, 3, 13, 3, -0.02, id="opens-on-the-day-it-is-filled-again"),
    ],
)
async def test_an_opening_day_quoted_for_what_was_held_is_an_observation(tmp_path, contexts, book, start, last_day, opens, first_return):
    async with _stored(tmp_path, book) as stored:
        await _assert_opening(stored, contexts, start, last_day, opens - 1, list(range(opens, last_day + 1)), first_return)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "start", "last_day", "baseline", "days", "first_return"),
    [
        # A is quoted on day 0 and bought on day 5: the day was in cash. Its fee, 10 of 1 000, is in the return of day 1
        pytest.param(_Book([_deposit(0, "1000"), _fee(0, "-10"), _buy(5, "A", "9", "945")], {"A": _climbing(0, 10)}), FIRST_DAY, 10, 0, range(1, 11), -0.01, id="in-cash"),
        # 9 A bought at 100 and first quoted on day 3, at 103; 90 in cash after the fee: (90 + 927) / 1 000 - 1
        pytest.param(_Book([_deposit(0, "1000"), _buy(0, "A", "9", "900"), _fee(0, "-10")], {"A": _climbing(3, 10)}), FIRST_DAY, 10, 0, range(3, 11), 0.017, id="bought-and-not-quoted"),
        # The same day B has a quote, and is bought on day 5: it was not held. A stands still like cash until its first quote,
        # so days 1 and 2 count on the quotes of B, and the fee, 10 of 2 000, is in the return of day 1
        pytest.param(
            _Book([_deposit(0, "2000"), _buy(0, "A", "10", "1000"), _fee(0, "-10"), _buy(5, "B", "10", "550", name="b")], {"A": _climbing(3, 10), "B": _climbing(0, 10, 50)}),
            FIRST_DAY,
            10,
            0,
            range(1, 11),
            -0.005,
            id="only-an-asset-bought-later-is-quoted",
        ),
        # Bought on Saturday, day 5, whose close is Friday's: no quote of its own. Then Monday, 9 * 107 + 90 for 1 000
        pytest.param(
            _Book([_deposit(5, "1000"), _buy(5, "A", "9", "900"), _fee(5, "-10")], {"A": {4: 100, 5: 100, 6: 100, **_climbing(7, 11)}}),
            BEFORE,
            11,
            5,
            range(7, 12),
            0.053,
            id="a-saturday-that-repeats-friday",
        ),
        # The portfolio had a value the day before: day 1 is where the period starts from, as always
        pytest.param(FALLS_THEN_CLIMBS, 1, 10, 1, range(2, 11), 100 / 99 - 1, id="a-period-that-opens-later"),
    ],
)
async def test_any_other_opening_day_is_the_baseline(tmp_path, contexts, book, start, last_day, baseline, days, first_return):
    """And its cost is not lost: it is in the first observation after it."""
    async with _stored(tmp_path, book) as stored:
        await _assert_opening(stored, contexts, start, last_day, baseline, list(days), first_return)


@pytest.mark.asyncio
async def test_the_comparison_pairs_the_opening_day_with_the_benchmark(tmp_path):
    """A and the benchmark are both quoted the day before too, so their common calendar has the opening day's return: 25
    pairs, as many as the portfolio's observations, not 24."""
    book = _Book([_deposit(0, "1000"), _buy(0, "A", "10", "1000")], {"A": {day: 100 + day % 3 for day in range(-1, 25)}, "BENCHMARK": {day: 200 + day % 4 for day in range(-1, 25)}})
    async with _stored(tmp_path, book) as stored:
        results = await _risk(stored, FIRST_DAY, 24, "historical_kpi", "comparison", benchmark="BENCHMARK")
        assert results["comparison"].output is not None, results["comparison"].error
        assert results["comparison"].output.observations == results["historical_kpi"].metadata.n_observations == 25


# =============================================================================
# 5. THE HISTORY OF AN ASSET'S LOTS
# =============================================================================


def _bought(tx_id: int, day: int, quantity: int, broker_id: int = lots.LONG_BROKER):
    return lots._tx(tx_id, T.BUY, day, str(quantity), str(-100 * quantity), broker_id)


def _sold(tx_id: int, day: int, quantity: int, broker_id: int = lots.LONG_BROKER):
    return lots._tx(tx_id, T.SELL, day, str(-quantity), str(100 * quantity), broker_id)


#: 10 sold short beside 50 bought, all at 100 and now at 98: -100 for the purchase, on 60 * 98 = 5 880 at stake.
BESIDE_A_SHORT = (D("5880") / D("5980") - 1).quantize(books.SIX_PLACES)


@pytest.mark.parametrize(
    ("rows", "marks", "twrr"),
    [
        # 98 for 100 paid, then 107.8: +7.8 % from the price paid, not +10 %
        pytest.param([_bought(1, 0, 50)], ["98", "98", "107.8"], [None, "-0.02", "0.078"], id="first-day"),
        # Nothing held on day 0: day 1 is not the first of the series, so it has a point
        pytest.param([_bought(1, 1, 50)], ["100", "98", "98"], [None, "-0.02", "-0.02"], id="bought-on-the-second-day"),
        pytest.param([_bought(1, 0, 10), _sold(2, 1, 10), _bought(3, 3, 50)], ["100", "100", "100", "98", "98"], [None, "0", "0", "-0.02", "-0.02"], id="sold-then-bought-again"),
        # 5 000 paid and 1 000 cashed: money came in
        pytest.param([_sold(1, 0, 10, lots.SHORT_BROKER), _bought(2, 0, 50)], ["98", "98"], [None, str(BESIDE_A_SHORT)], id="first-day-beside-a-short"),
        # 1 000 paid and 5 000 cashed: money went out, and the day returns 0
        pytest.param([_sold(1, 0, 50, lots.SHORT_BROKER), _bought(2, 0, 10)], ["98", "98"], [None, "0"], id="first-day-with-more-sold-short"),
    ],
)
def test_the_lots_history_counts_a_purchase_from_nothing(rows, marks, twrr):
    points = lots._history(rows, marks)
    first_day = 0 if rows[0].date == lots.D0 else 1
    assert [point.twrr for point in points][first_day:] == [None if value is None else D(value) for value in twrr][first_day:]


def test_the_lots_roi_of_the_first_day_does_not_move():
    """The ROI already read the first day from the price paid."""
    assert [point.roi for point in lots._history([_bought(1, 0, 50)], ["98", "98", "107.8"])] == [D("-0.02"), D("-0.02"), D("0.078")]


# =============================================================================
# 6. THE MWRR OF A PERIOD THAT OPENS FROM ZERO (C8)
# =============================================================================


def _returns(report: PortfolioReportResponse) -> tuple[Decimal | None, ...]:
    """The card: TWRR, MWRR a year, MWRR of the period, timing effect."""
    card = report.summary
    return card.twrr_percent, card.mwrr_annualized_percent, card.mwrr_cumulative_percent, card.timing_effect_percent


def _assert_line_ends_on_the_card(report: PortfolioReportResponse, last_day: int) -> None:
    last = report.mwrr_line[-1]
    assert (last.date, last.annualized, last.cumulative) == (_day(last_day), report.summary.mwrr_annualized_percent, report.summary.mwrr_cumulative_percent)


@pytest.mark.asyncio
async def test_the_first_day_counts_in_the_mwrr_as_in_the_twrr(tmp_path):
    """5 000 become 4 900 on the day they come in, and stay there for a year: with one deposit the two returns are the same
    and its timing has no effect, whatever day the period is asked from. The simple ROI stays as it was: from the first
    day itself it is measured on the opening close."""
    roi = {NO_START: D("-0.02"), -3650: D("-0.02"), FIRST_DAY: D("0")}
    async with _stored(tmp_path, FIRST_DAY_ALL_INVESTED) as stored:
        read = {}
        for start in roi:
            report = await _report(stored, start, 365)
            _assert_line_ends_on_the_card(report, 365)
            read[start] = (_returns(report), report.summary.simple_roi_percent)
        assert read == {start: ((D("-0.02"), D("-0.02"), D("-0.02"), D("0")), expected) for start, expected in roi.items()}


@pytest.mark.asyncio
async def test_later_deposits_are_weighed_beside_the_price_paid_on_the_first_day(tmp_path):
    """5 000 on day 0, 3 000 more in A at 100 on day 100, 2 000 left in cash on day 200; 80 A at 110 and 2 000 at the end. The
    MWRR is the rate at which the three sums, each from its own day, grow to those 10 800."""
    rows = [*FIRST_DAY_ALL_INVESTED.rows, _deposit(100, "3000"), _buy(100, "A", "30", "3000", name="more"), _deposit(200, "2000")]
    async with _stored(tmp_path, _Book(rows, {"A": {0: 98, 100: 100, 200: 105, 365: 110}})) as stored:
        for start in (NO_START, BEFORE, FIRST_DAY):
            report = await _report(stored, start, 365)
            assert report.summary.net_worth.amount == 10800, "precondition: the value at the end"
            _assert_line_ends_on_the_card(report, 365)
            growth = 1 + float(report.summary.mwrr_annualized_percent)
            grown = 5000 * growth + 3000 * growth ** (265 / 365) + 2000 * growth ** (165 / 365)
            assert grown == pytest.approx(10800, abs=0.01), start


@pytest.mark.asyncio
async def test_a_broker_filled_again_counts_that_day_in_the_mwrr(tmp_path):
    """Emptied on day 1 and filled on day 3, beside another broker that was never empty: the period of that broker opens on
    day 3 from zero."""
    rows = [*EMPTIED_THEN_FILLED.rows, _deposit(0, "7000", broker="other")]
    async with _stored(tmp_path, _Book(rows, EMPTIED_THEN_FILLED.closes)) as stored:
        report = await _report(stored, 3, 368, "main")
        assert report.summary.net_worth.amount == 4900, "precondition: that broker alone"
        assert _returns(report) == (D("-0.02"), D("-0.02"), D("-0.02"), D("0"))
        _assert_line_ends_on_the_card(report, 368)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "start", "last_day", "opening", "expected"),
    [
        # Day 1 made -100 on its purchase, but 50 EUR were there before: the period opens at the close, 4 950, as ever
        pytest.param(_Book(books.ALL_INVESTED.rows, {"A": {0: 100, 1: 98, 366: "107.9"}}), 1, 366, "4950", "0.1", id="inside-a-living-portfolio"),
        # 10 A arrive at a cost of 80 and close at 100: nothing was bought, so what they cost elsewhere is not a gain here
        pytest.param(_Book([_Row(T.ADJUSTMENT, 0, "10", asset="A", unit_cost="80")], {"A": {0: 100, 365: 110}}), NO_START, 365, "1000", "0.1", id="born-with-arrivals-in-kind"),
        pytest.param(_Book([_Row(T.ADJUSTMENT, 0, "10", asset="A", unit_cost="80")], {"A": {0: 100, 365: 110}}), FIRST_DAY, 365, "1000", "0.1", id="arrivals-in-kind-asked-from-that-day"),
    ],
)
async def test_the_periods_whose_mwrr_opens_at_the_close(tmp_path, book, start, last_day, opening, expected):
    async with _stored(tmp_path, book) as stored:
        report = await _report(stored, start, last_day)
        assert (report.history[0].nav_value.amount, report.summary.net_worth.amount) == (D(opening), D(opening) * (1 + D(expected))), "precondition: a year of +10 % from the opening close"
        assert _returns(report) == (D(expected), D(expected), D(expected), D("0"))
        _assert_line_ends_on_the_card(report, last_day)


@pytest.mark.asyncio
async def test_one_day_has_a_twrr_and_no_mwrr(tmp_path):
    """The purchase of the only day has a return, but no time went by to turn it into a rate."""
    async with _stored(tmp_path, FIRST_DAY_ALL_INVESTED) as stored:
        read = {start: _returns(await _report(stored, start, 0)) for start in (NO_START, BEFORE, FIRST_DAY)}
        assert read == dict.fromkeys(read, (D("-0.02"), None, None, None))


@pytest.mark.asyncio
@pytest.mark.parametrize("interest", ["1", "10"], ids=["below-zero", "exactly-zero"])
@pytest.mark.parametrize("later", [(), (_deposit(100, "100"),)], ids=["no-later-deposit", "a-later-deposit"])
async def test_a_gain_as_large_as_the_close_leaves_no_mwrr(tmp_path, interest, later):
    """10 A bought for 10 close at 100, and a fee of 20 linked to the interest of the day stays out of G = 90: the close less
    the gain is -9, or 0. Nothing was put to work at that price, so there is no rate, not even once more money comes in."""
    rows = [_deposit(0, "10"), _buy(0, "A", "10", "10"), _Row(T.INTEREST, 0, amount=interest, name="interest"), _fee(0, "-20", charge_of="interest"), *later]
    async with _stored(tmp_path, _Book(rows, {"A": {0: 10}})) as stored:
        for start in (NO_START, BEFORE, FIRST_DAY):
            report = await _report(stored, start, 365)
            assert report.history[0].nav_value.amount == 80 + D(interest), "precondition: the close of day 0"
            assert report.summary.twrr_percent is not None, start
            assert _returns(report)[1:] == (None, None, None), start
            _assert_line_ends_on_the_card(report, 365)


@pytest.mark.asyncio
async def test_the_ai_export_counts_the_first_day_as_the_card_does(tmp_path):
    """The rows of the performance component, built from the real report: 98 on an index of 100 after the first day, and the
    card's TWRR at the end."""
    async with _stored(tmp_path, FALLS_THEN_CLIMBS) as stored:
        report = await _report(stored, FIRST_DAY, 10)
        rows = build_performance_bucket_rows(report.history, uniform_calendar_buckets(_day(0), _day(10), 11), currency_code="EUR")
        assert (rows[0].return_from_first_ratio, rows[0].normalized_index_base_100) == (report.history[0].twrr, 98) == (D("-0.02"), 98)
        assert rows[-1].return_from_first_ratio == report.summary.twrr_percent == D("0.08")
