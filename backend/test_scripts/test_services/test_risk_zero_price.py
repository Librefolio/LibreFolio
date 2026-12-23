"""A held asset with a price of zero, through every surface of the risk page (TJ-B6).

THE RULE. No return can be computed from a price that is not above zero. An asset with one on a day a measure reads, the day
before the range included, takes no part in the measures on single assets, and each of them says so with the reason
``zero_price``. The request answers. The portfolio's own series is measured on what was held, that asset included, on the days it
was quoted, whatever left it out of the others. The tracks are measured window by window: an asset, or a benchmark, loses only the
windows that hold its zero, and is left out when it has no other price.

THE BOOK. Day 0 is Monday 6 January 2025 and the period is days 0–175, both Mondays. «main» holds GOOD, OTHER and BAD, «other» holds
THIRD, all bought on day -150; YARD is the benchmark. Everything is quoted on weekdays and ends the period with a healthy value:
the cases put zeros in BAD.

Invented numbers. Isolation: PURE — a private SQLite file per test, no lane database, no server; the simulation's worker process ended by the test
that starts it.
Runs in ``./dev.py test services risk-zero-price``.
"""

from __future__ import annotations

import math
from collections.abc import AsyncIterator, Callable, Iterable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import update

from backend.app.db.models import FxRate, PriceHistory
from backend.app.schemas.prices import FAPriceQueryItem
from backend.app.schemas.risk.results import RiskAnalyticResult
from backend.app.schemas.risk.scope import RiskEligibilityRequest, RiskQueryRequest
from backend.app.schemas.signals.vocabulary import SignalStatus
from backend.app.services.assets.price_query import PriceQueryOperations
from backend.app.services.risk import eligibility
from backend.app.services.risk import service as service_module
from backend.app.services.risk.service import RiskService
from backend.test_scripts.test_services import test_risk_sliced_portfolio as sliced_books
from backend.test_scripts.test_services import test_risk_trajectory_service as service_books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _day, _deposit, _Row, _Stored, _stored
from backend.test_scripts.test_services.test_risk_trajectory_service import COMPARED, NOT_THE_CLOCK, OK, PARTIAL, RATES, UNAVAILABLE, answered, assert_is_today, assert_same_days

no_market_holidays, own_books = service_books.no_market_holidays, service_books.own_books
simulator = sliced_books.optimiser  # for the tests that ask for the simulation: its worker process ends with them

FIRST_CLOSE, LAST_DAY, SATURDAY = -200, 175, 82
ZERO_PRICE = "zero_price"


def closes(base: float, swing: float, pace: float) -> dict[int, str]:
    return {day: f"{base + swing * math.sin(day * pace) + day / 40:.3f}" for day in range(FIRST_CLOSE, LAST_DAY + 6) if day % 7 < 5}


CLOSES = {"GOOD": closes(100, 4, 0.7), "OTHER": closes(50, 2, 1.1), "BAD": closes(20, 1, 0.9), "THIRD": closes(30, 1.5, 0.3), "YARD": closes(80, 3, 0.5)}
BOUGHT = {"GOOD": 10_000, "OTHER": 5_000, "BAD": 2_000, "THIRD": 3_000}  # a hundred of each
CASH = 20_000
ROWS = [
    _deposit(-150, "35000"),
    *(_buy(-150, name, "100", str(BOUGHT[name]), name=name) for name in ("GOOD", "OTHER", "BAD")),
    _deposit(-150, "5000", broker="other"),
    _buy(-150, "THIRD", "100", "3000", name="THIRD", broker="other"),
]
HELD = ("GOOD", "OTHER", "BAD", "THIRD")
ON_MAIN = ("GOOD", "OTHER", "BAD")

#: The days on which BAD closes at zero. Day -3 is the Friday before the period, carried into it over the weekend.
ZEROS: dict[str, Callable[[int], bool]] = {
    "carried-into-the-period": lambda day: day == -3,
    "one-day-inside": lambda day: day == 86,
    "from-a-day-to-the-end": lambda day: day >= 91,
    "the-last-day": lambda day: day >= LAST_DAY,
    "all-along": lambda day: True,
}
CURRENCIES = ("EUR", "USD")


def in_euro_and_some_in_dollars(positions: Iterable[str], *in_dollars: str) -> list[tuple[str, str]]:
    """Each position with BAD quoted in euro, and some with a rate as well: the two currencies part in the preparation, whose own
    tests cross them all."""
    return [(position, "EUR") for position in positions] + [(position, "USD") for position in in_dollars]


CASES = in_euro_and_some_in_dollars(ZEROS, "one-day-inside", "the-last-day")


def bad_at(value: str, days: Callable[[int], bool], base: Mapping[str, Mapping[int, str]] = CLOSES) -> dict[str, Mapping[int, str]]:
    return {**base, "BAD": {day: value if days(day) else close for day, close in base["BAD"].items()}}


