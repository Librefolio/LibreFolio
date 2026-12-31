"""A position sold short, as the pages show it: its rows, the pies, the history, the filtered allocation, the chart.

A position is an asset at one broker, and it is short when its quantity is below zero. The rules, through the real services
(``PortfolioService.get_report``, ``get_allocation``, ``get_positions_series``, ``AssetCRUDService.list_assets``):

1. a short has a row like any other position, with quantity, value and cost below zero and the price it was sold at as its
   average price; its percentages are over the size of what the sale brought in;
2. every group (type, family, sector, country, class, the treemap's) counts the units owned only. What is sold short stands
   apart, in ``short_positions``, and it lowers what the shares divide by. So the slices, the shorts, what a filter leaves
   out and what the user excludes always add up to the net worth;
3. an asset owned at one broker and short at another is two positions; summed over the brokers it is one net row, whose
   percentages are over the sizes of both bases;
4. over a period a short gains what its sale brought in less what it costs to buy back; a transfer of units the sender does
   not own opens one, and a transfer that arrives can close one;
5. a value nobody knows is None, in the item and in the total, never 0.

Invented numbers, every expected figure worked out by hand from the rows of the book. Day 0 is a Monday, the last day is 60.

Isolation: PURE. No lane database, no server, no network: a private SQLite file per test under ``tmp_path``, with the books,
the emptied caches and the stubbed holidays of ``test_portfolio_twrr_new_money.py``.

Runs in ``./dev.py test services portfolio-short-rows``.
"""

from __future__ import annotations

import importlib
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import pytest
from structlog.testing import capture_logs

from backend.app.db.models import Asset, AssetProfileUpdate, AssetType, FxRate
from backend.app.schemas.ai_export_runtime import (
    AI_EXPORT_CATALOG_VERSION,
    AiExportAssetSnapshotRequest,
    AiExportBrokerSnapshotRequest,
    AiExportDetailLevel,
    AiExportFxSnapshotRequest,
    AiExportPortfolioSnapshotRequest,
)
from backend.app.schemas.assets.assets import FAAinfoFiltersRequest, FAinfoResponse
from backend.app.schemas.common import OpenDateRangeModel
from backend.app.schemas.portfolio.allocation import PortfolioAllocationQuery, PortfolioAllocationResponse
from backend.app.schemas.portfolio.positions_series import PositionSeries, PositionsSeriesQuery
from backend.app.schemas.portfolio.report import PortfolioReportQuery, PortfolioReportResponse
from backend.app.schemas.portfolio.summary import AssetPeriodContribution, PortfolioHolding
from backend.app.services.ai_export.catalog_visibility import CatalogVisibility
from backend.app.services.ai_export.runtime_service import AiExportSnapshotService
from backend.app.services.assets.crud import AssetCRUDService
from backend.app.services.assets.profile.catalogue import normalize_value
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_ai_export_owned_broker_scope import _selection
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _day, _deposit, _Row, _Stored, _stored

# Both run around every test here too
_empty_caches = books._empty_caches
_no_holiday_build = books._no_holiday_build

D = Decimal
T = books.T
ZERO = D("0")
LAST = 60
CENT = D("0.01")
DIMENSIONS = ("type", "sector", "geography", "asset")
#: The reserved name of the shorts in an allocation history
SHORT = "Short"


# =============================================================================
# THE BOOKS, AND WHAT IS READ FROM THEM
# =============================================================================


def _sold(day: int, asset: str, quantity: str, received: str, broker: str = "main", name: str = "sale") -> _Row:
    return _Row(T.SELL, day, f"-{quantity}", received, asset, name=name, broker=broker)


def _sent(quantity: str, unit_cost: str, day: int, *, sender: str = "main", receiver: str = "other") -> tuple[_Row, _Row]:
    """``quantity`` units of A leave a broker and reach the other the same day."""
    return (
        _Row(T.TRANSFER, day, f"-{quantity}", asset="A", broker=sender, name="leaves", unit_cost=unit_cost),
        _Row(T.TRANSFER, day, quantity, asset="A", broker=receiver, name="arrives", pair="leaves", unit_cost=unit_cost),
    )


async def _as_etf(stored: _Stored, *assets: str) -> None:
    """Assets are stocks unless said otherwise. Before the first read: the reports are cached."""
    for name in assets:
        (await stored.db.get(Asset, stored.assets[name])).asset_type = AssetType.ETF_STOCK
    await stored.db.commit()


async def _classify(stored: _Stored, asset: str, **voices: Mapping[str, str]) -> None:
    """The sectors and the countries of an asset, as its profile holds them from day 1. Before the first read, as above."""
    for key, weights in voices.items():
        stored.db.add(AssetProfileUpdate(asset_id=stored.assets[asset], key=key, value=json.dumps(normalize_value(key, weights)), source="test", read_on=_day(1)))
    await stored.db.commit()


def _range(first: int = -1, last: int = LAST) -> OpenDateRangeModel:
    return OpenDateRangeModel(start=_day(first), end=_day(last))


async def _report(stored: _Stored, broker: str | None = None, *, first: int = -1, last: int = LAST, by: str = "broker") -> PortfolioReportResponse:
    query = PortfolioReportQuery(
        broker_ids=[stored.brokers[broker]] if broker else None,
        date_range=_range(first, last),
        target_currency="EUR",
        group_by=by,
        include_summary=True,
        include_history=True,
        include_positions_contribution=True,
    )
    return await PortfolioService(stored.db).get_report(stored.user_id, query)


async def _allocation(stored: _Stored, dimension: str, **filters) -> PortfolioAllocationResponse:
    query = PortfolioAllocationQuery(date_range=_range(), target_currency="EUR", dimension=dimension, include_history=True, **filters)
    return await PortfolioService(stored.db).get_allocation(stored.user_id, query)


async def _series(stored: _Stored, asset: str, broker: str | None = None, *, last: int = LAST) -> PositionSeries:
    query = PositionsSeriesQuery(date_range=_range(last=last), target_currency="EUR", positions=[{"asset_id": stored.assets[asset], "broker_id": stored.brokers[broker] if broker else None}])
    (series,) = (await PortfolioService(stored.db).get_positions_series(stored.user_id, query)).series
    return series


def _holding(stored: _Stored, report: PortfolioReportResponse, asset: str, broker: str = "main") -> PortfolioHolding:
    (row,) = [row for row in report.summary.holdings if (row.asset_id, row.broker_id) == (stored.assets[asset], stored.brokers[broker])]
    return row


