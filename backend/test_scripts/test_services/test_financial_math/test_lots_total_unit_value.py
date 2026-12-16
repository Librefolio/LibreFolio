"""
K7a-3 (lane K8 of release 1.5): a lot's value per unit with all its P&L, published by the backend.

The Lots tab's bubble chart placed each lot's bubble at ``opening_unit_price × (1 + total_return)``, computed in the
browser (``frontend/src/lib/features/brokers/lots/lotWacBubbles.ts``): the lot's cost per unit grown by its total
return, that is (cost + total P&L) ÷ original quantity — income included, so a lot with no distributions sits on the
current price. Nothing the user types or chooses changes it, so it belongs to the backend (DEC-4 of release 1.5).

Module under test: ``backend/app/services/financial_math/lots/summary.py``, ``lot_summary_figures``, which gains the
keyword ``opening_unit_price`` and the figure ``total_unit_value``: ``opening_unit_price × (1 + total_return)``, None
when either is unknown (no cost, a missing rate, an unknown income), as the browser drew no bubble then.

Red before the change: ``lot_summary_figures`` refuses the keyword ``opening_unit_price`` (TypeError).

Pure: no database, no server, no network.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from backend.app.services.financial_math.lots.summary import lot_summary_figures

D = Decimal


def _lot(original_quantity: str = "10", open_quantity: str = "10", direction: str = "LONG") -> SimpleNamespace:
    return SimpleNamespace(direction=direction, original_quantity=D(original_quantity), open_quantity=D(open_quantity), opening_date=date(2025, 1, 2))


def _figures(*, original_cost: str | None = "1000", opening_unit_price: str | None = "100", price: str | None = "113", income: str | None = "20", realized: str = "0", lot: SimpleNamespace | None = None):
    return lot_summary_figures(
        lot=lot or _lot(),
        original_cost=D(original_cost) if original_cost is not None else None,
        opening_unit_price=D(opening_unit_price) if opening_unit_price is not None else None,
        known_proceeds=D("0"),
        known_buybacks=D("0"),
        realized_pnl=D(realized),
        latest_market_price=D(price) if price is not None else None,
        reference_unit_price=D("100"),
        income=D(income) if income is not None else None,
        fees=D("0"),
        taxes=D("0"),
        estimated_mode=False,
        quote_base_quantity=1,
        closing_date=None,
        analysis_end=date(2025, 6, 30),
    )


class TestTotalUnitValue:
    def test_cost_per_unit_grown_by_the_total_return(self):
        """10 units bought for 1000 (100 each), worth 113 each, 20 of income: total P&L 130 + 20 = 150, total return
        0.15, so 100 × 1.15 = 115 — the price plus the income per unit (113 + 2)."""
        figures = _figures()
        assert figures.total_return == D("0.15")
        assert figures.total_unit_value == D("115")

    def test_the_same_number_the_bubble_drew(self):
        """The browser's formula, opening_unit_price × (1 + total_return), on the same inputs."""
        figures = _figures(original_cost="1234.56", opening_unit_price="123.456", price="131.07", income="7.89")
        assert figures.total_unit_value == D("123.456") * (1 + figures.total_return)

    def test_without_income_it_is_the_current_price(self):
        assert _figures(income="0").total_unit_value == D("113")

    def test_none_without_a_total_return(self):
        """An unknown income leaves the total P&L, so the return, unknown: no bubble, as in the browser."""
        assert _figures(income=None).total_unit_value is None

    def test_none_without_a_cost(self):
        """A lot without a known cost has no total return (positive base only)."""
        assert _figures(original_cost=None).total_unit_value is None
        assert _figures(original_cost="0").total_unit_value is None

    def test_none_without_an_opening_unit_price(self):
        """A missing rate at the opening date leaves the converted unit price unknown."""
        assert _figures(opening_unit_price=None).total_unit_value is None