def only_on_mondays(prices: Mapping[str, Mapping[int, str]], *names: str) -> dict[str, Mapping[int, str]]:
    return {name: {day: close for day, close in series.items() if name not in names or day % 7 == 0} for name, series in prices.items()}


@asynccontextmanager
async def stored(folder: Path, prices: Mapping[str, Mapping[int, str]], currency: str = "EUR", rows: list[_Row] = ROWS) -> AsyncIterator[_Stored]:
    """The book on a file of its own; BAD quoted in ``currency``, which has the same rate on every weekday."""
    folder.mkdir(exist_ok=True)
    service_books.empty_the_caches()
    async with _stored(folder, _Book(rows, prices, currencies={"BAD": currency})) as book:
        if currency != "EUR":
            book.db.add_all(FxRate(date=_day(day), base="EUR", quote=currency, rate=Decimal("1.1"), source="TEST") for day in CLOSES["GOOD"])
            await book.db.commit()
        yield book


async def ask(book: _Stored, scope: dict[str, object], analytics: dict[str, dict[str, object]], *, mode: str = "historical") -> dict[str, RiskAnalyticResult]:
    request = {
        "scope": scope,
        "date_range": {"start": _day(0), "end": _day(LAST_DAY)},
        "target_currency": "EUR",
        "mode": mode,
        "analytics": [{"instance_id": code, "analytic_code": code, "parameters": parameters} for code, parameters in analytics.items()],
    }
    if mode == "current_composition":
        request["composition_policy"] = "current_buy_and_hold"
    response = await RiskService(book.db).execute(user_id=book.user_id, request=RiskQueryRequest.model_validate(request))
    return {item.analytic_code: item for item in response.items}


def said_to_be_left_out(result: RiskAnalyticResult) -> list[tuple[int, str]]:
    return [(item.asset_id, item.reason) for item in result.metadata.excluded_assets]


def keys(result: RiskAnalyticResult) -> list[str]:
    return [warning.message_i18n_key for warning in result.warnings]


def assert_partial_without(result: RiskAnalyticResult, asset_id: int, reason: str = ZERO_PRICE) -> None:
    assert answered(result).status == PARTIAL, result.analytic_code
    assert said_to_be_left_out(result) == [(asset_id, reason)], result.analytic_code
    assert keys(result) == [f"risk.warnings.assets_excluded_{reason}"], result.analytic_code
    assert result.warnings[0].details["asset_ids"] == [asset_id]


def assert_untouched(result: RiskAnalyticResult) -> None:
    assert (answered(result).status, said_to_be_left_out(result), keys(result)) == (OK, [], []), result.analytic_code


# =============================================================================
# 1. EVERY REQUEST ANSWERS
# =============================================================================

#: What reads the portfolio's own series, and what reads the assets one by one.
OF_THE_WHOLE = ("historical_kpi", "historical_var", "drawdown_summary", "asset_risk_return", "comparison", "trajectory_portfolio")
OF_THE_ASSETS = ("correlation", "trajectory_positions", "trajectory_ratios", "trajectory_benchmark")
LAYERS = OF_THE_ASSETS[1:]
AGAINST = ("comparison", "trajectory_portfolio", "trajectory_benchmark", "asset_set_comparison")


def asked(book: _Stored, *codes: str) -> dict[str, dict[str, object]]:
    return {code: {"comparison_asset_id": book.assets["YARD"]} if code in AGAINST else {} for code in codes}


@pytest.mark.asyncio
@pytest.mark.parametrize(("position", "currency"), CASES)
async def test_the_real_history_answers_for_the_whole_a_broker_and_a_slice(tmp_path, own_books, position, currency):
    async with stored(tmp_path / "book", bad_at("0", ZEROS[position]), currency) as book:
        bad = book.assets["BAD"]
        scopes = {"whole": {}, "broker": {"broker_ids": [book.brokers["main"]]}, "slice": {"asset_ids": [book.assets[name] for name in ON_MAIN]}}
        results = {name: await ask(book, {"kind": "portfolio"} | scope, asked(book, *OF_THE_WHOLE, *OF_THE_ASSETS)) for name, scope in scopes.items()}

    for of_scope in results.values():
        for code in OF_THE_WHOLE:
            assert_untouched(of_scope[code])
        for code in OF_THE_ASSETS:
            if code in LAYERS and position != "all-along":
                assert_untouched(of_scope[code])
            else:
                assert_partial_without(of_scope[code], bad)