def _performance(stored: _Stored, report: PortfolioReportResponse, asset: str, broker: str = "main") -> AssetPeriodContribution:
    (row,) = [row for row in report.positions_contribution.positions if (row.asset_id, row.broker_id) == (stored.assets[asset], stored.brokers[broker])]
    return row


def _slices(items) -> dict[str, tuple[Decimal, Decimal | None]]:
    """The slices of a dashboard pie: name -> (amount, share)."""
    return {item.name: (item.amount, item.value) for item in items}


def _tab(view: PortfolioAllocationResponse) -> dict[str, tuple[Decimal, Decimal | None]]:
    """The slices of the filtered allocation: key -> (amount, share)."""
    return {item.key: (item.amount, item.share_of_selection) for item in view.slices}


def _shorts(stored: _Stored, shorts) -> tuple[Decimal | None, dict[str, Decimal | None]] | None:
    """``short_positions`` as (total, asset -> value)."""
    names = {asset_id: name for name, asset_id in stored.assets.items()}
    return None if shorts is None else (shorts.total, {names[item.asset_id]: item.value for item in shorts.items})


def _is(value: Decimal | None, expected: str | Decimal, places: str = "0.000001") -> bool:
    return value is not None and abs(value - D(expected)) <= D(places)


def _yearly(gain: str, base: str, days: int) -> object:
    """``gain`` on ``base`` over ``days``, as a yearly rate."""
    return pytest.approx((1 + D(gain) / D(base)) ** (D(365) / days) - 1, abs=D("0.002"))


def _assert_it_closes(view: PortfolioAllocationResponse) -> None:
    """Every amount of the net worth is in one place, in the figures of today and in the history's last day."""
    assert abs(view.base + view.outside.amount + view.excluded.amount - view.portfolio_total) <= D("1e-9")
    assert abs(sum((item.amount for item in view.slices), ZERO) + ((view.short_positions.total or ZERO) if view.short_positions else ZERO) - view.base) <= D("1e-9")
    assert (view.matrix is None) == (view.dimension in ("type", "asset")), "precondition: the dimensions with a matrix"
    if view.matrix is not None:
        cells = sum((cell.amount for cell in view.matrix.cells), ZERO)
        assert abs(cells + sum((item.amount for item in view.matrix.unattributed), ZERO) + view.matrix.shorts - view.portfolio_total) <= D("1e-9")
        assert all(cell.amount >= 0 for cell in view.matrix.cells if cell.asset_class != "Liquidity"), "a cell holds owned units"
    last = view.history[-1]
    assert last.through == _day(LAST) and abs(last.base - view.base) <= D("1e-9")
    today = {(item.asset_id if view.dimension == "asset" else item.key): (item.amount, item.share_of_selection) for item in view.slices}
    assert {(item.id if view.dimension == "asset" else item.name): (item.amount, item.value) for item in last.components if item.name != SHORT} == today
    assert [(item.amount, item.id) for item in last.components if item.name == SHORT] == ([(view.short_positions.total, None)] if view.short_positions and view.short_positions.total else [])
    assert SHORT not in {item.name for item in last.components[:-1]}, "the shorts come last"


# =============================================================================
# 1. AN ETF, A STOCK AND A SHORT
# =============================================================================

#: 20 of an ETF bought at 90, 10 of a stock at 80, 10 of another sold short at 48; now 100, 100 and 50.
#: Cash 3 620 - 1 800 - 800 + 480 = 1 500. Net worth 1 500 + 2 000 + 1 000 - 500 = 4 000.
THREE_POSITIONS = _Book(
    [_deposit(0, "3620"), _buy(1, "ETF", "20", "1800", name="etf"), _buy(1, "SHARE", "10", "800", name="share"), _sold(1, "SHORTED", "10", "480")],
    {"ETF": {0: 90, 1: 90, LAST: 100}, "SHARE": {0: 80, 1: 80, LAST: 100}, "SHORTED": {0: 48, 1: 48, LAST - 1: 49, LAST: 50}},
)


@pytest.mark.asyncio
class TestTheRowOfAShort:
    async def test_every_column(self, tmp_path):
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            row = _holding(stored, await _report(stored), "SHORTED")

        assert row.direction == "SHORT"
        assert (row.quantity, row.current_price, row.current_value) == (D("-10"), D("50"), D("-500"))
        assert (row.wac_per_unit, row.cost_basis) == (D("48"), D("-480")), "the price it was sold at, and what the sale brought in"
        assert row.gain_loss == D("-20")
        assert _is(row.gain_loss_percent, D("-20") / D("480"))
        assert (row.nav_weight_percent, row.allocation_percent) == (D("-12.5"), D("-20")), "of 4 000 of net worth, of 2 500 of positions"
        assert row.gain_loss_change_1d == D("-10"), "10 units to buy back at 50 instead of 49"
        assert row.gain_loss_change_1d_percent == D("-2.04"), "10 on 490"
        assert row.oldest_open_lot_date == _day(1)
        assert row.annualized_return == _yearly("-20", "480", LAST - 1)
        assert (row.yield_on_cost.status.value, row.yield_on_cost.reason) == ("unavailable", "short_position"), "it has no purchase cost to yield on, and its average price is known"

    async def test_the_owned_rows_and_the_totals(self, tmp_path):
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            report = await _report(stored)
            etf, share = (_holding(stored, report, name) for name in ("ETF", "SHARE"))
        summary = report.summary

        assert (etf.direction, share.direction) == ("LONG", "LONG")
        assert (etf.nav_weight_percent, share.nav_weight_percent) == (D("50"), D("25"))
        assert (etf.allocation_percent, share.allocation_percent) == (D("80"), D("40"))
        assert (summary.net_worth.amount, summary.cash_total.amount) == (D("4000"), D("1500"))
        assert sum((row.current_value for row in summary.holdings), summary.cash_total.amount) == D("4000")
        assert summary.open_cost_basis.amount == D("2120"), "1 800 + 800 - 480"
        assert summary.unrealized_gain_loss.amount == D("380"), "200 + 200 - 20"

    @pytest.mark.parametrize(
        ("close", "lost", "percent"),
        [pytest.param(96, "480", "-1", id="all-of-it"), pytest.param(100, "520", "-1.083333", id="more-than-it")],
    )
    async def test_a_loss_as_large_as_what_the_sale_brought_in(self, tmp_path, close, lost, percent):
        """Sold at 48, now 96 or 100: 480 or 520 lost on 480. Such a loss has no yearly rate."""
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _sold(1, "A", "10", "480")], {"A": {0: 48, 1: 48, LAST: close}})) as stored:
            report = await _report(stored)
            row, period = _holding(stored, report, "A"), _performance(stored, report, "A")

        assert _is(row.gain_loss_percent, percent)
        assert (row.annualized_return, period.annualized_return) == (None, None)
        assert period.period_pnl == -D(lost)

    async def test_bought_back_it_leaves_no_row(self, tmp_path):
        async with _stored(tmp_path, THREE_DAYS) as stored:
            before, after = await _report(stored, last=2), await _report(stored, last=3)
            assert _holding(stored, before, "A").quantity == D("-10"), "precondition: short the day before"

        assert after.summary.holdings == []
        assert after.summary.short_positions is None
        assert before.summary.short_positions is not None


