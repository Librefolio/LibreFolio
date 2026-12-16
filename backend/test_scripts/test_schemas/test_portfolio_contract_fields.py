"""The portfolio's data quality, summary, report metadata and Yield on Cost provenance on the wire (CF-5a), and its
history, position series and lots analysis (CF-5b); the three lot analyses no client asks for, refused (CF-5b, part B).

The fields no client reads leave the answers, never the calculation (developer, 15/12/2026): `Field(exclude=True)` keeps
them on the models, so the engine, the risk and signal warnings and the AI Export read them as before, while the
OpenAPI document and every JSON answer lose them. Each model is named by its class, so a renamed class breaks the import
here instead of passing in silence.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from backend.app.main import app
from backend.app.schemas.common import Currency, DateSpan
from backend.app.schemas.portfolio.data_quality import DataQualityReport, DataQualityStatus, MissingPriceAsset, StalePriceAsset
from backend.app.schemas.portfolio.history import CostHistorySeries, DepositHistorySeries, IncomeHistorySeries, MwrrLinePoint, PortfolioHistoryPoint
from backend.app.schemas.portfolio.lots import (
    EconomicAllocationGroupSchema,
    EconomicLotAllocationSchema,
    LotAnalysisType,
    LotReturnHistoryPoint,
    LotsAnalysisMetadata,
    LotsAnalysisQuery,
    LotsMethodAnalysis,
    LotSummarySchema,
    LotValueHistoryPoint,
    TargetOperationAllocationSchema,
)
from backend.app.schemas.portfolio.positions_series import PositionSeries, PositionSeriesPoint, PositionsSeriesResponse
from backend.app.schemas.portfolio.report import PortfolioReportMetadata
from backend.app.schemas.portfolio.summary import PortfolioHolding, PortfolioSummary
from backend.app.schemas.portfolio.yield_on_cost import YieldOnCostFxProvenance, YieldOnCostProvenance
from backend.app.schemas.wac import WACMissingPairInfo

CF5A_FIELDS_OFF_THE_WIRE: dict[type, tuple[str, ...]] = {
    DataQualityReport: (
        "carried_forward_fx_pairs",
        "carried_forward_price_asset_ids",
        "in_transit_cost_basis_warnings",
        "incomplete_allocation_ranges",
        "incomplete_book_value_ranges",
        "incomplete_nav_ranges",
        "incomplete_valuation_ranges",
        "missing_fx_pairs",
        "missing_price_assets",
        "share_mismatch_warnings",
        "stale_prices",
        "unresolved_fx_pairs",
        "unusable_assets",
        "warnings",
    ),
    # Only ever inside the two `missing_price_assets` lists that leave: the whole model is no longer reached. Its field
    # keeps its place in the model, where the data-quality merge tells two items apart by their dump.
    MissingPriceAsset: ("first_position_date",),
    PortfolioSummary: (
        "book_value",
        "broker_nav_value",
        "in_transit_book_value",
        "in_transit_market_value",
        "missing_fx_pairs",
        "missing_price_assets",
        "mwrr_period_days",
        "period_unrealized_gain_loss_end",
        "period_unrealized_gain_loss_start",
    ),
    PortfolioHolding: ("missing_fx_pair", "price_change_1d", "valuation_reference_date", "valuation_reference_unit_price", "valuation_split_adjusted"),
    PortfolioReportMetadata: ("allocation_dimensions", "group_by", "included_features", "requested_date_from", "requested_date_to"),
    YieldOnCostFxProvenance: ("requested_date",),
    YieldOnCostProvenance: ("gross_income_transaction_count", "net_zero"),
}

# What the pages read, and what the AI Export reads from the calculation: it stays published.
CF5A_FIELDS_KEPT: dict[type, tuple[str, ...]] = {
    DataQualityReport: ("issues", "stale_fx_pairs", "carried_forward_price_points", "carried_forward_fx_points", "data_quality_status"),
    PortfolioHolding: ("allocation_percent", "valuation_effective_currency", "valuation_effective_unit_price", "valuation_reference_currency", "valuation_source", "yield_on_cost"),
    PortfolioSummary: ("period_nav_start", "period_net_flows", "period_other_result", "total_invested", "unrealized_gain_loss", "data_quality"),
    YieldOnCostFxProvenance: ("rate_date", "from_currency", "to_currency"),
}


CF5B_FIELDS_OFF_THE_WIRE: dict[type, tuple[str, ...]] = {
    PortfolioHistoryPoint: (
        "book_value",
        "broker_nav_value",
        "in_transit_asset_cost_basis",
        "in_transit_asset_market_value",
        "in_transit_book_value",
        "in_transit_market_value",
        "unrealized_gain_loss",
    ),
    MwrrLinePoint: ("annualized",),
    IncomeHistorySeries: ("missing_fx_pairs",),
    CostHistorySeries: ("missing_fx_pairs",),
    DepositHistorySeries: ("missing_fx_pairs",),
    PositionSeriesPoint: ("base", "cost_basis", "valuation_source"),
    PositionSeries: ("first_date", "held_at_end", "held_at_start", "last_date"),
    PositionsSeriesResponse: ("missing_fx_pairs",),
    LotValueHistoryPoint: ("net_pnl",),
    LotReturnHistoryPoint: ("reference_price_source",),
    LotsMethodAnalysis: ("asset_orphan_fees", "asset_orphan_income", "asset_orphan_taxes", "economic_allocation_groups"),
    LotsAnalysisMetadata: ("requested_date_from", "requested_date_to", "reward_allocation"),
}
# CF-7a-bis: off the wire since CF-5b, and nothing in the process read them: they left the model.
CF5B_FIELDS_REMOVED: dict[type, tuple[str, ...]] = {
    PositionsSeriesResponse: ("date_from", "date_to"),
    LotsAnalysisMetadata: ("generated_at",),
}

# Only ever inside `economic_allocation_groups`, which leaves: no route reaches them any more.
CF5B_UNREACHABLE = (EconomicAllocationGroupSchema, TargetOperationAllocationSchema, EconomicLotAllocationSchema)

# Read by the AI Export from the calculation, or by the pages: published.
CF5B_FIELDS_KEPT: dict[type, tuple[str, ...]] = {
    PortfolioHistoryPoint: ("in_transit_cash_value", "nav_value", "market_value", "cash_value"),
    LotSummarySchema: ("closing_date", "realized_quantity", "reference_unit_price", "reference_price_source"),
    PositionSeriesPoint: ("quantity", "market_value", "pnl", "pnl_percent"),
}


def _reachable_schemas(document: dict) -> set[str]:
    """The components a client can meet: those reached from the routes. A type only an excluded field used may stay in
    the components as an orphan that no `$ref` reaches; it is off the wire all the same."""
    components = document["components"]["schemas"]
    reachable: set[str] = set()
    pending: list = [document["paths"]]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
                name = ref.rsplit("/", 1)[1]
                if name not in reachable:
                    reachable.add(name)
                    pending.append(components[name])
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
    return reachable


def test_the_portfolio_contract_publishes_no_field_without_a_reader():
    document = app.openapi()
    components = document["components"]["schemas"]
    reachable = _reachable_schemas(document)

    inventory = [(model, field) for model, fields in CF5A_FIELDS_OFF_THE_WIRE.items() for field in fields]
    assert len(inventory) == 37
    for model, field in inventory:
        assert field in model.model_fields, (model.__name__, field)
        published = components[model.__name__].get("properties", {}) if model.__name__ in reachable else {}
        assert field not in published, (model.__name__, field)
    assert "MissingPriceAsset" not in reachable
    for model, fields in CF5A_FIELDS_KEPT.items():
        assert model.__name__ in reachable, model.__name__
        assert set(fields) <= set(components[model.__name__]["properties"]), (model.__name__, set(fields) - set(components[model.__name__]["properties"]))


def test_a_data_quality_report_keeps_its_lists_off_the_wire_and_its_status_from_them():
    """The lists stay on the object, and the status they give is what the answer says; the answer carries the issues."""
    report = DataQualityReport(
        missing_fx_pairs=[WACMissingPairInfo(pair="EUR/USD", dates=[date(2026, 3, 2)])],
        stale_prices=[StalePriceAsset(asset_id=1, name="A", last_price_date=date(2026, 2, 2), stale_days=30)],
        incomplete_nav_ranges=[DateSpan(start=date(2026, 3, 2), end=date(2026, 3, 3))],
        unresolved_fx_pairs=["EUR/USD"],
        carried_forward_price_points=2,
        warnings=["internal"],
    )

    wire = report.model_dump(mode="json")

    assert report.data_quality_status == DataQualityStatus.PARTIAL
    assert wire["data_quality_status"] == "partial"
    assert (wire["issues"], wire["stale_fx_pairs"], wire["carried_forward_price_points"], wire["carried_forward_fx_points"]) == ([], [], 2, 0)
    assert not set(CF5A_FIELDS_OFF_THE_WIRE[DataQualityReport]) & set(wire), wire
    assert (report.unresolved_fx_pairs, report.warnings, report.stale_prices[0].stale_days) == (["EUR/USD"], ["internal"], 30)


def test_the_yield_on_cost_provenance_keeps_its_counts_off_the_wire():
    fx = YieldOnCostFxProvenance(purpose="income", requested_date=date(2026, 3, 2), rate_date=date(2026, 2, 27), from_currency="USD", to_currency="EUR", days_back=3)
    provenance = YieldOnCostProvenance(
        window_start=date(2025, 3, 3),
        window_end=date(2026, 3, 2),
        first_pair_transaction_date=date(2024, 1, 2),
        gross_income_transaction_count=4,
        gross_income_per_unit=Currency(code="EUR", amount=Decimal("1.5")),
        net_zero=False,
        fx=[fx],
    )

    wire = provenance.model_dump(mode="json")

    assert not {"gross_income_transaction_count", "net_zero"} & set(wire), wire
    assert "requested_date" not in wire["fx"][0]
    assert (wire["fx"][0]["rate_date"], wire["gross_income_per_unit"]) == ("2026-02-27", {"code": "EUR", "amount": "1.5"})
    assert (provenance.gross_income_transaction_count, provenance.net_zero, provenance.fx[0].requested_date) == (4, False, date(2026, 3, 2))


def test_the_history_series_and_lots_contract_publishes_no_field_without_a_reader():
    """CF-5b: the daily figures no chart draws, the echoes of the request and the lists the issues already say."""
    document = app.openapi()
    components = document["components"]["schemas"]
    reachable = _reachable_schemas(document)

    inventory = [(model, field) for model, fields in CF5B_FIELDS_OFF_THE_WIRE.items() for field in fields]
    assert len(inventory) == 28
    for model, field in inventory:
        assert field in model.model_fields, (model.__name__, field)
        published = components[model.__name__].get("properties", {}) if model.__name__ in reachable else {}
        assert field not in published, (model.__name__, field)
    for model, fields in CF5B_FIELDS_REMOVED.items():
        published = components[model.__name__].get("properties", {}) if model.__name__ in reachable else {}
        assert not set(fields) & (set(model.model_fields) | set(published)), (model.__name__, fields)
    assert not {model.__name__ for model in CF5B_UNREACHABLE} & reachable
    for model, fields in CF5B_FIELDS_KEPT.items():
        assert model.__name__ in reachable, model.__name__
        assert set(fields) <= set(components[model.__name__]["properties"]), (model.__name__, set(fields) - set(components[model.__name__]["properties"]))


def test_a_positions_series_answer_keeps_its_raw_pairs_on_the_object_only():
    """The answer's window is `range` alone (CF-7a-bis took the two echoes off the model); the raw pairs stay on the object."""
    point = PositionSeriesPoint(date=date(2026, 3, 2), through=date(2026, 3, 2), quantity=Decimal("2"), market_value=Decimal("20"), cost_basis=Decimal("18"), pnl=Decimal("2"), base=Decimal("18"), pnl_percent=Decimal("0.1111"), valuation_source="MARKET_PRICE")
    window = DateSpan(start=date(2026, 3, 1), end=date(2026, 3, 2))
    response = PositionsSeriesResponse(currency="EUR", range=window, missing_fx_pairs=["EUR/USD"])

    wire_point = point.model_dump(mode="json")
    wire = response.model_dump(mode="json")

    assert not {"base", "cost_basis", "valuation_source"} & set(wire_point), wire_point
    assert (wire_point["quantity"], wire_point["pnl"]) == ("2", "2")
    assert not {"date_from", "date_to", "missing_fx_pairs"} & set(wire), wire
    assert wire["range"] == {"start": "2026-03-01", "end": "2026-03-02"}
    assert (point.cost_basis, response.missing_fx_pairs) == (Decimal("18"), ["EUR/USD"])