@pytest.mark.asyncio
@pytest.mark.parametrize(("position", "currency"), CASES)
async def test_the_others_of_a_set_are_measured_as_without_it(tmp_path, own_books, position, currency):
    codes = ("asset_set_kpi", "correlation", "asset_set_comparison", "asset_set_risk_return", "trajectory_positions", "trajectory_ratios", "trajectory_benchmark")
    async with stored(tmp_path / "book", bad_at("0", ZEROS[position]), currency) as book:
        bad = book.assets["BAD"]
        with_it, without = [await ask(book, {"kind": "asset_set", "asset_ids": [book.assets[name] for name in names]}, asked(book, *codes)) for names in (HELD, ("GOOD", "OTHER", "THIRD"))]

    for code in codes:
        assert_untouched(without[code])
        if code not in LAYERS or position == "all-along":
            assert_partial_without(with_it[code], bad)
            assert with_it[code].output == without[code].output, code
        else:
            assert_untouched(with_it[code])
            shown, expected = with_it[code].output.model_dump(), without[code].output.model_dump()
            assert shown["subjects"].pop(f"asset:{bad}")
            assert shown == expected, code


@pytest.mark.asyncio
@pytest.mark.parametrize(("position", "currency"), CASES)
async def test_the_holdings_of_today_answer_and_so_do_the_replay_and_the_simulation(tmp_path, own_books, simulator, position, currency):
    replayed = {"method": "historical_replay", "replay_range": {"start": _day(0).isoformat(), "end": _day(LAST_DAY).isoformat()}, "missing_history_policy": "manual_proxy_or_exclude"}
    analytics = {"historical_kpi": {}, "risk_contribution": {}, "correlation": {}, "asset_risk_return": {}, "simulation": {"horizon_days": 5}}
    async with stored(tmp_path / "book", bad_at("0", ZEROS[position]), currency) as book:
        bad = book.assets["BAD"]
        results = await ask(book, {"kind": "portfolio"}, analytics | {"stress": replayed}, mode="current_composition")

    replay = answered(results.pop("stress"))
    for result in results.values():
        assert_partial_without(result, bad)
    assert bad not in {item.asset_id for item in results["risk_contribution"].output.items}

    assert (replay.status, said_to_be_left_out(replay), keys(replay)) == (PARTIAL, [(bad, "historical_replay_zero_price")], ["risk.warnings.historical_replay_excluded_zero_price"])
    assert [(item.asset_id, item.reason.value) for item in replay.metadata.historical_replay_audit.excluded_assets] == [(bad, ZERO_PRICE)]


@pytest.mark.asyncio
@pytest.mark.parametrize("position", ZEROS)
async def test_the_picker_says_it_before_the_request_with_the_row_to_correct_first(tmp_path, own_books, position):
    async with stored(tmp_path / "book", bad_at("0", ZEROS[position])) as book:
        names = {asset_id: name for name, asset_id in book.assets.items()}
        request = RiskEligibilityRequest(asset_ids=list(names), date_range={"start": _day(0), "end": _day(LAST_DAY)}, target_currency="EUR")
        verdicts = {names[item.asset_id]: (item.level.value, [reason.value for reason in item.reasons], item.zero_price_date) for item in (await RiskService(book.db).asset_eligibility(request)).items}

    first_read = {"carried-into-the-period": -3, "one-day-inside": 86, "from-a-day-to-the-end": 91, "the-last-day": LAST_DAY, "all-along": -3}[position]
    assert verdicts == {**dict.fromkeys(("GOOD", "OTHER", "THIRD", "YARD"), ("eligible", [], None)), "BAD": ("ineligible", [ZERO_PRICE], _day(first_read))}


@pytest.mark.asyncio
@pytest.mark.parametrize("position", ["one-day-inside", "all-along"])
async def test_alone_or_as_a_benchmark_it_gives_no_measure(tmp_path, own_books, position):
    """There is nothing left to measure: unavailable, and the request answers. What is asked beside it has its figures."""
    async with stored(tmp_path / "book", bad_at("0", ZEROS[position])) as book:
        bad, good = book.assets["BAD"], book.assets["GOOD"]
        alone = (await ask(book, {"kind": "asset", "asset_id": bad}, {"historical_kpi": {}}))["historical_kpi"]
        scopes = ({"kind": "asset", "asset_id": good}, {"kind": "portfolio"})
        without = [(await ask(book, scope, {"historical_kpi": {}}))["historical_kpi"] for scope in scopes]
        against_it = [await ask(book, scope, {"historical_kpi": {}, "comparison": {"comparison_asset_id": bad}}) for scope in scopes]

    assert (alone.status, alone.error.code.value, said_to_be_left_out(alone)) == (UNAVAILABLE, "insufficient_history", [(bad, ZERO_PRICE)])
    for results, kpi in zip(against_it, without, strict=True):
        comparison = results["comparison"]
        assert (comparison.status, comparison.error.code.value, comparison.error.details["asset_id"]) == (UNAVAILABLE, "data_unavailable", bad)
        assert_untouched(kpi)
        assert answered(results["historical_kpi"]).output == kpi.output


# =============================================================================
# 2. THE PORTFOLIO IS STILL READ ON THE DAYS OF THE ASSET LEFT OUT
# =============================================================================

WHOLE_AND_TRACK = {"kpi": ("historical_kpi", RATES), "var": ("historical_var", {}), "drawdown": ("drawdown_summary", {})}