#: 1 000 in; 10 sold short at 50; at 55 they cost 50 more to buy back; bought back at 45, 50 are earned.
THREE_DAYS = _Book([_deposit(0, "1000"), _sold(1, "A", "10", "500"), _buy(3, "A", "10", "450", name="back")], {"A": {0: 50, 1: 50, 2: 55, 3: 45}})


@pytest.mark.asyncio
class TestThePiesOfTheDashboard:
    async def test_the_slices_are_what_is_owned_and_divide_by_the_net_worth(self, tmp_path):
        """2 000, 1 500 and 1 000 on 4 000: 50, 37.5 and 25, never 44.4, 33.3 and 22.2 of the 4 500 they add up to."""
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            await _as_etf(stored, "ETF")
            summary = (await _report(stored)).summary
            by_asset = {item.id: (item.amount, item.value) for item in summary.allocation_by_asset}
            shorts = _shorts(stored, summary.short_positions)
            etf, share = stored.assets["ETF"], stored.assets["SHARE"]

        cash = (D("1500"), D("37.5"))
        assert _slices(summary.allocation_by_type) == {"ETF_STOCK": (D("2000"), D("50")), "Liquidity": cash, "STOCK": (D("1000"), D("25"))}
        assert _slices(summary.allocation_by_type_family) == {"ETF": (D("2000"), D("50")), "Liquidity": cash, "STOCK": (D("1000"), D("25"))}
        assert by_asset == {etf: (D("2000"), D("50")), None: cash, share: (D("1000"), D("25"))}
        assert shorts == (D("-500"), {"SHORTED": D("-500")})

    async def test_a_book_without_a_short_says_nothing_of_shorts(self, tmp_path):
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _buy(1, "A", "10", "800")], {"A": {0: 80, LAST: 100}})) as stored:
            report = await _report(stored)
            view = await _allocation(stored, "type")

        assert (report.summary.short_positions, view.short_positions) == (None, None)
        assert _slices(report.summary.allocation_by_type) == {"STOCK": (D("1000"), D("83.33")), "Liquidity": (D("200"), D("16.67"))}
        assert SHORT not in {item.name for step in report.allocation_history.type for item in step.components}

    async def test_the_history_ends_with_one_component_for_the_shorts(self, tmp_path):
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            history = (await _report(stored)).allocation_history

        for dimension in DIMENSIONS:
            before, *_rest, last = getattr(history, dimension)
            assert SHORT not in {item.name for item in before.components}, "precondition: nothing is short on the first day"
            assert [item.name for item in last.components].index(SHORT) == len(last.components) - 1, dimension
            # The cash has no country: there the slices and the shorts are 3 000 - 500
            assert (last.components[-1].amount, last.components[-1].value) == (D("-500"), D("-20") if dimension == "geography" else D("-12.5")), dimension
            assert all(item.amount >= 0 for item in last.components[:-1]), dimension
        assert history.asset[-1].components[-1].id is None

    @pytest.mark.parametrize("by", ["broker", "asset"])
    async def test_the_groups_of_the_treemap_are_the_sum_of_the_owned_rows(self, tmp_path, by):
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            await _as_etf(stored, "ETF")
            summary = (await _report(stored, by=by)).summary

        groups = {group.asset_type: (group.current_value.amount, group.gain_loss.amount, group.nav_weight_percent) for group in summary.holding_groups}
        assert groups.pop("ETF_STOCK") == (D("2000"), D("200"), D("50"))
        assert groups.pop("STOCK") == (D("1000"), D("200"), D("25"))
        assert groups == ({None: (D("3000"), D("400"), D("75"))} if by == "broker" else {}), "the broker's own group, when there are brokers"


# =============================================================================
# 2. THE FILTERED ALLOCATION
# =============================================================================


@pytest.mark.asyncio
class TestTheFilteredAllocation:
    async def test_without_a_filter(self, tmp_path):
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            await _as_etf(stored, "ETF")
            view = await _allocation(stored, "type")
            assert _shorts(stored, view.short_positions) == (D("-500"), {"SHORTED": D("-500")})

        assert (view.base, view.base_share_of_portfolio) == (D("4000"), D("100"))
        assert _tab(view) == {"ETF_STOCK": (D("2000"), D("50")), "Liquidity": (D("1500"), D("37.5")), "STOCK": (D("1000"), D("25"))}
        assert [(item.name, item.value) for item in view.allocation_by_type_family] == [("ETF", D("50")), ("Liquidity", D("37.5")), ("STOCK", D("25"))]

    async def test_etf_and_stocks_only(self, tmp_path):
        """The cash off: 2 000 and 1 000 on 2 500 are 80 and 40, never 66.7 and 33.3."""
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            await _as_etf(stored, "ETF")
            view = await _allocation(stored, "type", classes=["STOCK"])

        assert (view.base, view.outside.amount) == (D("2500"), D("1500"))
        assert _tab(view) == {"ETF_STOCK": (D("2000"), D("80")), "STOCK": (D("1000"), D("40"))}
        assert view.short_positions.total == D("-500")
        _assert_it_closes(view)

    async def test_with_the_stocks_off_their_short_is_outside_with_them(self, tmp_path):
        """An asset is left out whole: 1 000 owned and 500 short are 500 outside, and nothing is short in the selection."""
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            await _as_etf(stored, "ETF")
            view = await _allocation(stored, "type", classes=["Liquidity"], types=["ETF_STOCK"])

        assert (view.outside.amount, view.base, view.short_positions) == (D("500"), D("3500"), None)
        _assert_it_closes(view)

    async def test_the_short_excluded_by_hand(self, tmp_path):
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            view = await _allocation(stored, "asset", exclude_asset_ids=[stored.assets["SHORTED"]])

        assert (view.excluded.amount, view.base, view.short_positions) == (D("-500"), D("4500"), None)
        _assert_it_closes(view)

    async def test_an_excluded_sector_never_takes_the_short(self, tmp_path):
        """Nothing here has a sector: «Unknown» is the 3 000 owned. The short is in no sector, so it stays."""
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            view = await _allocation(stored, "sector", exclude_buckets=["Unknown"])

        assert (view.excluded.amount, view.base) == (D("3000"), D("1000"))
        assert view.short_positions.total == D("-500")
        assert _tab(view) == {"Liquidity": (D("1500"), D("150"))}
        _assert_it_closes(view)

    @pytest.mark.parametrize("dimension", DIMENSIONS)
    async def test_every_amount_has_one_place(self, tmp_path, dimension):
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            await _as_etf(stored, "ETF")
            view = await _allocation(stored, dimension)

        assert view.portfolio_total == D("4000")
        assert (view.matrix.shorts if view.matrix is not None else D("-500")) == D("-500")
        _assert_it_closes(view)


