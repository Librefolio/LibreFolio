"""What an export says of positions sold short (SH-6 of release 1.5): the fields, their texts, and when they are there.

Every field here is ``None`` while the export holds no short, and the prompt then says nothing of shorts: the renderer
drops them (`NULL_MEANS_NONE_COLUMNS` and `NULL_MEANS_NONE_FIELDS` of `snapshot/tables.ts`).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from pydantic import Field

from backend.app.schemas.common import Currency, CurrencyCode, StrictModel
from backend.app.schemas.portfolio.report import PortfolioReportResponse
from backend.app.schemas.portfolio.summary import PositionDirection
from backend.app.schemas.portfolio.summary import ShortPositions as SummaryShortPositions

SHORT_POSITIONS_SEMANTICS = (
    "Short positions (direction SHORT): units sold without owning them, to be bought back later. Their quantity, value and weight are negative, and "
    "they gain when the price falls. The allocation slices (type, sector, geography, currency) count only what is owned; their percentages are "
    "shares of the net value, shorts included, so they can add up to more than 100%, and so can a broker's share of the portfolio. The position "
    "count, the largest weight and the concentration index count a short by its size. A short's wac_per_unit is its average sale price, its "
    "cost basis is what the sale brought in, as a negative amount, and open_cost_basis is the cost of what is owned minus the proceeds of the open "
    "shorts. On a performance row, is_fully_sold on a short means that it was closed, not sold."
)
"""`short_positions_semantics`: beside the positions and the allocations of an export with a short."""

SHORT_LOTS_SEMANTICS = (
    "Lots with direction SHORT were opened by a sale of units not owned. In the lot tables their quantities, costs and values are sizes, never negative: "
    "original_cost is what the sale brought in and open_value is what buying back the open units would cost today. An asset with lots in both "
    "directions has one summary row for each. total_residual_cost_basis subtracts the SHORT rows."
)
"""`short_lots_semantics`: in every lot payload with a short lot."""


class _Directed(Protocol):
    direction: PositionDirection


def holds_short(rows: Iterable[_Directed]) -> bool:
    """Whether a table names the direction of its rows: all of them as soon as one is short, none otherwise."""
    return any(row.direction == "SHORT" for row in rows)


def short_positions_semantics(rows: Iterable[_Directed]) -> str | None:
    """The text on shorts, when one of the export's positions or period rows is short; a short closed in the period is only
    among the latter."""
    return SHORT_POSITIONS_SEMANTICS if holds_short(rows) else None


def report_rows(report: PortfolioReportResponse) -> list[_Directed]:
    """The positions and the period rows of a report."""
    return [*(report.summary.holdings if report.summary else ()), *(report.positions_contribution.positions if report.positions_contribution else ())]


class ShortPositionRow(StrictModel):
    """What is sold short of one asset, its brokers summed."""

    asset_id: int
    asset_name: str
    value: Currency | None = Field(..., description="The value of the units to buy back, below zero; None when it is not known")


class ShortPositionsBlock(StrictModel):
    """The positions sold short: in no allocation slice, but part of what the shares divide by."""

    total: Currency | None = Field(..., description="The sum of the items; None when one of them is not known")
    items: list[ShortPositionRow]


def short_positions_block(shorts: SummaryShortPositions | None, *, currency_code: CurrencyCode) -> ShortPositionsBlock | None:
    """The report's own short positions (`PortfolioSummary.short_positions`), None without a short."""
    if shorts is None:
        return None

    def money(value) -> Currency | None:
        return None if value is None else Currency(code=currency_code, amount=value)

    return ShortPositionsBlock(total=money(shorts.total), items=[ShortPositionRow(asset_id=item.asset_id, asset_name=item.name, value=money(item.value)) for item in shorts.items])
