"""What the AI Exports say of a position sold short (SH-6), through ``AiExportSnapshotService`` on a stored book.

A short is a debt: units sold without owning them. The rules:

1. a row says its ``direction`` as soon as its table holds a short, and then every row of the table says it;
2. the slices by currency count only what is owned and divide by the net value of the positions, shorts included; what is
   sold short stands apart, in ``short_positions``;
3. the lots of an asset owned and sold short are two summary rows, and the residual cost of the short is subtracted. The
   amounts no lot could carry are told once;
4. the return of an asset over its brokers divides by the sizes of their start values, plus what entered (rule 9);
5. a short without a value is unknown there, and in no slice;
6. the texts that explain a short are there when a row they speak of is one, also closed inside the period. Their wording is
   not looked at;
7. without a short every one of these fields is None, and the prompt says nothing of them (the renderer's half is in
   ``snapshotDataRendererShorts.test.ts``);
8. the risk on today's holdings says that a short is open, as unavailable and never as failed;
9. the return of an asset over its brokers is on what entered the asset: a transfer between them counts once. It is the
   figure of the asset's one row over its brokers, «Global» on the Dashboard.

Invented numbers, every expected figure worked out by hand from the rows of the book. The period of the exports goes from day
0 to day 90; the books start before it. A field that is not in the payload reads as ``ABSENT``, never as None.

Isolation: PURE. No lane database, no server, no network: a private SQLite file per test under ``tmp_path``, with the books,
the emptied caches and the stubbed holidays of ``test_portfolio_twrr_new_money.py``.

Runs in ``./dev.py test services ai-export``.
"""

from __future__ import annotations

import importlib
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from backend.app.db.models import Broker, FxRate
from backend.app.schemas.common import OpenDateRangeModel
from backend.app.schemas.portfolio.report import PortfolioReportQuery
from backend.app.services.ai_export.runtime_service import AiExportSnapshotService
from backend.app.services.portfolio import report as report_module
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_portfolio_short_rows import EXPORT_LAST, _export_request, _no_holidays, _sent, _sold, _units_out
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _day, _deposit, _Row, _Stored, _stored

# Both run around every test here too
_empty_caches = books._empty_caches
_no_holiday_build = books._no_holiday_build

D = Decimal
T = books.T
ABSENT = "not in the payload"

#: The analysis that carries every component of the portfolio looked at here, and the datasets of the other domains
SELECTIONS = {"portfolio": "portfolio.market_regime", "broker": "broker.overview_and_history", "asset": "asset.position_and_history", "fx": "fx.market_and_exposure"}

#: component -> the table whose rows have a direction
ROWS = {
    "portfolio.positions": "positions",
    "portfolio.performance": "contributors",
    "portfolio.fifo_summary": "assets",
    "broker.positions": "positions",
    "broker.performance": "contributors",
    "broker.fifo_summary": "assets",
    "asset.position_scope": "brokers",
    "asset.positions_by_broker": "positions",
    "asset.cost_value_pl": "brokers",
    "asset.performance": "brokers",
    "asset.lot_detail": "lots",
}
#: component -> its own fields about shorts
FIELDS = {
    "portfolio.allocations_cash": ("short_positions", "short_positions_semantics"),
    "portfolio.fifo_summary": ("short_lots_semantics",),
    "broker.concentration_context": ("short_positions", "short_positions_semantics"),
    "broker.fifo_summary": ("short_lots_semantics",),
    "asset.position_scope": ("short_positions_semantics",),
    "asset.lot_detail": ("short_lots_semantics",),
}
#: domain -> the component with the allocations, and its slices by currency
ALLOCATIONS = {"portfolio": ("portfolio.allocations_cash", "by_currency"), "broker": ("broker.concentration_context", "allocation_by_currency")}
#: Every name a short adds, except ``direction``, which other tables have had all along
SHORT_NAMES = {"short_positions", "short_positions_semantics", "short_lots_semantics", "short_position_count"}

Sections = dict[str, dict]
portfolio_and_broker = pytest.mark.parametrize("domain", ["portfolio", "broker"])


# =============================================================================
# THE EXPORT, AND WHAT IS READ FROM IT
# =============================================================================


@pytest.fixture(autouse=True)
def _no_holidays_anywhere(monkeypatch) -> None:
    for module in ("assets.price_query", "risk.portfolio_track", "risk.scope", "ai_export.components.technical_shared.price_series"):
        monkeypatch.setattr(importlib.import_module(f"backend.app.services.{module}"), "ensure_market_holidays", _no_holidays)