#: The same two sectors and the same two countries for the stock owned and for the one sold short.
TWO_AND_TWO = {"sector": {"Technology": "0.6", "Health Care": "0.4"}, "geography": {"USA": "0.7", "ITA": "0.3"}}


@pytest.mark.asyncio
class TestAShortInNoSectorAndNoCountry:
    async def test_the_buckets_hold_the_owned_units_only(self, tmp_path):
        """1 000 owned: 600 and 400 by sector on 4 000, 700 and 300 by country on 3 000 - 500 = 2 500."""
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            for asset in ("SHARE", "SHORTED"):
                await _classify(stored, asset, **TWO_AND_TWO)
            summary = (await _report(stored)).summary
            by_sector, by_country = await _allocation(stored, "sector"), await _allocation(stored, "geography")

        sectors = {"Technology": (D("600"), D("15")), "Health Care": (D("400"), D("10")), "Unknown": (D("2000"), D("50")), "Liquidity": (D("1500"), D("37.5"))}
        countries = {"USA": (D("700"), D("28")), "ITA": (D("300"), D("12")), "Unknown": (D("2000"), D("80"))}
        assert _slices(summary.allocation_by_sector) == _tab(by_sector) == sectors
        assert _slices(summary.allocation_by_geography) == _tab(by_country) == countries
        for view in (by_sector, by_country):
            assert view.matrix.shorts == view.short_positions.total == D("-500")
            assert {cell.key: cell.amount for cell in view.matrix.cells} == {key: amount for key, (amount, _share) in _tab(view).items()}
            _assert_it_closes(view)

    async def test_an_excluded_part_is_of_the_owned_units_only(self, tmp_path):
        """40 % of both stocks in «Other»: excluded, it takes 400 of the 1 000 owned and nothing of the 500 short."""
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            for asset in ("SHARE", "SHORTED"):
                await _classify(stored, asset, sector={"Technology": "0.6", "Other": "0.4"})
            view = await _allocation(stored, "sector", exclude_buckets=["Other"])

        assert (view.excluded.amount, view.base, view.short_positions.total) == (D("400"), D("3600"), D("-500"))
        assert (_tab(view)["Technology"][0], "Other" in _tab(view)) == (D("600"), False)
        _assert_it_closes(view)


# =============================================================================
# 3. THE SAME ASSET OWNED AT ONE BROKER AND SHORT AT ANOTHER
# =============================================================================

#: 10 bought for 800 at «main», 5 sold short for 480 at «other», now 100 each. Cash 1 200 + 1 480, net worth 3 180.
OWNED_AND_SHORT = _Book([_deposit(0, "2000"), _deposit(0, "1000", broker="other"), _buy(1, "A", "10", "800"), _sold(1, "A", "5", "480", "other")], {"A": {0: 80, 1: 90, LAST: 100}})
#: The same 10, and 10 sold short for 900.
AS_MANY_OWNED_AS_SHORT = _Book([*OWNED_AND_SHORT.rows[:3], _sold(1, "A", "10", "900", "other")], OWNED_AND_SHORT.closes)