async def the_whole(book: _Stored) -> dict[str, RiskAnalyticResult]:
    against = {"comparison_asset_id": book.assets["YARD"]}
    return await service_books.ask_book(book, WHOLE_AND_TRACK | {"track": ("trajectory_portfolio", against | RATES), "comparison": ("comparison", against)}, 0, LAST_DAY)


@pytest.mark.asyncio
@pytest.mark.parametrize(("position", "currency"), [*CASES, ("a-saturday", "EUR")])
async def test_the_whole_is_read_as_if_the_zero_were_a_very_small_price(tmp_path, own_books, position, currency):
    """The others are quoted on Mondays, BAD on every weekday: its days are most of the observations. A millionth in the place of
    each zero leaves BAD a series of its own, and the two books say the same. A zero stored on a Saturday, as a coin may have it,
    is not Friday's price repeated: it is a quote more."""
    weekly = only_on_mondays(CLOSES, "GOOD", "OTHER", "THIRD")
    if position == "a-saturday":
        weekly["BAD"] = weekly["BAD"] | {SATURDAY: "21.3"}
    zeros = ZEROS.get(position, lambda day: day == SATURDAY)
    async with stored(tmp_path / "zero", bad_at("0", zeros, weekly), currency) as book:
        zero = await the_whole(book)
    async with stored(tmp_path / "small", bad_at("0.000001", zeros, weekly), currency) as book:
        small = await the_whole(book)

    assert answered(zero["kpi"]).metadata.n_observations == 125 + (position == "a-saturday"), "the weekdays of twenty-five weeks"
    for name, result in zero.items():
        assert_untouched(result)
        if name == "comparison" and position == "a-saturday":
            continue  # it is made on the days all the assets with a series have a price: no other one is quoted on that Saturday
        described = {"n_observations", "calendar_days", "annualization_factor", "analyzed_range"}
        assert result.metadata.model_dump(include=described) == answered(small[name]).metadata.model_dump(include=described), name
    for name in ("volatility", "sharpe", "sortino", "downside_deviation"):
        assert getattr(zero["kpi"].output, name) == pytest.approx(getattr(small["kpi"].output, name), rel=1e-5), name
    for name in ("value_at_risk", "conditional_value_at_risk"):
        assert getattr(zero["var"].output, name) == pytest.approx(getattr(small["var"].output, name), rel=1e-5), name
    assert zero["drawdown"].output.maximum_drawdown == pytest.approx(small["drawdown"].output.maximum_drawdown, rel=1e-5)
    if position == "a-saturday":
        assert_is_today(zero["track"], zero["kpi"], None, LAST_DAY)
    else:
        assert_is_today(zero["track"], zero["kpi"], zero["comparison"], LAST_DAY)
        assert_same_days(zero["comparison"], zero["kpi"])


@pytest.mark.asyncio
async def test_the_day_it_falls_to_zero_costs_the_portfolio_its_weight(tmp_path, own_books):
    async with stored(tmp_path / "healthy", CLOSES) as book:
        healthy = await the_whole(book)
    async with stored(tmp_path / "zero", bad_at("0", ZEROS["the-last-day"])) as book:
        zero = await the_whole(book)

    worth = {name: 100 * float(CLOSES[name][LAST_DAY]) for name in HELD}
    weight = worth["BAD"] / (CASH + sum(worth.values()))
    grown = {name: 1 + answered(results["comparison"]).output.primary_cumulative_return for name, results in (("healthy", healthy), ("zero", zero))}
    assert grown["zero"] / grown["healthy"] == pytest.approx(1 - weight, rel=1e-9)


ALL_IN_ONE = [_deposit(-150, "2000"), _buy(-150, "BAD", "100", "2000", name="BAD")]


@pytest.mark.asyncio
@pytest.mark.parametrize("currency", CURRENCIES)
async def test_a_portfolio_that_is_only_that_asset_lost_everything(tmp_path, own_books, currency):
    """With no cash beside it a zero is a return of -100 %: once the prices are back the figures are undefined, as they already
    were after a total loss."""
    async with stored(tmp_path / "book", bad_at("0", ZEROS["one-day-inside"]), currency, rows=ALL_IN_ONE) as book:
        results = await the_whole(book)

    for name in ("kpi", "var", "drawdown", "comparison"):
        assert (results[name].status, results[name].error.code.value) == (UNAVAILABLE, "undefined_metric"), name
    assert answered(results["track"]).output.portfolio.absent[-1].reason.value == "total_loss"