@asynccontextmanager
async def _exported(tmp_path: Path, book: _Book) -> AsyncIterator[_Stored]:
    """The book, at brokers that allow a sale short (else its lots cannot be rebuilt), with 1.25 USD per EUR on every day."""
    async with _stored(tmp_path, book) as stored:
        for broker_id in stored.brokers.values():
            (await stored.db.get(Broker, broker_id)).allow_asset_shorting = True
        stored.db.add_all(FxRate(date=_day(day), base="EUR", quote="USD", rate=D("1.25"), source="TEST") for day in range(-400, EXPORT_LAST + 1))
        await stored.db.commit()
        yield stored


async def _export(stored: _Stored, domain: str, *, broker: str = "main", asset: str = "A") -> Sections:
    """The payloads of an export by component."""
    service = AiExportSnapshotService(stored.db)
    # The request takes the broker called «main» and the asset called «A»: here they are the ones asked for
    asked = replace(stored, brokers={"main": stored.brokers[broker]}, assets={"A": stored.assets.get(asset)})
    request = _export_request(service, asked, domain, SELECTIONS[domain])
    response = await service.build_snapshot(stored.user_id, request)
    sections = {section.component_id: section.payload for section in response.sections}
    missing = {component for component in {*ROWS, *FIELDS} if component.startswith(f"{domain}.")} - sections.keys()
    assert not missing, "precondition: an optional part that fails is left out without a word"
    return sections


def _directions(sections: Sections, component: str) -> list[str | None]:
    return [row.get("direction", ABSENT) for row in sections[component][ROWS[component]]]


def _every_direction(sections: Sections) -> dict[str, list[str | None]]:
    return {component: _directions(sections, component) for component in ROWS if component in sections}


def _coverage(sections: Sections, domain: str) -> dict:
    return sections[ALLOCATIONS[domain][0]]["currency_coverage"]


def _is_there(sections: Sections, component: str, field: str) -> bool:
    """Whether a text about shorts is there. It names the direction it explains; nothing else of it is pinned."""
    text = sections[component].get(field, ABSENT)
    assert text != ABSENT, f"{component} has the field {field}"
    assert text is None or "SHORT" in text
    return text is not None


def _amount(money: dict | None) -> Decimal | None:
    if money is None:
        return None
    assert money["code"] == "EUR"
    return D(money["amount"])


def _both(pair: dict | None) -> Decimal | int | None:
    """A FIFO and LIFO pair whose sides are equal in every book here, as the one value it is."""
    assert pair is not None and pair["fifo"] == pair["lifo"]
    return D(pair["fifo"]) if isinstance(pair["fifo"], str) else pair["fifo"]


def _slices(sections: Sections, domain: str) -> dict[str | None, tuple[Decimal, Decimal | None, int]]:
    """currency -> (amount, percent, positions)."""
    component, field = ALLOCATIONS[domain]
    return {item["currency"]: (_amount(item["amount"]), None if item["percent"] is None else D(item["percent"]), item["position_count"]) for item in sections[component][field]}


def _shorts(stored: _Stored, sections: Sections, domain: str) -> tuple[Decimal | None, dict[str, Decimal | None]] | str | None:
    """``short_positions`` as (total, asset -> value)."""
    shorts = sections[ALLOCATIONS[domain][0]].get("short_positions", ABSENT)
    if shorts is None or shorts == ABSENT:
        return shorts
    names = {asset_id: name for name, asset_id in stored.assets.items()}
    for item in shorts["items"]:
        assert item["asset_name"].startswith(f"{names[item['asset_id']]} "), "the name of the asset beside its id"
    return _amount(shorts["total"]), {names[item["asset_id"]]: _amount(item["value"]) for item in shorts["items"]}


def _lots(stored: _Stored, sections: Sections, domain: str) -> list[tuple[str, str | None, dict]]:
    """The rows of the lot summary, in their order, as (asset, direction, row)."""
    names = {asset_id: name for name, asset_id in stored.assets.items()}
    payload = sections[f"{domain}.fifo_summary"]
    assert payload["failed_lot_reconstructions"] == [], "precondition: every lot could be rebuilt"
    return [(names[row["asset_id"]], row.get("direction", ABSENT), row) for row in payload["assets"]]