@pytest.mark.asyncio
class TestOwnedAndShort:
    async def test_two_positions_are_two_rows(self, tmp_path):
        async with _stored(tmp_path, OWNED_AND_SHORT) as stored:
            report = await _report(stored)
            owned, short = _holding(stored, report, "A"), _holding(stored, report, "A", "other")
            shorts = _shorts(stored, report.summary.short_positions)

        assert (owned.direction, owned.current_value, owned.wac_per_unit) == ("LONG", D("1000"), D("80"))
        assert (short.direction, short.current_value, short.wac_per_unit) == ("SHORT", D("-500"), D("96"))
        assert shorts == (D("-500"), {"A": D("-500")}), "the units owned elsewhere are not taken off"
        assert _slices(report.summary.allocation_by_type)["STOCK"][0] == D("1000")

    async def test_summed_over_the_brokers_it_is_one_net_row(self, tmp_path):
        """180 gained on 800 + 480 = 1 280: +14.06 %, never +56 % of the 320 between them."""
        async with _stored(tmp_path, OWNED_AND_SHORT) as stored:
            report = await _report(stored, by="asset")
            shorts = _shorts(stored, report.summary.short_positions)
        (row,) = report.summary.holdings

        assert (row.quantity, row.current_value, row.cost_basis, row.gain_loss) == (D("5"), D("500"), D("320"), D("180"))
        assert _is(row.gain_loss_percent, "0.140625")
        assert row.annualized_return == _yearly("180", "1280", LAST - 1)
        assert (row.wac_per_unit, row.direction) == (None, "LONG")
        assert shorts == (D("-500"), {"A": D("-500")})
        assert [item.amount for item in report.summary.allocation_by_asset if item.id is not None] == [D("1000")]
        assert [(group.current_value.amount, group.gain_loss.amount) for group in report.summary.holding_groups] == [(D("1000"), D("200"))]
        (period,) = report.positions_contribution.positions
        assert (period.period_pnl, period.direction, period.is_fully_sold, period.period_pnl_percent) == (D("180"), "LONG", False, D("0.1406"))
        assert period.annualized_return == _yearly("180", "1280", LAST - 1)

    async def test_more_short_than_owned_the_net_row_is_short(self, tmp_path):
        book = _Book([*OWNED_AND_SHORT.rows[:3], _sold(1, "A", "15", "1440", "other")], OWNED_AND_SHORT.closes)
        async with _stored(tmp_path, book) as stored:
            report = await _report(stored, by="asset")

        (row,), (period,) = report.summary.holdings, report.positions_contribution.positions
        assert (row.quantity, row.current_value, row.direction, period.direction) == (D("-5"), D("-500"), "SHORT", "SHORT")

    async def test_a_net_quantity_of_zero_keeps_its_row(self, tmp_path):
        """200 gained on the 10 owned, 100 lost on the 10 short: 100 on 800 + 900."""
        async with _stored(tmp_path, AS_MANY_OWNED_AS_SHORT) as stored:
            report = await _report(stored, by="asset")
            view = await _allocation(stored, "asset")
        (row,), (period,) = report.summary.holdings, report.positions_contribution.positions

        assert (row.quantity, row.current_value, row.direction, row.wac_per_unit) == (ZERO, ZERO, "LONG", None)
        assert row.gain_loss == D("100")
        assert _is(row.gain_loss_percent, D("100") / D("1700"))
        assert (period.period_pnl, period.is_fully_sold, period.direction) == (D("100"), False, "LONG")
        assert [item.amount for item in view.slices if item.asset_id is not None] == [D("1000")]
        assert view.short_positions.total == D("-1000")
        _assert_it_closes(view)

    async def test_nothing_left_to_divide_by_gives_no_share(self, tmp_path):
        """By country the cash is aside: 1 000 owned and 1 000 short leave a base of 0. The amounts stay."""
        async with _stored(tmp_path, AS_MANY_OWNED_AS_SHORT) as stored:
            view = await _allocation(stored, "geography")

        assert view.base == ZERO
        assert _tab(view) == {"Unknown": (D("1000"), None)}
        assert (view.history[-1].components[-1].name, view.history[-1].components[-1].value) == (SHORT, None)
        _assert_it_closes(view)

    @pytest.mark.parametrize("dimension", DIMENSIONS)
    async def test_every_amount_has_one_place(self, tmp_path, dimension):
        async with _stored(tmp_path, OWNED_AND_SHORT) as stored:
            view = await _allocation(stored, dimension)

        assert view.portfolio_total == D("3180")
        assert view.short_positions.total == D("-500")
        _assert_it_closes(view)

    async def test_left_out_or_excluded_the_asset_goes_whole(self, tmp_path):
        """1 000 owned and 500 short: 500 outside, or 500 excluded, and the cash of 2 680 is the selection."""
        async with _stored(tmp_path, OWNED_AND_SHORT) as stored:
            off = await _allocation(stored, "type", classes=["Liquidity"])
            excluded = await _allocation(stored, "asset", exclude_asset_ids=[stored.assets["A"]])

        assert (off.outside.amount, off.base, off.short_positions) == (D("500"), D("2680"), None)
        assert (excluded.excluded.amount, excluded.base, excluded.short_positions) == (D("500"), D("2680"), None)
        for view in (off, excluded):
            _assert_it_closes(view)

    async def test_an_item_sums_the_short_positions_and_leaves_the_owned_one_out(self, tmp_path):
        """20 owned at 50, 10 short at one broker and 6 at another: -800, whatever is owned."""
        rows = [*(_deposit(0, "2000", broker=broker) for broker in ("main", "other", "third")), _buy(1, "A", "20", "900"), _sold(1, "A", "10", "500", "other"), _sold(2, "A", "6", "300", "third", name="more")]
        async with _stored(tmp_path, _Book(rows, {"A": {0: 45, 1: 45, LAST: 50}})) as stored:
            report = await _report(stored)
            assert _shorts(stored, report.summary.short_positions) == (D("-800"), {"A": D("-800")})

        assert [item.amount for item in report.summary.allocation_by_asset if item.id is not None] == [D("1000")]

    async def test_the_yield_on_cost_is_that_of_the_units_owned(self, tmp_path):
        """40 of dividends on the 10 units bought for 800: 5 %, with or without a short at the other broker."""
        dividend = _Row(T.DIVIDEND, 30, amount="40", asset="A", name="dividend")
        async with _stored(tmp_path, _Book([*OWNED_AND_SHORT.rows, dividend], OWNED_AND_SHORT.closes)) as stored:
            by_broker, by_asset = await _report(stored), await _report(stored, by="asset")
            owned, short = _holding(stored, by_broker, "A"), _holding(stored, by_broker, "A", "other")
        (row,) = by_asset.summary.holdings

        assert (owned.yield_on_cost.status.value, owned.yield_on_cost.value) == ("available", D("0.05"))
        assert (short.yield_on_cost.status.value, short.yield_on_cost.reason) == ("unavailable", "short_position")
        assert (row.yield_on_cost.status.value, row.yield_on_cost.value) == ("available", D("0.05"))


# =============================================================================
# 4. THE PERIOD: THE CHART AND THE PERFORMANCE ROWS
# =============================================================================


@pytest.mark.asyncio
class TestTheChartOfAShort:
    @pytest.mark.parametrize("broker", ["main", None], ids=["at-the-broker", "the-asset"])
    async def test_three_days(self, tmp_path, broker):
        """500 received is the base: -50 on day 2, +50 on day 3, when it is bought back and the line ends."""
        async with _stored(tmp_path, THREE_DAYS) as stored:
            series = await _series(stored, "A", broker, last=5)
            row = _performance(stored, await _report(stored, last=5), "A")

        assert [(point.date, point.through) for point in series.points] == [(_day(day), _day(day)) for day in (1, 2, 3)]
        assert [(point.quantity, point.pnl, point.base, point.pnl_percent) for point in series.points] == [
            (D("-10"), ZERO, D("500"), ZERO),
            (D("-10"), D("-50"), D("500"), D("-0.1")),
            (ZERO, D("50"), D("500"), D("0.1")),
        ]
        assert series.closed_on == _day(3)
        assert series.points[-1].pnl == row.period_pnl == D("50")

    async def test_an_open_short_ends_on_its_performance_row(self, tmp_path):
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            series = await _series(stored, "SHORTED", "main")
            row = _performance(stored, await _report(stored), "SHORTED")
        last = series.points[-1]

        assert (last.through, series.closed_on) == (_day(LAST), None)
        assert (last.quantity, last.market_value, last.base) == (D("-10"), D("-500"), D("480"))
        assert last.pnl == row.period_pnl == D("-20")
        assert _is(last.pnl_percent, D("-20") / D("480"))

    async def test_owned_and_short_together_are_on_both_bases(self, tmp_path):
        async with _stored(tmp_path, OWNED_AND_SHORT) as stored:
            lines = [(await _series(stored, "A", broker)).points[-1] for broker in ("main", "other", None)]
            (row,) = (await _report(stored, by="asset")).positions_contribution.positions

        assert [(point.quantity, point.pnl, point.base) for point in lines] == [(D("10"), D("200"), D("800")), (D("-5"), D("-20"), D("480")), (D("5"), D("180"), D("1280"))]
        assert _is(lines[-1].pnl_percent, "0.140625")
        assert lines[-1].pnl == row.period_pnl

    async def test_selling_more_short_adds_to_the_base_and_buying_back_takes_nothing_off(self, tmp_path):
        """500 received, then 275 for 5 more, then 5 bought back at 50: the base is 775 to the end."""
        rows = [_deposit(0, "1000"), _sold(1, "A", "10", "500"), _sold(2, "A", "5", "275", name="more"), _buy(3, "A", "5", "250", name="back")]
        async with _stored(tmp_path, _Book(rows, {"A": {0: 50, 1: 50, 2: 55, 3: 50}})) as stored:
            points = (await _series(stored, "A", "main", last=3)).points

        # Day 2: 15 to buy back at 55 are 825, on 775 received. Day 3: 25 less than 775 at 50
        assert [(point.quantity, point.base, point.pnl) for point in points] == [(D("-10"), D("500"), ZERO), (D("-15"), D("775"), D("-50")), (D("-10"), D("775"), D("25"))]