# CF-5b, part B: no client asks for these three analyses (the panel reads EVENT_HISTORY and MARKET_PRICE_HISTORY), so
# the request refuses them and the answer has no section for them.
CF5B_DROPPED_ANALYSES = ("CUSTODY_HISTORY", "PRICE_HISTORY", "PERFORMANCE_HISTORY")


@pytest.mark.parametrize("analysis", CF5B_DROPPED_ANALYSES)
def test_a_lots_request_refuses_an_analysis_without_a_reader(analysis):
    """Asked alone or beside a kept analysis, the request does not validate: the API answers 422."""
    for requested in ([analysis], ["EVENT_HISTORY", analysis]):
        with pytest.raises(ValidationError):
            LotsAnalysisQuery(asset_id=1, requested_analyses=requested)
    assert LotsAnalysisQuery(asset_id=1, requested_analyses=["EVENT_HISTORY", "MARKET_PRICE_HISTORY"]).requested_analyses == [LotAnalysisType.EVENT_HISTORY, LotAnalysisType.MARKET_PRICE_HISTORY]


def test_the_lots_answer_has_no_section_for_a_dropped_analysis():
    """Neither the model nor the OpenAPI document carries the three sections or their point types."""
    document = app.openapi()
    components = document["components"]["schemas"]
    reachable = _reachable_schemas(document)

    sections = {"custody_history", "price_history", "performance_history"}
    assert not sections & set(LotsMethodAnalysis.model_fields)
    assert not sections & set(components["LotsMethodAnalysis"]["properties"])
    assert {"lot_events", "value_history"} <= set(components["LotsMethodAnalysis"]["properties"])
    assert not {"LotPriceHistoryPoint", "PerformanceHistoryPoint"} & (reachable | set(components))
    assert not set(CF5B_DROPPED_ANALYSES) & set(components["LotAnalysisType"]["enum"])