def _names_in(value: object) -> Iterator[str]:
    """Every name of ``SHORT_NAMES`` that carries something, at any depth."""
    if isinstance(value, dict):
        for name, nested in value.items():
            if name in SHORT_NAMES and nested is not None:
                yield name
            yield from _names_in(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from _names_in(nested)


# =============================================================================
# 1. AN ETF, A STOCK AND A SHORT
# =============================================================================

#: 20 of an ETF bought for 1 800, 10 of a stock for 800, 10 of another sold short for 480; now worth 2 000, 1 000 and -500.
#: Cash 3 620 - 1 800 - 800 + 480 = 1 500. Net worth 4 000, of which 2 500 in positions.
THREE_POSITIONS = _Book(
    [_deposit(-30, "3620"), _buy(-20, "ETF", "20", "1800", name="etf"), _buy(-20, "SHARE", "10", "800", name="share"), _sold(-20, "SHORTED", "10", "480")],
    {"ETF": {-20: 90, EXPORT_LAST: 100}, "SHARE": {-20: 80, EXPORT_LAST: 100}, "SHORTED": {-20: 48, EXPORT_LAST: 50}},
)
#: The same, the short in dollars: sold for 600 USD, now 62.50 USD each. In euro nothing changes.
SHORT_IN_DOLLARS = _Book([*THREE_POSITIONS.rows[:3], _sold(-20, "SHORTED", "10", "600")], {**THREE_POSITIONS.closes, "SHORTED": {-20: 60, EXPORT_LAST: 62.5}}, currencies={"SHORTED": "USD"})


@pytest.mark.asyncio
@portfolio_and_broker
class TestThreePositions:
    async def test_the_slice_is_what_is_owned_on_the_net_value(self, tmp_path, domain):
        """3 000 owned on 3 000 - 500: 120 %, never 100 % of the 2 500 left."""
        async with _exported(tmp_path, THREE_POSITIONS) as stored:
            sections = await _export(stored, domain)
            shorts = _shorts(stored, sections, domain)

        assert _slices(sections, domain) == {"EUR": (D("3000"), D("120"), 2)}
        assert shorts == (D("-500"), {"SHORTED": D("-500")})

    async def test_the_coverage_is_of_what_is_owned(self, tmp_path, domain):
        async with _exported(tmp_path, THREE_POSITIONS) as stored:
            coverage = _coverage(await _export(stored, domain), domain)

        assert [_amount(coverage[name]) for name in ("valued_market_value", "covered_market_value", "unknown_market_value")] == [D("3000"), D("3000"), D("0")]
        assert (coverage["position_count"], coverage["covered_position_count"], coverage["unknown_position_count"]) == (2, 2, 0)
        assert coverage.get("short_position_count", ABSENT) == 1

    async def test_a_short_in_another_currency_makes_no_slice(self, tmp_path, domain):
        """The asset owes dollars and none is owned: a slice of -500 would read as a currency held."""
        async with _exported(tmp_path, SHORT_IN_DOLLARS) as stored:
            sections = await _export(stored, domain)
            shorts = _shorts(stored, sections, domain)

        assert _slices(sections, domain) == {"EUR": (D("3000"), D("120"), 2)}
        assert shorts == (D("-500"), {"SHORTED": D("-500")})

    async def test_the_concentration_counts_the_short_by_its_size(self, tmp_path, domain):
        """50, 25 and 12.5 % of the net worth: 2 500 + 625 + 156.25."""
        async with _exported(tmp_path, THREE_POSITIONS) as stored:
            payload = (await _export(stored, domain))[ALLOCATIONS[domain][0]]

        assert payload["position_count"] == 3
        assert D(payload["largest_position_weight_percent"]) == D("50")
        assert D(payload["herfindahl_index_points"]) == D("3281.25")

    async def test_the_residual_cost_of_the_lots_is_the_open_cost(self, tmp_path, domain):
        """1 800 + 800 - 480 = 2 120, never 3 080."""
        async with _exported(tmp_path, THREE_POSITIONS) as stored:
            sections = await _export(stored, domain)
            rows = _lots(stored, sections, domain)
        payload = sections[f"{domain}.fifo_summary"]

        assert _amount(sections[f"{domain}.summary"]["open_cost_basis"]) == D("2120"), "precondition: what the summary says"
        assert _both(payload["total_residual_cost_basis"]) == D("2120")
        assert (payload["asset_count"], _both(payload["total_open_lots"])) == (3, 3)
        # The row of the short gives sizes: only the total takes them off
        assert {(asset, direction, _both(row["residual_cost_basis"])) for asset, direction, row in rows} == {("ETF", "LONG", D("1800")), ("SHARE", "LONG", D("800")), ("SHORTED", "SHORT", D("480"))}

    async def test_every_row_says_its_direction_and_the_texts_are_there(self, tmp_path, domain):
        async with _exported(tmp_path, THREE_POSITIONS) as stored:
            sections = await _export(stored, domain)
            directions = {stored.assets["ETF"]: "LONG", stored.assets["SHARE"]: "LONG", stored.assets["SHORTED"]: "SHORT"}

        for component in (f"{domain}.positions", f"{domain}.performance"):
            assert {row["asset_id"]: row.get("direction", ABSENT) for row in sections[component][ROWS[component]]} == directions, component
        assert _is_there(sections, ALLOCATIONS[domain][0], "short_positions_semantics")
        assert _is_there(sections, f"{domain}.fifo_summary", "short_lots_semantics")


@pytest.mark.asyncio
async def test_the_export_of_an_owned_asset_says_nothing_of_the_short_of_another(tmp_path):
    """The export of an asset reads the whole portfolio, where a short is open. Only the rows of the asset count."""
    async with _exported(tmp_path, THREE_POSITIONS) as stored:
        of_the_etf, of_the_short = await _export(stored, "asset", asset="ETF"), await _export(stored, "asset", asset="SHORTED")

    assert _every_direction(of_the_short) == {component: ["SHORT"] for component in ROWS if component.startswith("asset.")}, "precondition: a short is open"
    assert _every_direction(of_the_etf) == {component: [None] for component in ROWS if component.startswith("asset.")}
    assert not _is_there(of_the_etf, "asset.position_scope", "short_positions_semantics")
    assert not _is_there(of_the_etf, "asset.lot_detail", "short_lots_semantics")


# =============================================================================
# 2. THE SAME ASSET OWNED AT ONE BROKER AND SOLD SHORT AT ANOTHER
# =============================================================================

#: 7 of dividends before the first lot, which none can carry; 10 bought for 900 at «main», 5 sold short for 480 at «other».
#: Worth 100 each when the period starts and 110 when it ends.
OWNED_AND_SHORT = _Book(
    [
        _deposit(-30, "5000"),
        _deposit(-30, "5000", broker="other"),
        _Row(T.DIVIDEND, -25, amount="7", asset="A", name="dividend"),
        _buy(-20, "A", "10", "900"),
        _sold(-19, "A", "5", "480", "other"),
    ],
    {"A": {-20: 100, 0: 100, EXPORT_LAST: 110}},
)
#: The same, and as many sold short as are owned.
AS_MANY = _Book([*OWNED_AND_SHORT.rows[:4], _sold(-19, "A", "10", "960", "other")], OWNED_AND_SHORT.closes)
#: The same units, the sale first and at the first broker: the short is the older lot.
SHORT_BEFORE_OWNED = _Book([*OWNED_AND_SHORT.rows[:3], _sold(-20, "A", "5", "480"), _buy(-19, "A", "10", "900", broker="other")], OWNED_AND_SHORT.closes)
#: 4 bought, and 10 sold on day 10 at the same broker: the 4 owned and 6 more. The first lot is closed inside the period.
SOLD_PAST_ZERO = _Book([_deposit(-30, "5000"), _buy(-20, "A", "4", "360"), _sold(10, "A", "10", "1000")], OWNED_AND_SHORT.closes)


@pytest.mark.asyncio
class TestOwnedAndShort:
    @pytest.mark.parametrize(
        ("book", "start", "pnl", "percent"),
        [
            # 100 gained on 1 000 and 50 lost on 500: 50 on 1 500, never on the 500 between them
            pytest.param(OWNED_AND_SHORT, "500", "50", "0.0333", id="more-owned"),
            # 100 gained and 100 lost on 1 000 each: 0 on 2 000. The 0 between them would give no percentage
            pytest.param(AS_MANY, "0", "0", "0", id="as-many-short"),
        ],
    )
    async def test_the_return_is_on_the_sizes_of_both_start_values(self, tmp_path, book, start, pnl, percent):
        async with _exported(tmp_path, book) as stored:
            payload = (await _export(stored, "asset"))["asset.performance"]

        assert (D(payload["total_start_value"]), D(payload["total_period_pnl"])) == (D(start), D(pnl)), "the start value keeps its sign"
        assert payload["total_period_pnl_percent"] is not None
        assert D(payload["total_period_pnl_percent"]) == D(percent)

    @pytest.mark.parametrize(
        ("left", "arrived", "pnl", "percent"),
        [
            # 1 000 at the start + the 500: on the start values alone it would be 15 %, on the two rows' own bases 6 %
            pytest.param(10, 12, "150", "0.1", id="moved-inside-the-period"),
            # In no start value: in at the 900 they cost, with the 500. The gain before the period, 100, is in the result
            pytest.param(-3, 3, "250", "0.1786", id="in-transit-at-the-start"),
        ],
    )
    async def test_the_asset_s_return_is_that_of_its_one_row_over_the_brokers(self, tmp_path, monkeypatch, left, arrived, pnl, percent):
        """10 bought for 900 at «main», 5 for 500 at «other» on day 5, and the 10 sent there."""
        leaves, arrives = _sent("10", "90", left)
        rows = [_deposit(-30, "5000"), _deposit(-30, "5000", broker="other"), _buy(-20, "A", "10", "900"), _buy(5, "A", "5", "500", broker="other"), leaves, replace(arrives, day=arrived)]
        async with _exported(tmp_path, _Book(rows, OWNED_AND_SHORT.closes)) as stored:
            payload = (await _export(stored, "asset"))["asset.performance"]
            hits: list[bool] = []
            read = report_module._portfolio_l2_cache.get
            monkeypatch.setattr(report_module._portfolio_l2_cache, "get", lambda key: (found := read(key), hits.append(found[1]))[0])
            again = (await _export(stored, "asset"))["asset.performance"]
            query = PortfolioReportQuery(
                broker_ids=list(stored.brokers.values()),
                date_range=OpenDateRangeModel(start=_day(0), end=_day(EXPORT_LAST)),
                target_currency="EUR",
                include_positions_contribution=True,
                group_by="asset",
            )
            [row] = (await PortfolioService(stored.db).get_report(stored.user_id, query)).positions_contribution.positions

        assert D(payload["total_period_pnl"]) == row.period_pnl == D(pnl), "precondition: the figures of the book"
        assert D(payload["total_period_pnl_percent"]) == row.period_pnl_percent == D(percent)
        assert True in hits[:-1], "precondition: the second export read a report from the cache"
        assert again == payload, "the same from the cache, though the rows' base is in no answer"

    async def test_every_row_of_the_asset_says_its_direction(self, tmp_path):
        async with _exported(tmp_path, OWNED_AND_SHORT) as stored:
            sections = await _export(stored, "asset")

        assert _every_direction(sections) == {component: ["LONG", "SHORT"] for component in ROWS if component.startswith("asset.")}
        assert _is_there(sections, "asset.position_scope", "short_positions_semantics")
        assert _is_there(sections, "asset.lot_detail", "short_lots_semantics")

    async def test_the_lots_are_two_rows_of_one_asset(self, tmp_path):
        async with _exported(tmp_path, OWNED_AND_SHORT) as stored:
            sections = await _export(stored, "portfolio")
            rows = _lots(stored, sections, "portfolio")
        payload = sections["portfolio.fifo_summary"]

        assert [(asset, direction) for asset, direction, _row in rows] == [("A", "LONG"), ("A", "SHORT")]
        figures = [(D(row["original_quantity"]), _amount(row["original_cost"]), _both(row["residual_cost_basis"]), _both(row["open_value"]), _both(row["unrealized_pnl"])) for *_name, row in rows]
        assert figures == [(D("10"), D("900"), D("900"), D("1100"), D("200")), (D("5"), D("480"), D("480"), D("550"), D("-70"))]
        assert (payload["asset_count"], _both(payload["total_open_lots"])) == (1, 2)
        assert _both(payload["total_residual_cost_basis"]) == D("420"), "900 - 480"

    async def test_what_no_lot_carries_is_on_the_owned_row_only(self, tmp_path):
        async with _exported(tmp_path, OWNED_AND_SHORT) as stored:
            rows = _lots(stored, await _export(stored, "portfolio"), "portfolio")

        assert [(direction, *(_both(row[f"orphan_{name}"]) for name in ("income", "fees", "taxes"))) for _asset, direction, row in rows] == [("LONG", D("7"), 0, 0), ("SHORT", 0, 0, 0)]

    async def test_the_owned_row_comes_first_whichever_lot_is_older(self, tmp_path):
        async with _exported(tmp_path, SHORT_BEFORE_OWNED) as stored:
            rows = _lots(stored, await _export(stored, "portfolio"), "portfolio")
            by_date = (await _export(stored, "asset"))["asset.lot_detail"]["lots"]

        assert [D(lot["original_quantity"]) for lot in by_date] == [D("5"), D("10")], "precondition: the lot of the short is the older one"
        assert [(direction, D(row["original_quantity"]), _both(row["orphan_income"])) for _asset, direction, row in rows] == [("LONG", D("10"), D("7")), ("SHORT", D("5"), 0)]

    async def test_an_unknown_amount_no_lot_carries_is_unknown_on_the_owned_row_only(self, tmp_path):
        """Pounds without a rate: None on the row that tells it, 0 on the other, where None would say it is unknown twice."""
        dividend = _Row(T.DIVIDEND, -25, amount="7", asset="A", currency="GBP", name="dividend")
        book = _Book([*OWNED_AND_SHORT.rows[:2], dividend, *OWNED_AND_SHORT.rows[3:]], OWNED_AND_SHORT.closes)
        async with _exported(tmp_path, book) as stored:
            rows = _lots(stored, await _export(stored, "portfolio"), "portfolio")

        assert [(direction, _both(row["orphan_income"])) for _asset, direction, row in rows] == [("LONG", None), ("SHORT", 0)]

    @pytest.mark.parametrize(
        ("broker", "direction", "shorts"),
        [pytest.param("main", None, None, id="where-it-is-owned"), pytest.param("other", "SHORT", (D("-550"), {"A": D("-550")}), id="where-it-is-short")],
    )
    async def test_each_broker_speaks_for_itself(self, tmp_path, broker, direction, shorts):
        async with _exported(tmp_path, OWNED_AND_SHORT) as stored:
            sections = await _export(stored, "broker", broker=broker)
            assert _shorts(stored, sections, "broker") == shorts

        assert _every_direction(sections) == {component: [direction] for component in ROWS if component.startswith("broker.")}
        assert _is_there(sections, "broker.concentration_context", "short_positions_semantics") == (direction is not None)
        assert _is_there(sections, "broker.fifo_summary", "short_lots_semantics") == (direction is not None)

    @portfolio_and_broker
    async def test_at_one_broker_a_sale_past_zero_leaves_two_rows(self, tmp_path, domain):
        """4 bought for 360 and sold for 400; 6 more sold for 600, now worth 660."""
        async with _exported(tmp_path, SOLD_PAST_ZERO) as stored:
            sections = await _export(stored, domain)
            rows = _lots(stored, sections, domain)
        payload = sections[f"{domain}.fifo_summary"]

        assert [(direction, D(row["original_quantity"]), _both(row["open_quantity"]), _both(row["realized_pnl"])) for _asset, direction, row in rows] == [("LONG", D("4"), 0, D("40")), ("SHORT", D("6"), D("6"), 0)]
        assert (payload["asset_count"], _both(payload["total_open_lots"]), _both(payload["total_closed_lots"])) == (1, 1, 1)
        assert _both(payload["total_residual_cost_basis"]) == D("-600"), "nothing owned is left: only what the sale brought in"
        assert _directions(sections, f"{domain}.positions") == ["SHORT"]


# =============================================================================
# 3. AN ASSET ONLY SOLD SHORT
# =============================================================================

#: 7 of dividends and a fee of 3 before the first lot; 5 sold short for 480, worth 500 when the period starts and 550 at its end.
ONLY_SHORT = _Book(
    [_deposit(-30, "5000"), _Row(T.DIVIDEND, -25, amount="7", asset="A", name="dividend"), _Row(T.FEE, -25, amount="-3", asset="A", name="fee"), _sold(-20, "A", "5", "480")],
    OWNED_AND_SHORT.closes,
)


@pytest.mark.asyncio
class TestOnlyShort:
    @portfolio_and_broker
    async def test_its_lots_say_so(self, tmp_path, domain):
        async with _exported(tmp_path, ONLY_SHORT) as stored:
            sections = await _export(stored, domain)
            ((asset, direction, row),) = _lots(stored, sections, domain)
        payload = sections[f"{domain}.fifo_summary"]

        assert (asset, direction) == ("A", "SHORT")
        assert payload["asset_count"] == 1
        assert _both(payload["total_residual_cost_basis"]) == D("-480")
        assert [_both(row[f"orphan_{name}"]) for name in ("income", "fees", "taxes")] == [D("7"), D("3"), 0], "without an owned row, on this one"
        assert _is_there(sections, f"{domain}.fifo_summary", "short_lots_semantics")

    @portfolio_and_broker
    async def test_nothing_is_owned_so_there_is_no_slice(self, tmp_path, domain):
        async with _exported(tmp_path, ONLY_SHORT) as stored:
            sections = await _export(stored, domain)
            shorts = _shorts(stored, sections, domain)
        coverage = _coverage(sections, domain)

        assert _slices(sections, domain) == {}
        assert shorts == (D("-550"), {"A": D("-550")})
        assert (coverage["position_count"], _amount(coverage["valued_market_value"]), coverage.get("short_position_count", ABSENT)) == (0, 0, 1)

    async def test_the_export_of_the_asset(self, tmp_path):
        """50 lost on the 500 it was worth: -10 %."""
        async with _exported(tmp_path, ONLY_SHORT) as stored:
            sections = await _export(stored, "asset")
        performance = sections["asset.performance"]

        assert _every_direction(sections) == {component: ["SHORT"] for component in ROWS if component.startswith("asset.")}
        assert (D(performance["total_start_value"]), D(performance["total_period_pnl_percent"])) == (D("-500"), D("-0.1"))
        assert _is_there(sections, "asset.position_scope", "short_positions_semantics")
        assert _is_there(sections, "asset.lot_detail", "short_lots_semantics")


# =============================================================================
# 4. A SHORT WITHOUT A VALUE
# =============================================================================

OWNED_B = _buy(-20, "B", "10", "900", name="B bought")
B_CLOSES = {"B": {-20: 90, EXPORT_LAST: 100}}


@pytest.mark.asyncio
@portfolio_and_broker
class TestAShortWithoutAValue:
    async def test_it_is_unknown_among_the_shorts_and_in_no_slice(self, tmp_path, domain):
        """10 of A leave without a price: owed, at a value nobody knows. B is worth 1 000, all there is to divide by."""
        async with _exported(tmp_path, _Book([_deposit(-30, "5000"), _units_out("A"), OWNED_B], B_CLOSES)) as stored:
            sections = await _export(stored, domain)
            shorts = _shorts(stored, sections, domain)
        coverage = _coverage(sections, domain)

        assert shorts == (None, {"A": None})
        assert _slices(sections, domain) == {"EUR": (D("1000"), D("100"), 1)}
        assert (coverage["position_count"], coverage["unknown_position_count"], coverage.get("short_position_count", ABSENT)) == (1, 0, 1)
        assert _is_there(sections, ALLOCATIONS[domain][0], "short_positions_semantics")

    async def test_beside_one_with_a_value_and_an_owned_one_without(self, tmp_path, domain):
        """1 000 owned on 1 000 - 500: 200 %. C is owned without a price: that one is the unknown slice, alone."""
        book = _Book(
            [_deposit(-30, "5000"), _units_out("A"), OWNED_B, _Row(T.ADJUSTMENT, 1, "10", asset="C", name="C in"), _sold(-20, "SHORTED", "10", "480")],
            {**B_CLOSES, "SHORTED": {-20: 48, EXPORT_LAST: 50}},
        )
        async with _exported(tmp_path, book) as stored:
            sections = await _export(stored, domain)
            shorts = _shorts(stored, sections, domain)
        coverage = _coverage(sections, domain)

        assert shorts == (None, {"A": None, "SHORTED": D("-500")}), "never a total of the known ones alone"
        assert _slices(sections, domain) == {"EUR": (D("1000"), D("200"), 1), None: (D("0"), D("0"), 1)}
        assert (coverage["position_count"], coverage["unknown_position_count"], coverage.get("short_position_count", ABSENT)) == (2, 1, 2)


# =============================================================================
# 5. A SHORT CLOSED INSIDE THE PERIOD
# =============================================================================

#: 10 of A sold short for 480 before the period and bought back for 450 on day 40; 10 of B owned all along.
CLOSED_IN_THE_PERIOD = _Book(
    [_deposit(-30, "5000"), OWNED_B, _sold(-10, "A", "10", "480"), _buy(40, "A", "10", "450", name="back")],
    {**B_CLOSES, "A": {-10: 48, 0: 48, 40: 45, EXPORT_LAST: 50}},
)


@pytest.mark.asyncio
class TestAShortClosedInThePeriod:
    @portfolio_and_broker
    async def test_its_performance_row_and_its_lots_say_it_and_the_positions_do_not(self, tmp_path, domain):
        async with _exported(tmp_path, CLOSED_IN_THE_PERIOD) as stored:
            sections = await _export(stored, domain)
            shorts = _shorts(stored, sections, domain)
            lots = sorted((asset, direction) for asset, direction, _row in _lots(stored, sections, domain))
            performance = {row["asset_id"]: (row.get("direction", ABSENT), row["is_fully_sold"], _amount(row["period_pnl"])) for row in sections[f"{domain}.performance"]["contributors"]}
            a, b = stored.assets["A"], stored.assets["B"]

        assert performance == {a: ("SHORT", True, D("30")), b: ("LONG", False, D("100"))}
        assert lots == [("A", "SHORT"), ("B", "LONG")]
        assert _directions(sections, f"{domain}.positions") == [None], "nothing is short today"
        assert (shorts, _coverage(sections, domain).get("short_position_count", ABSENT)) == (None, None)
        assert _is_there(sections, ALLOCATIONS[domain][0], "short_positions_semantics"), "the performance row needs it"
        assert _is_there(sections, f"{domain}.fifo_summary", "short_lots_semantics")

    async def test_in_the_export_of_the_asset(self, tmp_path):
        async with _exported(tmp_path, CLOSED_IN_THE_PERIOD) as stored:
            closed, owned = await _export(stored, "asset"), await _export(stored, "asset", asset="B")

        held = {"asset.position_scope": [], "asset.positions_by_broker": [], "asset.cost_value_pl": []}
        assert _every_direction(closed) == {**held, "asset.performance": ["SHORT"], "asset.lot_detail": ["SHORT"]}
        assert _is_there(closed, "asset.position_scope", "short_positions_semantics")
        assert _is_there(closed, "asset.lot_detail", "short_lots_semantics")
        assert not _is_there(owned, "asset.position_scope", "short_positions_semantics"), "B was never short"


# =============================================================================
# 6. WITHOUT A SHORT
# =============================================================================

#: The same sale and purchase, all of it before the period: no table holds it.
CLOSED_BEFORE = _Book([*CLOSED_IN_THE_PERIOD.rows[:2], _sold(-15, "A", "10", "480"), _buy(-10, "A", "10", "450", name="back"), _buy(-5, "A", "2", "90", name="after")], CLOSED_IN_THE_PERIOD.closes)
#: A bought at two brokers, some of it sold inside the period.
NEVER_SHORT = _Book(
    [_deposit(-30, "5000"), _deposit(-30, "5000", broker="other"), OWNED_B, _buy(-20, "A", "10", "480"), _buy(-19, "A", "4", "200", name="A other", broker="other"), _Row(T.SELL, 40, "-6", "270", "A", name="sale")],
    CLOSED_IN_THE_PERIOD.closes,
)


@pytest.mark.asyncio
@pytest.mark.parametrize("book", [pytest.param(NEVER_SHORT, id="never-short"), pytest.param(CLOSED_BEFORE, id="closed-before-the-period")])
class TestWithoutAShort:
    @pytest.mark.parametrize("domain", ["portfolio", "broker", "asset"])
    async def test_every_field_is_there_and_none(self, tmp_path, book, domain):
        async with _exported(tmp_path, book) as stored:
            sections = await _export(stored, domain)
        directions = _every_direction(sections)
        fields = {(component, field): sections[component].get(field, ABSENT) for component, names in FIELDS.items() if component in sections for field in names}

        assert directions and all(directions.values()), "precondition: every table has a row"
        assert directions == {component: [None] * len(rows) for component, rows in directions.items()}
        assert fields == dict.fromkeys(fields)
        if domain in ALLOCATIONS:
            assert _coverage(sections, domain).get("short_position_count", ABSENT) is None, "never 0"

    @pytest.mark.parametrize("domain", list(SELECTIONS))
    async def test_no_section_speaks_of_shorts(self, tmp_path, book, domain):
        async with _exported(tmp_path, book) as stored:
            sections = await _export(stored, domain)

        assert sections, "precondition: the export has sections"
        assert sorted(set(_names_in(list(sections.values())))) == []


# =============================================================================
# 7. THE RISK ON TODAY'S HOLDINGS
# =============================================================================


@pytest.mark.asyncio
async def test_the_risk_on_todays_holdings_is_unavailable_because_a_short_is_open(tmp_path):
    async with _exported(tmp_path, THREE_POSITIONS) as stored:
        sections = await _export(stored, "portfolio")
    concentration, pairs = sections["portfolio.risk_concentration"], sections["portfolio.correlated_pairs"]
    bad_month = {row["measured_on"]: (row["status"], row["reason_code"]) for row in sections["portfolio.tail_risk"]["rows"]}
    volatility = {(row["measured_on"], row["status"], row["reason_code"]) for row in sections["portfolio.recent_volatility"]["windows"] if row["measured_on"] == "todays_holdings"}

    assert (concentration["status"], concentration["reason_code"], concentration["rows"]) == ("unavailable", "short_position_open", [])
    assert bad_month["todays_holdings"] == ("unavailable", "short_position_open")
    assert bad_month["portfolio_history"][1] != "short_position_open", "the portfolio's own history has a series"
    assert volatility == {("todays_holdings", "unavailable", "short_position_open")}
    assert pairs["status"] == "unavailable"