@dataclass(frozen=True)
class _Closing:
    """What a Performance row says of a closed position."""

    is_fully_sold: bool
    direction: str
    closed_by: str | None
    closed_to_broker_id: int | None


def _closing(row: AssetPeriodContribution) -> _Closing:
    return _Closing(row.is_fully_sold, row.direction, row.closed_by, row.closed_to_broker_id)


STILL_SHORT = _Closing(False, "SHORT", None, None)


@pytest.mark.asyncio
class TestThePerformanceRowOfAShort:
    async def test_opened_in_the_period_and_still_open(self, tmp_path):
        """As a position bought in the period: 20 lost on the 480 its sale brought in, for both percentages."""
        async with _stored(tmp_path, THREE_POSITIONS) as stored:
            row = _performance(stored, await _report(stored), "SHORTED")

        assert (row.period_pnl, row.period_unrealized_delta, row.period_realized_gain_loss) == (D("-20"), D("-20"), None)
        assert (row.start_value, row.end_value, row.period_pnl_percent) == (ZERO, D("-500"), D("-0.0417"))
        assert _closing(row) == STILL_SHORT
        assert row.annualized_return == _yearly("-20", "480", LAST - 1)

    async def test_bought_back(self, tmp_path):
        """Sold for 480, bought back for 450 after 39 days: 6.25 % of what the sale brought in, 76 % a year."""
        book = _Book([_deposit(0, "1000"), _sold(1, "A", "10", "480"), _buy(40, "A", "10", "450", name="back")], {"A": {0: 48, 1: 48, LAST: 50}})
        async with _stored(tmp_path, book) as stored:
            row = _performance(stored, await _report(stored), "A")

        assert (row.period_pnl, row.period_realized_gain_loss, row.end_value) == (D("30"), D("30"), ZERO)
        assert _closing(row) == _Closing(True, "SHORT", "BUY", None)
        assert row.annualized_return == _yearly("30", "480", 39)
        assert row.annualized_return == pytest.approx(D("0.76"), abs=D("0.01"))

    async def test_short_since_before_the_period(self, tmp_path):
        """Worth 500 to buy back at the start and 600 at the end: 100 lost on 500."""
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _sold(1, "A", "10", "480")], {"A": {0: 48, 1: 48, 10: 50, LAST: 60}})) as stored:
            row = _performance(stored, await _report(stored, first=20), "A")

        assert (row.start_value, row.end_value, row.period_pnl) == (D("-500"), D("-600"), D("-100"))
        assert row.period_pnl_percent == D("-0.2")
        assert row.annualized_return == _yearly("-100", "500", LAST - 20)

    async def test_a_sale_that_closes_a_position_and_opens_a_short(self, tmp_path):
        """4 bought for 160; 10 sold for 500. The 4 made 200 - 160 = 40; the 6 owed, sold at 50, cost 55 now: -30."""
        book = _Book([_deposit(0, "1000"), _buy(1, "A", "4", "160"), _sold(10, "A", "10", "500")], {"A": {0: 40, 1: 40, LAST: 55}})
        async with _stored(tmp_path, book) as stored:
            report = await _report(stored)
            holding, row = _holding(stored, report, "A"), _performance(stored, report, "A")

        assert (holding.quantity, holding.wac_per_unit, holding.cost_basis, holding.gain_loss) == (D("-6"), D("50"), D("-300"), D("-30"))
        assert (holding.oldest_open_lot_date, row.oldest_open_lot_date) == (_day(10), _day(10))
        assert (row.period_realized_gain_loss, row.period_unrealized_delta, row.period_pnl) == (D("40"), D("-30"), D("10"))
        assert _closing(row) == STILL_SHORT

    async def test_a_purchase_that_closes_a_short_and_opens_a_position(self, tmp_path):
        """10 sold for 500; 14 bought for 630. The 10 owed made 500 - 450 = 50; the 4 owned, bought at 45, are worth 55: 40."""
        book = _Book([_deposit(0, "1000"), _sold(1, "A", "10", "500"), _buy(10, "A", "14", "630")], {"A": {0: 50, 1: 50, LAST: 55}})
        async with _stored(tmp_path, book) as stored:
            report = await _report(stored)
            holding, row = _holding(stored, report, "A"), _performance(stored, report, "A")

        assert (holding.quantity, holding.wac_per_unit, holding.cost_basis, holding.direction) == (D("4"), D("45"), D("180"), "LONG")
        assert holding.oldest_open_lot_date == _day(10)
        assert (row.period_realized_gain_loss, row.period_unrealized_delta, row.period_pnl) == (D("50"), D("40"), D("90"))
        assert _closing(row) == _Closing(False, "LONG", None, None)
        assert report.summary.short_positions is None

    async def test_a_sale_entered_before_the_purchase_of_the_same_day_is_no_short(self, tmp_path):
        """10 sold for 520 and 10 bought for 500 on day 1, the sale written first: 20 made on units owned that day."""
        book = _Book([_deposit(0, "1000"), _sold(1, "A", "10", "520"), _buy(1, "A", "10", "500")], {"A": {0: 50, 1: 50, LAST: 55}})
        async with _stored(tmp_path, book) as stored:
            assert stored.rows["sale"].id < stored.rows["purchase"].id, "precondition: the sale was entered first"
            report = await _report(stored)
            row = _performance(stored, report, "A")

        assert (report.summary.holdings, report.summary.net_worth.amount) == ([], D("1020"))
        assert row.period_pnl == D("20")
        assert _closing(row) == _Closing(True, "LONG", "SELL", None)

    async def test_a_reward_that_closes_a_short_has_no_word_of_its_own(self, tmp_path):
        book = _Book([_deposit(0, "1000"), _sold(1, "A", "10", "500"), _Row(T.REWARD, 10, "10", asset="A", name="reward")], {"A": {0: 50, 1: 50, LAST: 55}})
        async with _stored(tmp_path, book) as stored:
            report = await _report(stored)
            row = _performance(stored, report, "A")

        assert report.summary.holdings == []
        assert _closing(row) == _Closing(True, "SHORT", None, None)