@pytest.mark.asyncio
@pytest.mark.parametrize("currency", CURRENCIES)
@pytest.mark.parametrize(("position", "last_worth"), [("from-a-day-to-the-end", 90), ("the-last-day", 174)])
async def test_a_portfolio_worth_nothing_at_the_end_is_measured_until_then(tmp_path, own_books, position, last_worth, currency):
    """Worth zero there is nothing to measure any more, as when everything was sold: the loss of the last day is in no figure.

    Pinned as it is, not as it should be: what the portfolio does with a stored zero is the open point C15 of the plan of
    release 1.5 («Traiettoria»), and it is decided in the portfolio engine."""
    async with stored(tmp_path / "book", bad_at("0", ZEROS[position]), currency, rows=ALL_IN_ONE) as book:
        results = await the_whole(book)

    weekdays = sum(1 for day in range(1, last_worth + 1) if day % 7 < 5)
    for name in ("kpi", "var", "drawdown"):
        assert answered(results[name]).metadata.n_observations == weekdays, name
    assert (last := answered(results["track"]).output.portfolio.absent[-1]).last == _day(LAST_DAY)
    assert last.reason.value == "no_value"


@pytest.mark.asyncio
async def test_an_asset_left_out_for_its_rate_keeps_the_days_that_convert(tmp_path, own_books):
    """The same rule for the other reasons: from day 101 BAD is quoted in dollars, and no rate is stored. It made the days of the
    portfolio until then, and the Mondays of the others make the ones after."""
    async with stored(tmp_path / "book", only_on_mondays(CLOSES, "GOOD", "OTHER", "THIRD")) as book:
        bad = book.assets["BAD"]
        changed = await book.db.execute(update(PriceHistory).where(PriceHistory.asset_id == bad, PriceHistory.date > _day(100)).values(currency="USD"))
        assert changed.rowcount > 0, "premise"
        await book.db.commit()
        results = await the_whole(book)
        correlation = (await ask(book, {"kind": "portfolio"}, {"correlation": {}}))["correlation"]

    assert said_to_be_left_out(correlation) == [(bad, "missing_fx")], "premise"
    observed = {day for day in range(1, 101) if day % 7 < 5} | set(range(0, LAST_DAY + 1, 7)) - {0}
    assert answered(results["kpi"]).metadata.n_observations == len(observed)
    assert_is_today(results["track"], results["kpi"], results["comparison"], LAST_DAY)


@pytest.fixture
def blocks_read(monkeypatch: pytest.MonkeyPatch) -> list[list[int]]:
    """The assets whose quote days are read apart, one list per reading."""
    read: list[list[int]] = []
    stored_quotes = eligibility._stored_quotes

    def noted(asset_ids, *args, **kwargs):
        if kwargs.get("same_currency"):  # asked by ``quote_days`` alone
            read.append(list(asset_ids))
        return stored_quotes(asset_ids, *args, **kwargs)

    monkeypatch.setattr(eligibility, "_stored_quotes", noted)
    return read


@pytest.mark.asyncio
async def test_the_quote_days_are_read_apart_only_for_the_assets_left_out(tmp_path, own_books, blocks_read):
    """Once for the period and once for the longer range of the portfolio's track, each only when it is asked for. The tracks
    leave an asset out only when it has no price above zero."""
    whole, layers = {"historical_kpi": {}, "correlation": {}}, {"trajectory_portfolio": {}, "trajectory_positions": {}}
    async with stored(tmp_path / "healthy", CLOSES) as book:
        await ask(book, {"kind": "portfolio"}, whole | layers)
        assert blocks_read == []

    for position, of_the_layers in (("one-day-inside", 0), ("all-along", 1)):
        async with stored(tmp_path / position, bad_at("0", ZEROS[position])) as book:
            bad = book.assets["BAD"]
            for analytics, readings in ((whole, 1), (layers, of_the_layers), ({"trajectory_positions": {}}, 0), (whole | layers, 1 + of_the_layers)):
                blocks_read.clear()
                for result in (await ask(book, {"kind": "portfolio"}, analytics)).values():
                    answered(result)
                assert blocks_read == [[bad]] * readings, (position, list(analytics))


FIRST_OF_THIRD = 50  # a Tuesday: the days all the assets have a price start there
LATE = {**CLOSES, "THIRD": {day: close for day, close in CLOSES["THIRD"].items() if day >= FIRST_OF_THIRD}}


@pytest.fixture
def read_from_the_beginning(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, ...]]:
    """The benchmarks read on the days before the joint calendar starts, one entry per reading."""
    read: list[tuple[int, ...]] = []
    prepare = service_module.prepare_from_the_beginning

    async def noted(*args, asset_ids, **kwargs):
        read.append(asset_ids)
        return await prepare(*args, asset_ids=asset_ids, **kwargs)

    monkeypatch.setattr(service_module, "prepare_from_the_beginning", noted)
    return read


async def compared(book: _Stored) -> tuple[RiskAnalyticResult, RiskAnalyticResult]:
    results = await ask(book, {"kind": "portfolio"}, asked(book, "historical_kpi", "comparison"))
    return results["historical_kpi"], results["comparison"]


