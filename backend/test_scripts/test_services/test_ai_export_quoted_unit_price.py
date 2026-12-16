"""EX-B2 (DEC-3, release 1.5): a position's `unit_price` is the price as quoted, like its price history.

A bond is quoted per 100 of nominal (`quote_base_quantity` 100): 1 000 of nominal quoted 98.70 is worth 987, and its
`unit_price` reads 98.70, not 0.987 (its value divided by its quantity). The price comes from its home, the holding's
`current_price` (the engine's price mark, in the target currency), never from a local division. A stock quoted per one
unit reads the same before and after.

Before EX-B2: `unit_price` was `current_value / quantity`, 0.987 for the bond.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from backend.app.services.ai_export.components.payloads.portfolio_broker import map_position_row
from backend.test_scripts.test_services.test_ai_export_components_asset import _holding, _make_async_session, _make_context, _metadata, _patch_metadata, _patch_report, _report, _scope

# The studio example: 1 000 of nominal quoted 98.70 per 100 → worth 987.
BOND = {"quantity": 1000, "current_price": "98.70", "current_value": 987, "wac_per_unit": "0.95", "gain_loss": 37, "gain_loss_percent": "3.89"}
# A stock quoted per one unit: 10 shares at 50 → worth 500; its price is its value per unit.
STOCK = {"quantity": 10, "current_price": 50, "current_value": 500}


@pytest.mark.parametrize(("fields", "expected"), [(BOND, Decimal("98.70")), (STOCK, Decimal("50"))], ids=["bond-per-100", "stock-per-1"])
def test_portfolio_position_row_gives_the_quoted_price(fields, expected):
    row = map_position_row(_holding(1, **fields), currency_code="EUR")

    assert row.unit_price is not None
    assert (row.unit_price.code, row.unit_price.amount) == ("EUR", expected)


def test_portfolio_position_row_at_cost_still_has_no_price():
    row = map_position_row(_holding(1, quantity=10, current_price=None, current_value=300, valuation_source="ESTIMATED_AT_COST"), currency_code="EUR")

    assert row.unit_price is None


@pytest.mark.asyncio
@pytest.mark.parametrize(("quote_base_quantity", "fields", "expected"), [(100, BOND, Decimal("98.70")), (1, STOCK, Decimal("50"))], ids=["bond-per-100", "stock-per-1"])
async def test_asset_positions_by_broker_give_the_quoted_price(monkeypatch, quote_base_quantity, fields, expected):
    scope = _scope()
    _patch_metadata(monkeypatch, _metadata(quote_base_quantity=quote_base_quantity, asset_type="BOND" if quote_base_quantity == 100 else "STOCK"))
    _patch_report(monkeypatch, _report(scope, holdings=(_holding(1, **fields),)))
    context = _make_context(scope, _make_async_session())

    envelope = await context.resolve("asset.positions_by_broker", required=True)

    (row,) = envelope.payload["positions"]
    assert Decimal(row["unit_price"]) == expected
    # The value is untouched: the price is quoted, the value is the holding's.
    assert Decimal(row["current_value"]) == Decimal(str(fields["current_value"]))