# 1 000 at each broker. The asset costs 20 a unit in the books, is worth 22 on day 1, 24 on day 40 and 25 on the last day.
TWO_ACCOUNTS = (_deposit(0, "1000"), _deposit(0, "1000", broker="other"))
TRANSFER_CLOSES = {"A": {0: 22, 1: 22, 20: 23, 40: 24, LAST: 25}}
#: 10 units leave a broker that owns none.
OPENED_BY_A_TRANSFER = _Book([*TWO_ACCOUNTS, *_sent("10", "20", 1)], TRANSFER_CLOSES)
#: The same, bought back at 24.
OPENED_BY_A_TRANSFER_THEN_BOUGHT_BACK = _Book([*OPENED_BY_A_TRANSFER.rows, _buy(40, "A", "10", "240", name="back")], TRANSFER_CLOSES)
#: Sold short at 22, closed by the 10 units that arrive from the other broker, which had bought them at 20.
CLOSED_BY_A_TRANSFER = _Book([*TWO_ACCOUNTS, _buy(0, "A", "10", "200", broker="other"), _sold(1, "A", "10", "220"), *_sent("10", "20", 40, sender="other", receiver="main")], TRANSFER_CLOSES)
#: 4 owned, bought at 20, and 10 leave: 6 of them are owed.
PART_OWNED = _Book([*TWO_ACCOUNTS, _buy(0, "A", "4", "80"), *_sent("10", "20", 1)], TRANSFER_CLOSES)


@pytest.mark.asyncio
class TestAShortAndATransfer:
    @pytest.mark.parametrize(
        ("book", "main", "other", "net_worth"),
        [
            # Each side from the value on arrival, 220, to 250
            pytest.param(OPENED_BY_A_TRANSFER, "-30", "30", "2000", id="opened"),
            # From 220 to the 240 paid
            pytest.param(OPENED_BY_A_TRANSFER_THEN_BOUGHT_BACK, "-20", "30", "2010", id="opened-then-bought-back"),
            # Sold for 220, closed by units worth 240; which the other broker had bought for 200
            pytest.param(CLOSED_BY_A_TRANSFER, "-20", "40", "2020", id="closed"),
            # The 4 owned from 80 to 88, the 6 owed from 132 to 150: 8 - 18
            pytest.param(PART_OWNED, "-10", "30", "2020", id="part-owned"),
        ],
    )
    async def test_each_broker_answers_for_its_own_days_and_the_rows_add_up(self, tmp_path, book, main, other, net_worth):
        async with _stored(tmp_path, book) as stored:
            report = await _report(stored)
            rows = [_performance(stored, report, "A", broker) for broker in ("main", "other")]
            lines = [(await _series(stored, "A", broker)).points[-1].pnl for broker in ("main", "other")]
        summary = report.summary

        assert summary.net_worth.amount == D(net_worth)
        assert [row.period_pnl for row in rows] == lines == [D(main), D(other)]
        assert sum((row.period_pnl for row in rows), D("2000")) == D(net_worth), "what was put in, and every row's result"
        assert sum((row.period_unrealized_delta for row in rows), ZERO) == summary.period_unrealized_gain_loss_delta.amount

    async def test_opened_by_a_transfer(self, tmp_path):
        """Sender and receiver are each on 220, the value on arrival; the sender read alone is on the 200 the units cost."""
        async with _stored(tmp_path, OPENED_BY_A_TRANSFER) as stored:
            whole, alone = await _report(stored), await _report(stored, "main")
            sender, receiver, by_itself = _performance(stored, whole, "A"), _performance(stored, whole, "A", "other"), _performance(stored, alone, "A")
            holding = _holding(stored, whole, "A")
            bases = [(await _series(stored, "A", broker)).points[-1].base for broker in ("main", "other")]

        assert (holding.quantity, holding.cost_basis, holding.current_value, holding.gain_loss) == (D("-10"), D("-200"), D("-250"), D("-50"))
        assert _closing(sender) == _closing(by_itself) == STILL_SHORT
        assert bases == [D("220"), D("220")]
        assert sender.annualized_return == _yearly("-30", "220", LAST - 1)
        assert receiver.annualized_return == _yearly("30", "220", LAST - 1)
        assert (by_itself.period_pnl, alone.summary.net_worth.amount) == (D("-50"), D("750"))
        assert by_itself.annualized_return == _yearly("-50", "200", LAST - 1)

    async def test_opened_by_a_transfer_then_bought_back(self, tmp_path):
        """39 days, from 220 to 240."""
        async with _stored(tmp_path, OPENED_BY_A_TRANSFER_THEN_BOUGHT_BACK) as stored:
            row = _performance(stored, await _report(stored), "A")

        assert _closing(row) == _Closing(True, "SHORT", "BUY", None)
        assert row.annualized_return == _yearly("-20", "220", 39)

    async def test_closed_by_a_transfer(self, tmp_path):
        """The units that arrive close the short and go nowhere: the row names no broker. The one that sent them does."""
        async with _stored(tmp_path, CLOSED_BY_A_TRANSFER) as stored:
            report = await _report(stored)
            closed, sender = _performance(stored, report, "A"), _performance(stored, report, "A", "other")
            main = stored.brokers["main"]

        assert (report.summary.holdings, report.summary.short_positions) == ([], None)
        assert _closing(closed) == _Closing(True, "SHORT", "TRANSFER", None)
        assert _closing(sender) == _Closing(True, "LONG", "TRANSFER", main)
        assert closed.period_realized_gain_loss == D("20"), "220 received, 200 of cost brought in"
        assert closed.annualized_return == _yearly("-20", "220", 39)


# =============================================================================
# 5. WHAT NOBODY KNOWS
# =============================================================================


def _units_out(asset: str) -> _Row:
    """10 units out of a broker that owns none, without a price nor a cost."""
    return _Row(T.ADJUSTMENT, 1, "-10", asset=asset, name=f"{asset} out")