@pytest.mark.asyncio
@pytest.mark.parametrize("day", [23, 121], ids=["before-the-joint-calendar", "later"])
async def test_a_benchmark_at_zero_is_not_read_on_the_days_before_the_joint_calendar(tmp_path, own_books, read_from_the_beginning, day):
    """With an asset that starts inside the period the benchmark is read apart on the earlier days, by the preparation that goes on
    beyond a zero. A benchmark at zero never gets there: the joint calendar has left it out, wherever in the period the zero is."""
    async with stored(tmp_path / "healthy", LATE) as book:
        kpi, comparison = await compared(book)
        assert read_from_the_beginning == [(book.assets["YARD"],)], "premise"
        assert answered(comparison).output.period_start == _day(0), "premise"

    read_from_the_beginning.clear()
    async with stored(tmp_path / "zero", LATE | {"YARD": LATE["YARD"] | {day: "0"}}) as book:
        zero_kpi, zero_comparison = await compared(book)
        assert (zero_comparison.status, zero_comparison.error.code.value, zero_comparison.error.details) == (UNAVAILABLE, "data_unavailable", {"asset_id": book.assets["YARD"]})
    assert [ids for ids in read_from_the_beginning if ids] == []
    assert_untouched(zero_kpi)
    assert (zero_kpi.output, zero_kpi.metadata.n_observations) == (kpi.output, kpi.metadata.n_observations)


@pytest.mark.asyncio
@pytest.mark.parametrize(("name", "day"), [("BAD", 23), ("BAD", 121), ("THIRD", FIRST_OF_THIRD), ("THIRD", 121)])
async def test_a_held_asset_at_zero_leaves_the_comparison_on_the_whole_period(tmp_path, own_books, read_from_the_beginning, name, day):
    """The portfolio against its benchmark says what it says with a millionth in the place of the zero, from the first day. With the
    zero in BAD the calendar still waits for THIRD; with the zero in THIRD, left out, there is nobody to wait for."""
    found = {}
    for price in ("0", "0.000001"):
        read_from_the_beginning.clear()
        async with stored(tmp_path / price, LATE | {name: LATE[name] | {day: price}}) as book:
            found[price] = await compared(book)
            yard, holdings = book.assets["YARD"], {book.assets[held] for held in HELD if held != name}
        assert read_from_the_beginning == ([] if (name, price) == ("THIRD", "0") else [(yard,)]), "premise"

    (kpi, comparison), (_small_kpi, small) = found["0"], found["0.000001"]
    assert_untouched(comparison)
    assert_same_days(comparison, kpi)
    assert comparison.output.period_start == _day(0)
    figures_of = {"active_return", "tracking_error", "information_ratio", "correlation", "beta", "observations", "comparison_volatility", "comparison_sharpe", "comparison_sortino", "primary_cumulative_return", "comparison_cumulative_return"}
    assert comparison.output.model_dump(include=figures_of) == pytest.approx(answered(small).output.model_dump(include=figures_of), rel=1e-5)
    assert {item.asset_id for item in comparison.output.items} == holdings


# =============================================================================
# 3. A ZERO BEFORE THE PERIOD
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("currency", CURRENCIES)
async def test_a_zero_that_only_an_earlier_day_reads_is_nothing_to_the_period(tmp_path, own_books, simulator, currency):
    """Day -80 is read by the layers and by the simulation, which look further back, and by nobody else. The simulation leaves the
    asset out, the layers go on."""
    of_the_period = {"historical_kpi": {}, "historical_var": {}, "drawdown_summary": {}, "correlation": {}}
    found = {}
    for name, prices in (("clean", CLOSES), ("zero", bad_at("0", lambda day: day == -80))):
        async with stored(tmp_path / name, prices, currency) as book:
            bad = book.assets["BAD"]
            period = await ask(book, {"kind": "portfolio"}, of_the_period)
            today = await ask(book, {"kind": "portfolio"}, {"historical_kpi": {}, "risk_contribution": {}, "simulation": {"horizon_days": 5}}, mode="current_composition")
            layer = await ask(book, {"kind": "portfolio"}, asked(book, "trajectory_portfolio", "trajectory_positions"))
        found[name] = (period, today, layer)

    (period, today, layer), (clean_period, clean_today, _clean_layer) = found["zero"], found["clean"]
    simulated = today.pop("simulation")
    for result in (*period.values(), *today.values()):
        assert_untouched(result)
    for code, result in period.items():
        assert result.model_dump(exclude=NOT_THE_CLOCK) == clean_period[code].model_dump(exclude=NOT_THE_CLOCK), code
    for code, result in today.items():
        assert result.model_dump(exclude=NOT_THE_CLOCK) == clean_today[code].model_dump(exclude=NOT_THE_CLOCK), code
    assert_untouched(clean_today["simulation"])
    assert_partial_without(simulated, bad)
    for result in layer.values():
        assert_untouched(result)


# =============================================================================
# 4. THE TRACKS LOSE ONLY THE WINDOWS THAT HOLD THE ZERO
# =============================================================================