@pytest.mark.asyncio
class TestAShortWithoutAValue:
    async def test_its_item_and_the_total_are_unknown(self, tmp_path):
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _units_out("A")])) as stored:
            report = await _report(stored)
            view, without_stocks = await _allocation(stored, "type"), await _allocation(stored, "type", classes=["Liquidity"])
            assert _shorts(stored, report.summary.short_positions) == (None, {"A": None})
            assert _shorts(stored, view.short_positions) == (None, {"A": None})
            assert [asset.asset_id for asset in report.summary.missing_price_assets] == [stored.assets["A"]]
            row = _holding(stored, report, "A")

        assert (row.direction, row.quantity, row.current_value, row.gain_loss_percent) == ("SHORT", D("-10"), None, None)
        assert view.short_positions.items[0].name == row.asset_name
        assert without_stocks.short_positions is None, "its class is off"
        _assert_it_closes(view)

    async def test_beside_one_with_a_value_only_the_total_is_unknown(self, tmp_path):
        """Never a total of the known ones alone."""
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _units_out("A"), _sold(1, "B", "10", "480")], {"B": {0: 48, 1: 48, LAST: 50}})) as stored:
            report, view = await _report(stored), await _allocation(stored, "type")
            unknown = (None, {"B": D("-500"), "A": None})
            assert _shorts(stored, report.summary.short_positions) == unknown
            assert _shorts(stored, view.short_positions) == unknown

            only_b = await _allocation(stored, "type", exclude_asset_ids=[stored.assets["A"]])
            assert _shorts(stored, only_b.short_positions) == (D("-500"), {"B": D("-500")}), "the unknown one excluded by hand"


# =============================================================================
# 6. OTHER READERS
# =============================================================================


@pytest.mark.asyncio
class TestTheAssetList:
    @staticmethod
    async def _held(stored: _Stored, user_id: int | None = None) -> dict[str, tuple[bool, bool]]:
        """Asset -> (held by me, held by others)."""
        listed: list[FAinfoResponse] = await AssetCRUDService.list_assets(FAAinfoFiltersRequest(), stored.db, user_id=user_id or stored.user_id)
        rows = {row.id: row for row in listed}
        return {name: (rows[asset_id].held_by_me, rows[asset_id].held_by_others) for name, asset_id in stored.assets.items()}

    async def test_a_short_is_held(self, tmp_path):
        rows = [
            _deposit(0, "5000"),
            _deposit(0, "5000", broker="other"),
            _sold(1, "SHORTED", "10", "480"),
            _sold(1, "CLOSED", "10", "500", name="to close"),
            _buy(3, "CLOSED", "10", "450", name="back"),
            _buy(1, "BOTH", "10", "800"),
            _sold(1, "BOTH", "10", "900", "other", name="as many"),
        ]
        async with _stored(tmp_path, _Book(rows, {"NEVER": {0: 10}})) as stored:
            mine = await self._held(stored)
            somebody_else = await self._held(stored, user_id=stored.user_id + 1)

        assert mine == {"SHORTED": (True, False), "BOTH": (True, False), "CLOSED": (False, False), "NEVER": (False, False)}
        assert somebody_else == {"SHORTED": (False, True), "BOTH": (False, True), "CLOSED": (False, False), "NEVER": (False, False)}


#: The last day of the exported books
EXPORT_LAST = 90


async def _no_holidays() -> frozenset[date]:
    return frozenset()


@pytest.mark.asyncio
class TestTheAiExports:
    """With a short open every export can be built. What the texts say of it is not looked at here."""

    @pytest.mark.parametrize("domain", ["portfolio", "broker", "asset", "fx"])
    async def test_every_selection_builds_whole(self, tmp_path, monkeypatch, domain):
        """A part of an export that is not required and fails is left out, with only a warning in the log. So: no such warning,
        and the same sections as the export of a book where the units sold short are owned."""
        for module in ("assets.price_query", "risk.portfolio_track", "risk.scope", "ai_export.components.technical_shared.price_series"):
            monkeypatch.setattr(importlib.import_module(f"backend.app.services.{module}"), "ensure_market_holidays", _no_holidays)
        built = {}
        for name in ("short", "owned"):
            directory = tmp_path / name
            directory.mkdir()
            async with _stored(directory, _exported_book(name)) as stored:
                stored.db.add_all(FxRate(date=_day(day), base="EUR", quote="USD", rate=D("1.25"), source="TEST") for day in range(-400, EXPORT_LAST + 1))
                await stored.db.commit()
                service = AiExportSnapshotService(stored.db)
                for selection in _selections(service, domain):
                    with capture_logs() as log:
                        response = await service.build_snapshot(stored.user_id, _export_request(service, stored, domain, selection))
                    assert [line for line in log if line["log_level"] in ("warning", "error")] == [], (name, selection)
                    built.setdefault(name, {})[selection] = {section.component_id for section in response.sections}
        assert built["owned"] and all(built["owned"].values()), "precondition: the domain has something to export"
        assert built["short"] == built["owned"]


def _exported_book(name: str) -> _Book:
    """10 of A, in dollars, short or owned at «main», and 4 of them owned at «other»; 20 of B owned at «main»."""
    closes = {asset: {day: round(price * (1 + 0.0004 * day + 0.01 * math.sin(day * pace)), 2) for day in range(-400, EXPORT_LAST + 1) if _day(day).weekday() < 5} for asset, price, pace in (("A", 50, 0.9), ("B", 100, 0.7))}
    cash = [_deposit(0, "10000", broker=broker, currency=currency) for broker in ("main", "other") for currency in ("EUR", "USD")]
    moved = _Row(T.SELL, 1, "-10", "500", "A", name="A main", currency="USD") if name == "short" else _buy(1, "A", "10", "500", name="A main", currency="USD")
    return _Book([*cash, moved, _buy(1, "A", "4", "200", name="A other", broker="other", currency="USD"), _buy(1, "B", "20", "2000", name="B main")], closes, currencies={"A": "USD"})


def _selections(service: AiExportSnapshotService, domain: str) -> list[str]:
    """Every dataset a user can ask for and every analysis of a domain, which read the other datasets."""
    datasets = [spec.dataset_id for spec in service.dataset_registry if spec.domain.value == domain and spec.visibility is CatalogVisibility.PUBLIC]
    return datasets + [spec.analysis_id for spec in service.analysis_registry if spec.domain.value == domain]


def _export_request(service: AiExportSnapshotService, stored: _Stored, domain: str, selection: str):
    asked = {
        "domain": domain,
        "selection": _selection(service, selection),
        "detail_level": AiExportDetailLevel.STANDARD,
        "period": {"start": _day(0), "end": _day(EXPORT_LAST)},
        "target_currency": "EUR",
        "expected_catalog_version": AI_EXPORT_CATALOG_VERSION,
    }
    if domain == "portfolio":
        return AiExportPortfolioSnapshotRequest(**asked)
    if domain == "broker":
        return AiExportBrokerSnapshotRequest(broker_id=stored.brokers["main"], **asked)
    if domain == "asset":
        return AiExportAssetSnapshotRequest(asset_id=stored.assets["A"], **asked)
    return AiExportFxSnapshotRequest(base_currency="USD", quote_currency="EUR", **asked)