def figures(result: RiskAnalyticResult) -> dict[tuple[str, date], dict[str, float | None]]:
    """The measures of every point of a layer, by subject and instant."""
    output = answered(result).output
    tracks = {"portfolio": output.portfolio} if result.analytic_code == "trajectory_portfolio" else output.subjects
    return {(subject, instant): point.model_dump() for subject, track in tracks.items() for instant, point in track.points.items()}


async def the_layers(book: _Stored, window_days: int = 91) -> dict[str, RiskAnalyticResult]:
    return await ask(book, {"kind": "portfolio"}, {code: parameters | {"window_days": window_days} for code, parameters in asked(book, *LAYERS, "trajectory_portfolio").items()})


def with_closes(name: str, value: str, days: Callable[[int], bool]) -> dict[str, Mapping[int, str]]:
    return {**CLOSES, name: {day: value if days(day) else close for day, close in CLOSES[name].items()}}


@dataclass(frozen=True)
class Held:
    """Zeros on some days, and the instants whose window holds one, the day it opens on included. The instants are the Fridays and
    the two ends of the period, both Mondays: a window opens on the instant's day of the week, moved by its length."""

    days: Callable[[int], bool]
    by: Callable[[int], bool]
    window_days: int = 91


WINDOWS = {
    "a-friday": Held(lambda day: day == 39, lambda instant: 39 <= instant <= 39 + 91),
    # Tuesday has its own price: the window of the last instant holds nothing but its opening day
    "the-monday-the-last-window-opens-on": Held(lambda day: day == 84, lambda instant: instant >= 84),
    # A window of 96 days opens on a Sunday, on Friday's price
    "a-friday-carried-over-the-weekend": Held(lambda day: day == 60, lambda instant: 60 <= instant <= 62 + 96, window_days=96),
    "before-the-period": Held(lambda day: day == -40, lambda instant: instant <= -40 + 91),
    "from-a-day-to-the-end": Held(lambda day: day >= 91, lambda instant: instant >= 91),
}


@pytest.mark.asyncio
@pytest.mark.parametrize(("position", "currency"), in_euro_and_some_in_dollars(WINDOWS, "a-friday-carried-over-the-weekend"))
async def test_an_asset_loses_only_the_windows_that_hold_its_zero(tmp_path, own_books, position, currency):
    """THE JUDGE is the same book with another price in the place of the zeros, twice: a window whose figures move from one price to
    the other holds one of those days, and has no point. Every other window has the same point, to the last digit."""
    held = WINDOWS[position]
    found = {}
    for price in ("0", "17.777", "31.5"):
        async with stored(tmp_path / price, with_closes("BAD", price, held.days), currency) as book:
            found[price] = await the_layers(book, held.window_days)
            bad = f"asset:{book.assets['BAD']}"

    for result in found["0"].values():
        assert_untouched(result)
    for code in LAYERS:
        shown, one, other = (figures(found[price][code]) for price in ("0", "17.777", "31.5"))
        moved = {key for key, point in one.items() if point != other[key]}
        instants = found["0"][code].output.instants
        assert moved == {(bad, instant) for instant in instants if held.by((instant - _day(0)).days)}, code
        assert shown == {key: point for key, point in one.items() if key not in moved}, code
        assert found["0"][code].output.calendar_id == found["17.777"][code].output.calendar_id
    lost = [instant for instant in found["0"]["trajectory_positions"].output.instants if held.by((instant - _day(0)).days)]
    absent = found["0"]["trajectory_positions"].output.subjects[bad].absent
    assert [(item.reason.value, item.first, item.last) for item in absent] == [(ZERO_PRICE, lost[0], lost[-1])]


@pytest.mark.asyncio
@pytest.mark.parametrize(("position", "currency"), in_euro_and_some_in_dollars(WINDOWS, "a-friday-carried-over-the-weekend"))
async def test_nothing_is_compared_over_a_window_that_holds_the_zero_of_the_benchmark(tmp_path, own_books, position, currency):
    """The same judge: the comparison moves with the price of the benchmark, and only there. What is not a comparison stays."""
    held = WINDOWS[position]
    found = {}
    for price in ("0", "17.777", "31.5"):
        async with stored(tmp_path / price, with_closes("YARD", price, held.days), currency) as book:
            found[price] = await the_layers(book, held.window_days)
            yard = f"asset:{book.assets['YARD']}"

    for result in found["0"].values():
        assert_untouched(result)
    instants = found["0"]["trajectory_benchmark"].output.instants
    assert {held.by((instant - _day(0)).days) for instant in instants} == {True, False}, "premise"

    def opens_on_the_zero(instant: date) -> bool:
        """Whether the zero is in force on the day the assets' window opens on, and no more on the day after."""
        opening = (instant - _day(0)).days - held.window_days
        in_force = [max(day for day in CLOSES["YARD"] if day <= opened) for opened in (opening, opening + 1)]
        return [held.days(day) for day in in_force] == [True, False]

    shown, one = (figures(found[price]["trajectory_benchmark"]) for price in ("0", "17.777"))
    assert shown == {key: point for key, point in one.items() if not held.by((key[1] - _day(0)).days)}
    moved = {key for key, point in one.items() if point != figures(found["31.5"]["trajectory_benchmark"])[key]}
    assert moved == {key for key in one if held.by((key[1] - _day(0)).days)}

    # The portfolio's window opens on its first day, the assets' on the day before it: a zero on that one alone is not in it
    shown, one, other = (figures(found[price]["trajectory_portfolio"]) for price in ("0", "17.777", "31.5"))
    for (_portfolio, instant), point in one.items():
        assert None not in point.values(), "premise"
        moves = point != other["portfolio", instant]
        assert moves == (held.by((instant - _day(0)).days) and not opens_on_the_zero(instant)), instant
        assert shown["portfolio", instant] == (point | dict.fromkeys(COMPARED) if moves else point), instant
    for code in ("trajectory_positions", "trajectory_ratios"):
        shown, one = (figures(found[price][code]) for price in ("0", "17.777"))
        assert shown == {key: point for key, point in one.items() if key[0] != yard or not held.by((key[1] - _day(0)).days)}, code


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["BAD", "YARD"])
async def test_an_asset_whose_every_price_is_zero_has_no_track(tmp_path, own_books, name):
    async with stored(tmp_path / "book", with_closes(name, "0", lambda day: True)) as book:
        zero, layers = book.assets[name], await the_layers(book)

    for code in ("trajectory_positions", "trajectory_ratios"):
        assert f"asset:{zero}" not in answered(layers[code]).output.subjects, code
    if name == "YARD":
        assert (layers["trajectory_benchmark"].status, layers["trajectory_benchmark"].error.code.value) == (UNAVAILABLE, "data_unavailable")
        assert {point[measure] for point in figures(layers["trajectory_portfolio"]).values() for measure in COMPARED} == {None}
    else:
        assert_untouched(layers["trajectory_portfolio"])
        for code in LAYERS:
            assert_partial_without(layers[code], zero)


# =============================================================================
# 5. HOW MUCH OF THE PORTFOLIO IS LEFT OUT
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(("position", "currency"), CASES)
async def test_the_weight_left_out_is_what_the_asset_is_worth_today(tmp_path, own_books, position, currency):
    async with stored(tmp_path / "book", bad_at("0", ZEROS[position]), currency) as book:
        contribution = answered((await ask(book, {"kind": "portfolio"}, {"risk_contribution": {}}, mode="current_composition"))["risk_contribution"]).output

    worth = {name: 100 * float(CLOSES[name][LAST_DAY]) for name in HELD}
    worth["BAD"] = 0 if ZEROS[position](LAST_DAY) else worth["BAD"] / (1.1 if currency == "USD" else 1)
    total = CASH + sum(worth.values())
    assert contribution.excluded_weight == pytest.approx(worth["BAD"] / total, abs=1e-9)
    assert contribution.held_cash_weight == pytest.approx(CASH / total, abs=1e-9)
    assert {item.asset_id: item.weight for item in contribution.items} == {book.assets[name]: pytest.approx(worth[name] / total, abs=1e-9) for name in ("GOOD", "OTHER", "THIRD")}


# =============================================================================
# 6. THE SIGNALS OF THE ASSET PAGE
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("currency", CURRENCIES)
@pytest.mark.parametrize("position", ["one-day-inside", "from-a-day-to-the-end"])
async def test_the_risk_signals_are_unavailable_and_the_prices_are_returned(tmp_path, own_books, position, currency):
    """The volatility of BAD, and the beta of a healthy asset against it; GOOD against YARD, in the same request, has its own."""
    async with stored(tmp_path / "book", bad_at("0", ZEROS[position]), currency) as book:
        signals = {
            "BAD": [{"instance_id": "volatility", "signal_code": "RISK_ROLLING_VOLATILITY"}],
            "GOOD": [{"instance_id": name, "signal_code": "RISK_ROLLING_BETA", "params": {"comparison_asset_id": book.assets[against]}} for name, against in (("beta", "BAD"), ("healthy", "YARD"))],
        }
        items = [FAPriceQueryItem.model_validate({"asset_id": book.assets[name], "date_range": {"start": _day(0), "end": _day(LAST_DAY)}, "target_currency": "EUR", "signals": wanted}) for name, wanted in signals.items()]
        answers = await PriceQueryOperations.get_prices_bulk(items, book.db)

    assert {signal.instance_id: signal.status for answer in answers for signal in answer.signals} == {"volatility": SignalStatus.UNAVAILABLE, "beta": SignalStatus.UNAVAILABLE, "healthy": SignalStatus.OK}
    assert [len(answer.prices) for answer in answers] == [LAST_DAY + 1] * 2
