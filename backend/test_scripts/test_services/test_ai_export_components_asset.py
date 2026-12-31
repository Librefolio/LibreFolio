"""Focused tests for the real Asset AI Export core `ComponentSpec` builders
(Phase 0 AI Export refinement, workstream E2 - "Asset core" wave).

Covers `backend.app.services.ai_export.components.asset_core` /
`asset_payloads` / `asset_resources`: one `AssetMetadataResource`/
`PortfolioReportResponse` load per request shared across every Asset-core
component (memoized, regardless of how many independent builders guard on
asset existence), the "missing asset" typed failure surfacing uniformly
from every one of the eight components (not only the ones with a declared
dependency on `asset.identity`), empty/no-position valid overviews,
per-broker row retention with deterministic ordering, identical entity
cardinality across `DetailLevel`s, observed-market-price vs WAC valuation
semantics, engine period-contribution performance aggregation, lot
period-cutoff/no-identifier/no-limit semantics for `asset.lot_detail`,
optional-component fail-soft isolation, malicious free-text passthrough
(never interpreted, just data) and deterministic output across independent
builds.

`PortfolioService.get_report`/`LotsAnalysisService.get_lots_analysis` are
monkeypatched at the class level (matching the existing
`test_ai_export_components_portfolio_broker_financial.py` pattern); the
asset metadata raw-SQL loader (no analogous service class to intercept) is
monkeypatched at the `asset_core.load_asset_metadata` factory-function seam,
and the shared Asset price load (`asset.market_snapshot` consolidated onto
the same `ASSET_PRICE_RESULTS_RESOURCE` the technical sibling wave uses -
parent integration gate, requirement 4) is monkeypatched at the
`asset_core.load_asset_price_results` seam instead. No real database schema
is created or touched - matching the existing
`test_ai_export_component_runtime.py`/`test_ai_export_components_portfolio_broker_financial.py`
pattern of exercising the builder/runtime layer without a live DB.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from backend.app.schemas.common import Currency
from backend.app.schemas.portfolio.lots import LotAnalysisType, LotCustodySummarySchema, LotsAnalysisMetadata, LotsAnalysisResponse, LotSummarySchema
from backend.app.schemas.portfolio.report import PortfolioReportMetadata, PortfolioReportQuery, PortfolioReportResponse
from backend.app.schemas.portfolio.summary import AssetPeriodContribution, PortfolioHolding, PortfolioSummary, PositionsContribution
from backend.app.schemas.portfolio.yield_on_cost import YieldOnCostProvenance, YieldOnCostResult, YieldOnCostStatus
from backend.app.schemas.prices import FAPricePoint, FAPriceQueryResult
from backend.app.services.ai_export.components import asset_core, asset_payloads
from backend.app.services.ai_export.components.asset_payloads import AssetLotCustodyRow, AssetLotDetailPayload, AssetLotDetailRow
from backend.app.services.ai_export.components.asset_resources import AssetMetadataResource, AssetNotFoundError
from backend.app.services.ai_export.components.payloads.lot_methods import ORPHAN_AMOUNTS_SEMANTICS
from backend.app.services.ai_export.components.registry import ComponentRegistry
from backend.app.services.ai_export.components.resources import PriceResultsResource
from backend.app.services.ai_export.components.types import BrokerScopeSource, BuildScope, DetailLevel, Domain, PeriodBehavior
from backend.app.services.ai_export.dependencies import (
    BuildContext,
    RequiredComponentBuildError,
    build_bucket_plan_for_scope,
)
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.test_scripts.test_services._lot_methods_fakes import both_methods

_OWNED_BROKERS: tuple[int, ...] = (1, 2, 3)
"""78 L10b: the brokers a whole-scope test reads, named (an empty scope means no broker)."""

CURRENCY = "EUR"
ASSET_ID = 42

REGISTRY = ComponentRegistry(asset_core.ASSET_CORE_COMPONENTS)


# =============================================================================
# Construction helpers
# =============================================================================


def _scope(**overrides) -> BuildScope:
    defaults = {
        "request_id": "req-asset-1",
        "user_id": 1,
        "domain": Domain.ASSET,
        "detail_level": DetailLevel.STANDARD,
        "period_start": date(2026, 1, 1),
        "period_end": date(2026, 1, 31),
        "target_currency": CURRENCY,
        # 78 L10b: a whole scope is the owned brokers, named; an empty scope means no broker.
        "broker_scope": _OWNED_BROKERS,
        "broker_scope_source": BrokerScopeSource.OWNED,
        "owned_broker_ids": _OWNED_BROKERS,
        "asset_id": ASSET_ID,
    }
    defaults.update(overrides)
    if "broker_scope" in overrides and "broker_scope_source" not in overrides:
        defaults["broker_scope_source"] = BrokerScopeSource.REQUESTED
    return BuildScope(**defaults)


def _make_async_session() -> AsyncSession:
    """Tableless in-memory `AsyncSession`: only satisfies `BuildContext`'s isinstance check.

    No statement is ever actually executed against it in these tests - every
    raw-resource loader is monkeypatched before touching the DB.
    """
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    return AsyncSession(engine)


def _make_context(scope: BuildScope, session: AsyncSession) -> BuildContext:
    bucket_plan = build_bucket_plan_for_scope(scope)
    return BuildContext(REGISTRY, request_id=scope.request_id, scope=scope, bucket_plan=bucket_plan, session=session)


def _metadata(*, provider_code: str | None = None, **overrides) -> AssetMetadataResource:
    defaults = {
        "asset_id": ASSET_ID,
        "display_name": "Test Asset",
        "currency": CURRENCY,
        "asset_type": "STOCK",
        "quote_base_quantity": 1,
        "active": True,
        "identifier_isin": "US0000000000",
        "identifier_ticker": "TST",
        "identifier_cusip": None,
        "identifier_sedol": None,
        "identifier_figi": None,
        "identifier_other": (),
        "provider_code": provider_code,
        "provider_identifier": "TST" if provider_code else None,
        "provider_identifier_type": "TICKER" if provider_code else None,
        "provider_last_fetch_date": date(2026, 1, 1) if provider_code else None,
    }
    defaults.update(overrides)
    return AssetMetadataResource(**defaults)


def _price_results(*, observed_close: object | None = None, observed_currency: str = CURRENCY, source_plugin_key: str = "manual", observed_date: date = date(2026, 1, 31)) -> PriceResultsResource:
    """Builds the canned `PriceResultsResource` consumed by `asset_core.load_asset_price_results`.

    Mirrors the shape `AssetSourceManager.get_prices_bulk` actually returns
    (see `asset_resources.market_snapshot_from_price_result`): a single
    genuinely-observed point (`backward_fill_info=None`) when
    `observed_close` is given, or an empty result set (no `FAPriceQueryResult`
    for `ASSET_ID`) when `observed_close is None` - the "no price history"
    case.
    """
    if observed_close is None:
        return PriceResultsResource.from_results([])

    point = FAPricePoint(date=observed_date, close=Decimal(str(observed_close)), currency=observed_currency, source_plugin_key=source_plugin_key, backward_fill_info=None)
    return PriceResultsResource.from_results([FAPriceQueryResult(asset_id=ASSET_ID, prices=[point])])


def _required_yoc() -> YieldOnCostResult:
    return YieldOnCostResult(
        status=YieldOnCostStatus.NO_INCOME,
        value=Decimal("0"),
        provenance=YieldOnCostProvenance(
            window_start=date(2025, 1, 1),
            window_end=date(2025, 12, 31),
            first_pair_transaction_date=date(2025, 1, 1),
            gross_income_transaction_count=0,
            gross_income_per_unit=Currency(code=CURRENCY, amount=Decimal("0")),
            net_zero=False,
        ),
    )


_COST_OF_THE_WAC = object()


def _holding(
    broker_id: int,
    *,
    asset_id: int = ASSET_ID,
    quantity: object = 10,
    wac_per_unit: object | None = 40,
    cost_basis: object | None = _COST_OF_THE_WAC,
    current_price: object | None = 50,
    current_value: object | None = 500,
    gain_loss: object | None = 100,
    gain_loss_percent: object | None = 25,
    valuation_source: str | None = "MARKET_PRICE",
) -> PortfolioHolding:
    """`cost_basis` is the engine's (K8 L5); by default WAC × quantity, None without a WAC, as the engine books it."""
    if cost_basis is _COST_OF_THE_WAC:
        cost_basis = None if wac_per_unit is None else Decimal(str(wac_per_unit)) * Decimal(str(quantity))
    return PortfolioHolding(
        asset_id=asset_id,
        asset_name="Test Asset" if asset_id == ASSET_ID else f"Other Asset {asset_id}",
        asset_type="STOCK",
        broker_id=broker_id,
        broker_name=f"Broker {broker_id}",
        quantity=Decimal(str(quantity)),
        wac_per_unit=Decimal(str(wac_per_unit)) if wac_per_unit is not None else None,
        cost_basis=Decimal(str(cost_basis)) if cost_basis is not None else None,
        current_price=Decimal(str(current_price)) if current_price is not None else None,
        current_value=Decimal(str(current_value)) if current_value is not None else None,
        gain_loss=Decimal(str(gain_loss)) if gain_loss is not None else None,
        gain_loss_percent=Decimal(str(gain_loss_percent)) if gain_loss_percent is not None else None,
        valuation_source=valuation_source,
        yield_on_cost=_required_yoc(),
    )


def _contribution(broker_id: int, *, start_value: object | None = 1000, end_value: object | None = 1100, period_pnl: object | None = 100) -> AssetPeriodContribution:
    start = Decimal(str(start_value)) if start_value is not None else None
    end = Decimal(str(end_value)) if end_value is not None else None
    pnl = Decimal(str(period_pnl)) if period_pnl is not None else None
    return AssetPeriodContribution(
        asset_id=ASSET_ID,
        asset_name="Test Asset",
        asset_type="STOCK",
        broker_id=broker_id,
        broker_name=f"Broker {broker_id}",
        start_value=start,
        end_value=end,
        period_pnl=pnl,
        period_pnl_percent=(pnl / abs(start)) if (pnl is not None and start is not None and start != 0) else None,
        period_realized_gain_loss=Decimal("0"),
        period_unrealized_delta=pnl,
        period_income=Decimal("0"),
        period_fees_taxes=Decimal("0"),
        is_fully_sold=False,
    )


def _report_metadata(scope: BuildScope) -> PortfolioReportMetadata:
    return PortfolioReportMetadata(target_currency=scope.target_currency, generated_at=scope.snapshot_as_of)


def _report(scope: BuildScope, *, holdings=(), contribution: PositionsContribution | None = None) -> PortfolioReportResponse:
    summary = PortfolioSummary(
        net_worth=_money(sum((h.current_value or Decimal("0")) for h in holdings)),
        total_invested=_money(0),
        total_gain_loss=_money(0),
        total_gain_loss_percent=Decimal("0"),
        cash_total=_money(0),
        simple_roi_percent=Decimal("0"),
        holdings=list(holdings),
    )
    return PortfolioReportResponse(metadata=_report_metadata(scope), summary=summary, positions_contribution=contribution)


def _money(amount: object):
    return Currency(code=CURRENCY, amount=Decimal(str(amount)))


def _lot(
    *,
    opening_broker_id: int = 1,
    opening_date: date = date(2025, 6, 1),
    closing_date: date | None = None,
    original_quantity: object = 10,
    open_quantity: object = 10,
    custody: tuple[LotCustodySummarySchema, ...] = (),
    lot_id: int = 1,
    reference_unit_price: object | None = None,
    reference_price_source: str | None = None,
) -> LotSummarySchema:
    return LotSummarySchema(
        lot_id=lot_id,
        opening_transaction_id=lot_id,
        asset_id=ASSET_ID,
        direction="LONG",
        opening_broker_id=opening_broker_id,
        opening_date=opening_date,
        closing_date=closing_date,
        opening_unit_price=Decimal("100"),
        original_quantity=Decimal(str(original_quantity)),
        original_cost=Decimal("1000"),
        open_quantity=Decimal(str(open_quantity)),
        realized_quantity=Decimal(str(Decimal(str(original_quantity)) - Decimal(str(open_quantity)))),
        realized_pnl=Decimal("0"),
        cumulative_proceeds=Decimal("0"),
        reference_unit_price=(Decimal(str(reference_unit_price)) if reference_unit_price is not None else None),
        reference_price_source=reference_price_source,
        current_custody=list(custody),
    )


# B3b: the lot figures the lots analysis leaves None when a rate they need is missing, keyed by the
# `AssetLotDetailRow` field each one becomes.
_UNVALUED_LOT_ROW_FIELDS = {
    "opening_unit_price": "opening_unit_price",
    "original_cost": "original_cost",
    "cumulative_proceeds": "cumulative_proceeds",
    "realized_pnl": "realized_pnl",
    "income": "asset_income",
    "allocated_fees": "allocated_fees",
    "allocated_taxes": "allocated_taxes",
}


_LOT_COMMON_UNVALUED_FIELDS = frozenset({"opening_unit_price", "original_cost"})
"""The two nullable amounts of `_UNVALUED_LOT_ROW_FIELDS` that a lot row gives once (the lot is born the same in both
matching methods); the other five are FIFO/LIFO pairs (EX-B1)."""


def _same(value: object) -> object:
    """A paired row field as exported when FIFO and LIFO read it the same: `{"fifo": value, "lifo": value}`."""
    return {"fifo": value, "lifo": value}


def _unknown(row_field: str) -> object:
    """An unvalued amount of a lot row as exported: None once for a common field, a pair of None otherwise."""
    return None if row_field in _LOT_COMMON_UNVALUED_FIELDS else _same(None)


def _unvalued_lot(**overrides) -> LotSummarySchema:
    """A lot whose target-currency figures the lots analysis could not value (B3b): each None, its net metrics UNAVAILABLE."""
    lot = _lot(**overrides)
    return LotSummarySchema.model_validate({**lot.model_dump(), **dict.fromkeys(_UNVALUED_LOT_ROW_FIELDS.values()), "net_metrics_status": "UNAVAILABLE"})


def _lots_response(scope: BuildScope, lots: list[LotSummarySchema], *, quote_base_quantity: int = 1) -> LotsAnalysisResponse:
    return LotsAnalysisResponse(
        asset_id=ASSET_ID,
        target_currency=scope.target_currency,
        quote_base_quantity=quote_base_quantity,
        calculation_status="COMPLETE",
        calculation_metadata=LotsAnalysisMetadata(requested_analyses=[LotAnalysisType.LOT_SUMMARY]),
        lots=list(lots),
    )


# =============================================================================
# Monkeypatch helpers
# =============================================================================


def _patch_metadata(monkeypatch: pytest.MonkeyPatch, outcome: AssetMetadataResource | BaseException) -> list[int]:
    """Patches `asset_core.load_asset_metadata`'s factory; returns a call counter for the loader body."""
    calls: list[int] = []

    def _factory(scope):
        async def _load(session):  # noqa: ARG001
            calls.append(1)
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome

        return _load

    monkeypatch.setattr(asset_core, "load_asset_metadata", _factory)
    return calls


def _patch_market_snapshot(monkeypatch: pytest.MonkeyPatch, price_results: PriceResultsResource) -> None:
    def _fake_load_asset_market_prices(scope):  # noqa: ARG001
        async def _load(session):  # noqa: ARG001
            return price_results

        return _load

    monkeypatch.setattr(
        asset_core,
        "load_asset_market_prices",
        _fake_load_asset_market_prices,
    )


def _patch_report(monkeypatch: pytest.MonkeyPatch, report: PortfolioReportResponse) -> list[int]:
    """Monkeypatches `PortfolioService.get_report` (class level); returns a call counter."""
    calls: list[int] = []

    async def _fake_get_report(self, user_id, query):  # noqa: ARG001
        calls.append(1)
        return report

    monkeypatch.setattr(PortfolioService, "get_report", _fake_get_report)
    return calls


def _patch_total_return(monkeypatch: pytest.MonkeyPatch, report: PortfolioReportResponse, percent: object) -> list[PortfolioReportQuery]:
    """Monkeypatches `PortfolioService.get_report`: `report` by broker, and one row of the asset with `percent` by asset («Global»). Returns the queries."""
    asked: list[PortfolioReportQuery] = []
    of_the_asset = _contribution(1).model_copy(update={"broker_id": None, "period_pnl_percent": Decimal(str(percent))})

    async def _fake_get_report(self, user_id, query):  # noqa: ARG001
        asked.append(query)
        return report.model_copy(update={"positions_contribution": PositionsContribution(positions=[of_the_asset])}) if query.group_by == "asset" else report

    monkeypatch.setattr(PortfolioService, "get_report", _fake_get_report)
    return asked


def _patch_lots(monkeypatch: pytest.MonkeyPatch, response: LotsAnalysisResponse | BaseException) -> list[int]:
    """Monkeypatches `LotsAnalysisService.get_lots_analysis_methods` (class level), the same reading in both methods; returns a call counter."""
    calls: list[int] = []

    async def _fake_get_lots_analysis(self, **kwargs):  # noqa: ARG001
        calls.append(1)
        if isinstance(response, BaseException):
            raise response
        return both_methods(response)

    monkeypatch.setattr(LotsAnalysisService, "get_lots_analysis_methods", _fake_get_lots_analysis)
    return calls


# =============================================================================
# Missing asset - uniform typed failure across every component
# =============================================================================


class TestMissingAssetTypedFailure:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "component_id",
        [
            "asset.identity",
            "asset.market_snapshot",
            "asset.position_scope",
            "asset.provenance",
            "asset.positions_by_broker",
            "asset.cost_value_pl",
            "asset.performance",
            "asset.lot_detail",
        ],
    )
    async def test_missing_asset_propagates_as_required_component_build_error(self, monkeypatch, component_id):
        scope = _scope()
        _patch_metadata(monkeypatch, AssetNotFoundError(f"Asset {ASSET_ID} not found"))
        context = _make_context(scope, _make_async_session())

        with pytest.raises(RequiredComponentBuildError) as exc_info:
            await context.resolve(component_id, required=True)

        assert isinstance(exc_info.value.cause, AssetNotFoundError) or isinstance(exc_info.value.__cause__, AssetNotFoundError) or "not found" in str(exc_info.value.cause)


# =============================================================================
# Empty / no-position valid overview
# =============================================================================


class TestEmptyOverviewIsValid:
    @pytest.mark.asyncio
    async def test_no_holdings_yields_empty_position_scope_not_a_failure(self, monkeypatch):
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.position_scope", required=True)

        assert envelope.payload["brokers"] == []
        assert envelope.payload["broker_count"] == 0
        assert envelope.payload["total_quantity"] == "0"

    @pytest.mark.asyncio
    async def test_no_price_history_yields_empty_market_snapshot_not_a_failure(self, monkeypatch):
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        _patch_market_snapshot(monkeypatch, _price_results(observed_close=None))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.market_snapshot", required=True)

        assert envelope.payload["observed"] is None
        assert envelope.payload["converted_price"] is None
        assert envelope.payload["conversion"] is None


class TestPositionUnitPrice:
    @pytest.mark.asyncio
    async def test_positions_export_the_target_currency_price_as_quoted(self, monkeypatch):
        """EX-B2 (DEC-3): 15 000 of nominal quoted 97.74 per 100 export unit_price 97.74, the price as quoted, like the
        price history. Before EX-B2 this test pinned the value per single unit, 0.9774."""
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata(quote_base_quantity=100, asset_type="BOND"))
        _patch_report(
            monkeypatch,
            _report(
                scope,
                holdings=(
                    _holding(
                        1,
                        quantity=15000,
                        current_price=97.74,
                        current_value=14661,
                    ),
                ),
            ),
        )
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.positions_by_broker", required=True)

        assert Decimal(envelope.payload["positions"][0]["unit_price"]) == Decimal("97.74")

    @pytest.mark.asyncio
    async def test_no_provider_assignment_yields_provenance_without_provider(self, monkeypatch):
        """Before J-17: three valuation-source semantics (no ESTIMATED_AT_COST)."""
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata(provider_code=None))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.provenance", required=True)

        assert envelope.payload["provider"] is None
        assert len(envelope.payload["valuation_source_semantics"]) == 4

    @pytest.mark.asyncio
    async def test_provenance_declares_how_a_converted_price_is_made(self, monkeypatch):
        """MF-A13: a price converted into the report currency is the stored price times the day's unit rate, so
        it can differ by one unit of the last digit from a division of rounded figures. The note says so; the
        check reads the idea (converted, decimal), not the sentence."""
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        context = _make_context(scope, _make_async_session())

        note = (await context.resolve("asset.provenance", required=True)).payload["price_provenance_note"].lower()

        assert "converted" in note and "decimal" in note, note


# =============================================================================
# J-17 — ESTIMATED_AT_COST: a holding with no price observation, valued at its book cost
# =============================================================================


class TestValuedAtCostVocabulary:
    """J-17 (developer's P2 and option A, 16/10): an ADJUSTMENT is never a price observation, and a
    holding with no observation at all is valued at its book cost as a declared estimate,
    ``valuation_source == "ESTIMATED_AT_COST"``, with no price. ``asset.provenance`` documents the new
    code and stops calling a priced ADJUSTMENT a trade price; ``asset.positions_by_broker`` accepts the
    code and exports no unit_price for it. Both components move to version 2, the real spec and its
    catalog placeholder together.
    """

    @pytest.mark.asyncio
    async def test_provenance_documents_estimated_at_cost_and_no_adjustment_price(self, monkeypatch):
        """The four codes, each described; LAST_TRADE_PRICE names its trades, BUY and SELL, and no longer
        counts a «priced ADJUSTMENT» among them. The new text may still name an ADJUSTMENT to say it is
        never a price, so the check reads the phrase that made it one, not the bare word.

        Before J-17: three semantics (MARKET_PRICE, LAST_TRADE_PRICE, MISSING), and LAST_TRADE_PRICE
        read «the last observed transaction price (BUY, SELL or priced ADJUSTMENT)»."""
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.provenance", required=True)

        semantics = {item["code"]: item["description"] for item in envelope.payload["valuation_source_semantics"]}
        assert set(semantics) == {"MARKET_PRICE", "LAST_TRADE_PRICE", "ESTIMATED_AT_COST", "MISSING"}
        last_trade = semantics["LAST_TRADE_PRICE"]
        assert "priced ADJUSTMENT" not in last_trade, last_trade
        assert "BUY" in last_trade and "SELL" in last_trade, f"guard: the trades that do price an asset are still named: {last_trade}"
        assert semantics["ESTIMATED_AT_COST"].strip(), "ESTIMATED_AT_COST needs a description"

    @pytest.mark.asyncio
    async def test_positions_by_broker_carries_an_at_cost_holding_without_a_unit_price(self, monkeypatch):
        """An at-cost holding (no price, value = its 300 cost, gain 0) is exported with its code and no
        unit_price: its value per unit would be its unit cost, not a price. The holdings priced at the
        market or at a trade keep their unit_price (value / quantity). Rows are read by broker.

        Before J-17: ValidationError — PortfolioHolding.valuation_source and the payload's
        AssetPositionValuationSource accepted MARKET_PRICE, LAST_TRADE_PRICE and MISSING only. (J-17's
        first version exported the at-cost row's unit cost, 30, as its unit_price.)
        """
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        holdings = (
            _holding(1, quantity=10, wac_per_unit=30, current_price=None, current_value=300, gain_loss=0, gain_loss_percent=0, valuation_source="ESTIMATED_AT_COST"),
            _holding(2, quantity=10, current_price=50, current_value=500, valuation_source="MARKET_PRICE"),
            _holding(3, quantity=4, current_price=110, current_value=440, valuation_source="LAST_TRADE_PRICE"),
        )
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.positions_by_broker", required=True)

        rows = {position["broker_id"]: position for position in envelope.payload["positions"]}
        assert {broker_id: (row["valuation_source"], row["unit_price"]) for broker_id, row in rows.items()} == {
            1: ("ESTIMATED_AT_COST", None),
            2: ("MARKET_PRICE", "50"),
            3: ("LAST_TRADE_PRICE", "110"),
        }
        assert (Decimal(rows[1]["current_value"]), Decimal(rows[1]["unrealized_gain_loss"])) == (Decimal("300"), Decimal("0"))

    def test_provenance_and_positions_by_broker_are_versioned_in_registry_and_placeholder(self):
        """Before J-17: version 1 on both sides for both components; EX-B2 moves positions_by_broker to 3 (quoted unit_price); EX-B4 moves cost_value_pl to 2 (the engine's cost). The catalog is imported here rather
        than at module level, so a real/placeholder parity failure on import reds this test only."""
        from backend.app.services.ai_export.components import catalog  # noqa: PLC0415 — test-local: a real/placeholder parity failure on import must red this test only

        versions = {}
        for component_id in ("asset.provenance", "asset.positions_by_broker", "asset.cost_value_pl"):
            real = next(spec for spec in asset_core.ASSET_CORE_COMPONENTS if spec.component_id == component_id)
            placeholder = next(spec for spec in catalog.ALL_FOUNDATION_COMPONENTS if spec.component_id == component_id)
            versions[component_id] = (real.version, placeholder.version)
        assert versions == {"asset.provenance": (2, 2), "asset.positions_by_broker": (3, 3), "asset.cost_value_pl": (2, 2)}


# =============================================================================
# Per-broker rows + deterministic ordering + cardinality across detail levels
# =============================================================================


class TestPerBrokerRowsAndCardinality:
    @pytest.mark.asyncio
    async def test_position_scope_and_positions_by_broker_retain_one_row_per_broker(self, monkeypatch):
        scope = _scope()
        # Deliberately unsorted broker order in the source holdings.
        holdings = [_holding(3, quantity=1), _holding(1, quantity=2), _holding(2, quantity=3)]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        scope_envelope = await context.resolve("asset.position_scope", required=True)
        positions_envelope = await context.resolve("asset.positions_by_broker", required=True)

        assert [b["broker_id"] for b in scope_envelope.payload["brokers"]] == [1, 2, 3]
        assert [p["broker_id"] for p in positions_envelope.payload["positions"]] == [1, 2, 3]
        assert scope_envelope.payload["broker_count"] == 3

    @pytest.mark.asyncio
    async def test_cardinality_identical_across_every_detail_level(self, monkeypatch):
        holdings = [_holding(1), _holding(2), _holding(3)]
        for detail_level in (DetailLevel.COMPACT, DetailLevel.STANDARD, DetailLevel.FULL):
            scope = _scope(detail_level=detail_level)
            _patch_metadata(monkeypatch, _metadata())
            _patch_report(monkeypatch, _report(scope, holdings=holdings))
            context = _make_context(scope, _make_async_session())

            scope_envelope = await context.resolve("asset.position_scope", required=True)
            positions_envelope = await context.resolve("asset.positions_by_broker", required=True)
            cost_value_envelope = await context.resolve("asset.cost_value_pl", required=True)

            assert len(scope_envelope.payload["brokers"]) == 3
            assert len(positions_envelope.payload["positions"]) == 3
            assert len(cost_value_envelope.payload["brokers"]) == 3


# =============================================================================
# Valuation semantics: observed market price vs WAC/cost
# =============================================================================


class TestValuationSemantics:
    @pytest.mark.asyncio
    async def test_market_snapshot_is_observed_price_not_wac(self, monkeypatch):
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        # Observed market close (60) deliberately differs from the broker's WAC (40).
        _patch_market_snapshot(monkeypatch, _price_results(observed_close=60))
        _patch_report(monkeypatch, _report(scope, holdings=[_holding(1, wac_per_unit=40, current_price=60, current_value=600)]))
        context = _make_context(scope, _make_async_session())

        snapshot_envelope = await context.resolve("asset.market_snapshot", required=True)
        cost_value_envelope = await context.resolve("asset.cost_value_pl", required=True)

        assert snapshot_envelope.payload["observed"]["native_price"]["amount"] == "60"
        assert snapshot_envelope.payload["converted_price"]["amount"] == "60"
        broker_row = cost_value_envelope.payload["brokers"][0]
        assert broker_row["wac_per_unit"] == "40"
        assert broker_row["cost_basis"] == "400"  # wac(40) * quantity(10), never the observed market price
        assert snapshot_envelope.payload["observed"]["native_price"]["amount"] != broker_row["wac_per_unit"]

    @pytest.mark.asyncio
    async def test_cost_value_pl_separates_cost_basis_current_value_and_gain_loss(self, monkeypatch):
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=[_holding(1, quantity=10, wac_per_unit=40, current_value=600, gain_loss=200, gain_loss_percent=50)]))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.cost_value_pl", required=True)

        broker_row = envelope.payload["brokers"][0]
        assert broker_row["cost_basis"] == "400"
        assert broker_row["current_value"] == "600"
        assert broker_row["unrealized_gain_loss"] == "200"
        assert envelope.payload["total_cost_basis"] == "400"
        assert envelope.payload["total_current_value"] == "600"
        assert envelope.payload["total_unrealized_gain_loss"] == "200"
        assert envelope.payload["coverage"] == {"total_broker_count": 1, "valued_broker_count": 1, "omitted": [], "is_complete": True}


# =============================================================================
# Cost/value/P&L coverage: never fabricate a partial aggregate as complete
# =============================================================================


class TestCostValuePlCoverage:
    @pytest.mark.asyncio
    async def test_missing_current_value_with_known_wac_does_not_fabricate_full_loss(self, monkeypatch):
        scope = _scope()
        # Broker 1 has a known WAC (cost basis is computable) but no current valuation at all
        # (e.g. missing FX rate) - it must NOT be treated as a total loss (current_value=0).
        holdings = [
            _holding(1, quantity=10, wac_per_unit=40, current_price=None, current_value=None, gain_loss=None, gain_loss_percent=None, valuation_source="MISSING"),
            _holding(2, quantity=5, wac_per_unit=20, current_price=30, current_value=150, gain_loss=50, gain_loss_percent=50),
        ]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.cost_value_pl", required=True)

        # Both broker rows are always retained...
        assert [b["broker_id"] for b in envelope.payload["brokers"]] == [1, 2]
        # ...but the aggregate only reflects broker 2's fully-valued row - broker 1's
        # known 400 cost basis is never combined with an implicit 0 current value.
        assert envelope.payload["total_cost_basis"] == "100"  # 20 * 5, broker 2 only
        assert envelope.payload["total_current_value"] == "150"  # broker 2 only
        assert envelope.payload["total_unrealized_gain_loss"] == "50"  # broker 2's own gain_loss, never recomputed
        coverage = envelope.payload["coverage"]
        assert coverage["total_broker_count"] == 2
        assert coverage["valued_broker_count"] == 1
        assert coverage["is_complete"] is False
        assert coverage["omitted"] == [{"broker_id": 1, "missing_fields": ["current_value", "unrealized_gain_loss"]}]

    @pytest.mark.asyncio
    async def test_current_value_with_missing_cost_basis_is_omitted_from_totals(self, monkeypatch):
        scope = _scope()
        # Broker 1 is missing wac_per_unit (no FX rate) so cost_basis cannot be derived,
        # even though it does carry a current_value/gain_loss.
        holdings = [
            _holding(1, quantity=10, wac_per_unit=None, current_price=60, current_value=600, gain_loss=100, gain_loss_percent=None),
            _holding(2, quantity=5, wac_per_unit=20, current_price=30, current_value=150, gain_loss=50, gain_loss_percent=50),
        ]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.cost_value_pl", required=True)

        assert len(envelope.payload["brokers"]) == 2  # both rows retained
        assert envelope.payload["total_cost_basis"] == "100"
        assert envelope.payload["total_current_value"] == "150"
        assert envelope.payload["total_unrealized_gain_loss"] == "50"
        coverage = envelope.payload["coverage"]
        assert coverage["valued_broker_count"] == 1
        assert coverage["omitted"] == [{"broker_id": 1, "missing_fields": ["cost_basis"]}]

    @pytest.mark.asyncio
    async def test_no_fully_valued_rows_totals_are_none_not_zero(self, monkeypatch):
        scope = _scope()
        holdings = [_holding(1, wac_per_unit=None, current_value=None, gain_loss=None, gain_loss_percent=None, current_price=None, valuation_source="MISSING")]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.cost_value_pl", required=True)

        assert envelope.payload["total_cost_basis"] is None
        assert envelope.payload["total_current_value"] is None
        assert envelope.payload["total_unrealized_gain_loss"] is None
        coverage = envelope.payload["coverage"]
        assert coverage["total_broker_count"] == 1
        assert coverage["valued_broker_count"] == 0
        assert coverage["is_complete"] is False


class TestCostValuePlReadsTheEngineCost:
    """EX-B4: `asset.cost_value_pl` reads the engine's cost (`PortfolioHolding.cost_basis`, K8 L5), never WAC ×
    quantity. Before EX-B4 it multiplied: a cost of 100 over 3 units came back 99.99…, and cost + gain no longer made
    the value in the prompt."""

    @pytest.mark.asyncio
    async def test_a_cost_of_100_over_3_units_stays_100_and_cost_plus_gain_is_the_value(self, monkeypatch):
        scope = _scope()
        wac = Decimal("100") / Decimal("3")  # 33.33…, what the engine stores per unit
        holdings = [_holding(1, quantity=3, wac_per_unit=wac, cost_basis=100, current_value=130, gain_loss=30, gain_loss_percent=30)]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        payload = (await context.resolve("asset.cost_value_pl", required=True)).payload

        row = payload["brokers"][0]
        assert (row["cost_basis"], payload["total_cost_basis"]) == ("100", "100")
        assert Decimal(row["cost_basis"]) + Decimal(row["unrealized_gain_loss"]) == Decimal(row["current_value"])

    @pytest.mark.asyncio
    async def test_a_holding_whose_cost_is_incomplete_is_omitted_never_multiplied(self, monkeypatch):
        """Broker 1 has a WAC but the engine's cost is None (a lot without a cost): the row stays, with cost_basis among
        the missing fields, and the totals are broker 2's alone."""
        scope = _scope()
        holdings = [
            _holding(1, quantity=10, wac_per_unit=40, cost_basis=None, current_value=600, gain_loss=None, gain_loss_percent=None),
            _holding(2, quantity=5, wac_per_unit=20, current_value=150, gain_loss=50, gain_loss_percent=50),
        ]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        payload = (await context.resolve("asset.cost_value_pl", required=True)).payload

        assert [row["cost_basis"] for row in payload["brokers"]] == [None, "100"]
        assert (payload["total_cost_basis"], payload["total_current_value"], payload["total_unrealized_gain_loss"]) == ("100", "150", "50")
        assert payload["coverage"]["omitted"] == [{"broker_id": 1, "missing_fields": ["cost_basis", "unrealized_gain_loss"]}]


# =============================================================================
# Performance over the unified scope period
# =============================================================================


class TestPerformance:
    @pytest.mark.asyncio
    async def test_performance_aggregates_engine_contributions_over_the_scope_period(self, monkeypatch):
        scope = _scope(period_start=date(2026, 2, 1), period_end=date(2026, 2, 28))
        contributions = PositionsContribution(positions=[_contribution(1, start_value=1000, end_value=1100, period_pnl=100), _contribution(2, start_value=500, end_value=600, period_pnl=100)])
        _patch_metadata(monkeypatch, _metadata())
        asked = _patch_total_return(monkeypatch, _report(scope, holdings=[_holding(1), _holding(2)], contribution=contributions), "0.0917")
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.performance", required=True)

        assert envelope.payload["period"] == {"start": "2026-02-01", "end": "2026-02-28"}
        assert len(envelope.payload["brokers"]) == 2
        assert envelope.payload["total_start_value"] == "1500"
        assert envelope.payload["total_end_value"] == "1700"
        assert envelope.payload["total_period_pnl"] == "200"
        assert envelope.payload["zero_semantics"].startswith("The Portfolio Engine omits zero-valued")
        # The engine's own return of the asset over its brokers, never a ratio of the totals above (200 on 1 500).
        assert Decimal(envelope.payload["total_period_pnl_percent"]) == Decimal("0.0917")
        by_broker, by_asset = asked
        assert (by_broker.group_by, by_asset.group_by) == ("broker", "asset")
        asked_alike = {"broker_ids", "date_range", "target_currency", "apply_ownership_share"}
        assert by_asset.model_dump(include=asked_alike) == by_broker.model_dump(include=asked_alike)
        assert envelope.payload["coverage"] == {"total_broker_count": 2, "valued_broker_count": 2, "omitted": [], "is_complete": True}

    @pytest.mark.asyncio
    async def test_engine_omitted_zero_contribution_fields_render_as_recorded_zero(self, monkeypatch):
        scope = _scope(period_start=date(2026, 2, 1), period_end=date(2026, 2, 28))
        contribution = _contribution(1).model_copy(
            update={
                "period_realized_gain_loss": None,
                "period_income": None,
                "period_fees_taxes": None,
            }
        )
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=[_holding(1)], contribution=PositionsContribution(positions=[contribution])))
        context = _make_context(scope, _make_async_session())

        row = (await context.resolve("asset.performance", required=True)).payload["brokers"][0]

        assert row["period_realized_gain_loss"] == "0"
        assert row["period_income"] == "0"
        assert row["period_fees_taxes"] == "0"


# =============================================================================
# Performance coverage: never let a missing field distort numerator/denominator
# =============================================================================


class TestPerformanceCoverage:
    @pytest.mark.asyncio
    async def test_an_incomplete_coverage_gives_no_aggregate_percent(self, monkeypatch):
        scope = _scope(period_start=date(2026, 2, 1), period_end=date(2026, 2, 28))
        # Broker 1 has a period P&L but no start_value (e.g. a mid-period opening whose
        # opening valuation could not be reconstructed) - it must not silently contribute
        # its P&L to the numerator while its start_value is dropped from the denominator.
        contributions = PositionsContribution(
            positions=[
                _contribution(1, start_value=None, end_value=300, period_pnl=300),
                _contribution(2, start_value=1000, end_value=1100, period_pnl=100),
            ]
        )
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=[_holding(1), _holding(2)], contribution=contributions))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.performance", required=True)

        assert len(envelope.payload["brokers"]) == 2  # both broker rows retained
        # The totals are the complete brokers' (the coverage says which); a percentage of a part would read as the asset's.
        assert envelope.payload["total_start_value"] == "1000"
        assert envelope.payload["total_period_pnl"] == "100"
        assert envelope.payload["total_period_pnl_percent"] is None
        coverage = envelope.payload["coverage"]
        assert coverage["total_broker_count"] == 2
        assert coverage["valued_broker_count"] == 1
        assert coverage["is_complete"] is False
        assert coverage["omitted"] == [{"broker_id": 1, "missing_fields": ["start_value"]}]

    @pytest.mark.asyncio
    @pytest.mark.parametrize("positions", [(), ({"start_value": 0, "end_value": 100, "period_pnl": 100},)], ids=["no broker row", "a row without a percent"])
    async def test_a_complete_coverage_without_a_percent_of_its_row_gives_none(self, monkeypatch, positions):
        scope = _scope()
        contributions = PositionsContribution(positions=[_contribution(1, **fields) for fields in positions])
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=[_holding(1)], contribution=contributions))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.performance", required=True)

        assert envelope.payload["coverage"]["is_complete"] is True
        assert envelope.payload["total_period_pnl_percent"] is None

    @pytest.mark.asyncio
    async def test_no_fully_valued_rows_totals_and_percent_are_none(self, monkeypatch):
        scope = _scope()
        contributions = PositionsContribution(positions=[_contribution(1, start_value=None, end_value=None, period_pnl=None)])
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=[_holding(1)], contribution=contributions))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.performance", required=True)

        assert envelope.payload["total_start_value"] is None
        assert envelope.payload["total_end_value"] is None
        assert envelope.payload["total_period_pnl"] is None
        assert envelope.payload["total_period_pnl_percent"] is None
        coverage = envelope.payload["coverage"]
        assert coverage["valued_broker_count"] == 0
        assert coverage["is_complete"] is False


# =============================================================================
# Lot detail: period cutoff, local audit refs, no database identifiers, no limit
# =============================================================================


class TestLotDetail:
    @pytest.mark.asyncio
    async def test_open_lot_and_recently_closed_lot_are_included_older_closed_lot_excluded(self, monkeypatch):
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        lots = [
            _lot(lot_id=1, closing_date=None, open_quantity=10),  # still open -> included
            _lot(lot_id=2, closing_date=date(2026, 1, 15), open_quantity=0),  # closed within period -> included
            _lot(lot_id=3, closing_date=date(2025, 12, 1), open_quantity=0),  # closed before period_start -> excluded
        ]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, lots))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        assert len(envelope.payload["lots"]) == 2
        assert envelope.payload["cost_allocation_semantics"].startswith("Lot fees and taxes include only costs deterministically allocated")
        # The fake reads the same lots in FIFO and LIFO (`both_methods`): every paired field has equal sides.
        open_quantities = sorted((row["open_quantity"]["fifo"], row["open_quantity"]["lifo"]) for row in envelope.payload["lots"])
        assert open_quantities == [("0", "0"), ("10", "10")]  # lot 1 (open) and lot 2 (closed in-period) retained, lot 3 excluded
        assert all(row["original_cost"] == "1000" for row in envelope.payload["lots"])
        assert all(row["allocated_fees"] == _same("0") for row in envelope.payload["lots"])
        assert all(row["allocated_taxes"] == _same("0") for row in envelope.payload["lots"])
        assert all(side is None or side >= "2026-01-01" for row in envelope.payload["lots"] for side in (row["closing_date"]["fifo"], row["closing_date"]["lifo"]))
        assert [row["lot_ref"] for row in envelope.payload["lots"]] == ["L1", "L2"]

    @pytest.mark.asyncio
    async def test_lot_rows_carry_no_lot_or_transaction_identifiers(self):
        assert "lot_id" not in AssetLotDetailRow.model_fields
        assert "opening_transaction_id" not in AssetLotDetailRow.model_fields
        assert "transaction_id" not in AssetLotDetailRow.model_fields
        assert "lot_ref" in AssetLotDetailRow.model_fields
        assert "lot_id" not in AssetLotCustodyRow.model_fields
        assert "transaction_id" not in AssetLotCustodyRow.model_fields

    @pytest.mark.asyncio
    async def test_no_top_n_truncation_every_qualifying_lot_is_retained(self, monkeypatch):
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        lots = [_lot(lot_id=i, closing_date=None, open_quantity=1) for i in range(1, 13)]  # 12 open lots, well above any 7+3/top-N cap
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, lots))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        assert len(envelope.payload["lots"]) == 12

    @pytest.mark.asyncio
    async def test_empty_lots_is_a_valid_result_not_a_failure(self, monkeypatch):
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, []))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        assert envelope.payload["lots"] == []

    @pytest.mark.asyncio
    @pytest.mark.parametrize("lifo_status", ["COMPLETE", "FAILED"])
    async def test_lot_detail_gives_the_orphan_amounts_of_each_method(self, monkeypatch, lifo_status):
        """66 M3 (EX-B3): an asset sold whole on 10 Jan 2026, then charged a fee of 4 on 12 Jan with no lot open to
        carry it. `asset.lot_detail` gives orphan_fees 4 in both methods, and an orphan tax whose rate is missing in
        LIFO null on that side, never 0; its semantics say what they are. A FAILED reconstruction gives no orphan, as
        it gives no lot (J-12)."""
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        lot = _lot(lot_id=1, closing_date=date(2026, 1, 10), open_quantity=0)
        orphans = {"asset_orphan_fees": Decimal("4"), "asset_orphan_taxes": Decimal("1")}
        fifo = _lots_response(scope, [lot]).model_copy(update=orphans)
        fifo.model_fields_set.update(orphans)
        lifo_fields = {"asset_orphan_fees": Decimal("4"), "asset_orphan_taxes": None}
        if lifo_status == "FAILED":
            lifo_fields |= {"calculation_status": "FAILED", "lots": None}
        lifo = _lots_response(scope, [lot]).model_copy(update=lifo_fields)
        lifo.model_fields_set.update(lifo_fields)
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))

        async def _fake_get_lots_analysis(self, **kwargs):  # noqa: ARG001
            return both_methods(fifo, lifo)

        monkeypatch.setattr(LotsAnalysisService, "get_lots_analysis_methods", _fake_get_lots_analysis)
        context = _make_context(scope, _make_async_session())

        payload = (await context.resolve("asset.lot_detail", required=True)).payload

        assert payload["cost_allocation_semantics"].endswith(ORPHAN_AMOUNTS_SEMANTICS)
        if lifo_status == "FAILED":
            assert (payload["orphan_fees"], payload["orphan_taxes"], payload["orphan_income"]) == (None, None, None)
        else:
            assert payload["orphan_fees"] == _same("4")
            assert payload["orphan_taxes"] == {"fifo": "1", "lifo": None}
            assert payload["orphan_income"] == _same("0")

    @pytest.mark.asyncio
    async def test_closed_lot_missing_closing_date_is_omitted_not_treated_as_open(self, monkeypatch):
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        lots = [
            _lot(lot_id=1, closing_date=None, open_quantity=0),  # fully closed (open_quantity==0) but no authoritative closing_date -> data-quality problem
            _lot(lot_id=2, closing_date=None, open_quantity=5),  # genuinely open -> retained
        ]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, lots))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        # The degraded (closed, null-closing-date) lot is omitted, never silently kept as open...
        assert len(envelope.payload["lots"]) == 1
        assert envelope.payload["lots"][0]["open_quantity"] == _same("5")
        # ...and the omission is surfaced as a count, never a lot/transaction identifier.
        assert envelope.payload["omitted_degraded_lot_count"] == 1

    @pytest.mark.asyncio
    async def test_partially_closed_lot_is_retained_regardless_of_closing_date(self, monkeypatch):
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        # open_quantity > 0 with realized_quantity > 0 (PARTIALLY_CLOSED per FifoEngineResult.get_lot_states())
        # must be retained the same as a fully OPEN lot - eligibility is driven by open_quantity, not closing_date.
        lots = [_lot(lot_id=1, closing_date=None, original_quantity=10, open_quantity=4)]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, lots))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        assert len(envelope.payload["lots"]) == 1
        assert envelope.payload["omitted_degraded_lot_count"] == 0

    @pytest.mark.asyncio
    async def test_opening_reference_fields_carry_price_source_and_market_value(self, monkeypatch):
        """F6: each lot row exposes the opening reference unit price, its source,
        and the opening market value = reference × ORIGINAL quantity."""
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        lots = [
            # market quote existed at open: 95.50 × 10 = 955.00
            _lot(lot_id=1, closing_date=None, original_quantity=10, open_quantity=10, reference_unit_price="95.50", reference_price_source="exact"),
            # no market quote: buy-price fallback; partially closed (4 of 10 open)
            _lot(lot_id=2, closing_date=None, original_quantity=10, open_quantity=4, reference_unit_price="100", reference_price_source="fallback"),
        ]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, lots))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        # Exact decimal arithmetic: SafeDecimal serializes the literal it holds.
        rows = {row["lot_ref"]: row for row in envelope.payload["lots"]}
        assert rows["L1"]["opening_reference_unit_price"] == "95.50"
        assert rows["L1"]["opening_reference_price_source"] == "exact"
        assert rows["L1"]["opening_market_value"] == "955.00"
        assert rows["L2"]["opening_reference_unit_price"] == "100"
        assert rows["L2"]["opening_reference_price_source"] == "fallback"
        # Original quantity (10), not the remaining open quantity (4).
        assert rows["L2"]["opening_market_value"] == "1000"

    @pytest.mark.asyncio
    async def test_opening_reference_fields_are_none_when_no_reference_exists(self, monkeypatch):
        """F6: a lot without a reference price exposes None for all three fields
        (never a silent 0 — absence and zero are different facts for an analysis)."""
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        lots = [_lot(lot_id=1, closing_date=None, open_quantity=10, reference_unit_price=None, reference_price_source=None)]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, lots))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        (row,) = envelope.payload["lots"]
        assert row["opening_reference_unit_price"] is None
        assert row["opening_reference_price_source"] is None
        assert row["opening_market_value"] is None

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "quote_base_quantity, original_quantity, reference_unit_price, expected_market_value",
        [
            # A bond quoted per 100 nominal: 1000 nominal at 98.5 is worth 1000 / 100 × 98.5 = 985.
            pytest.param(100, 1000, "98.5", Decimal("985"), id="bond_quoted_per_100_nominal"),
            # Quoted per 10 units: 1000 / 10 × 98.5 = 9850. A `/100` applied whenever the quote base
            # is not 1 passes the bond case above but gives 985 here: the divisor is the asset's own field.
            pytest.param(10, 1000, "98.5", Decimal("9850"), id="quoted_per_10_units"),
            pytest.param(1, 10, "50", Decimal("500"), id="quoted_per_single_unit"),
            pytest.param(100, 1000, None, None, id="bond_without_reference"),
        ],
    )
    async def test_opening_market_value_normalizes_the_per_quote_reference_by_quote_base_quantity(self, monkeypatch, quote_base_quantity, original_quantity, reference_unit_price, expected_market_value):
        """B2: `reference_unit_price` is quoted per `quote_base_quantity` units of the asset, so the
        opening market value is original_quantity / quote_base_quantity × reference — the portfolio's
        `compute_holding_value`, normalized through the asset's own field, never a hard-coded /100.
        Multiplying the quote by the nominal gives 98 500 for the bond instead of 985. The reference
        itself is exported as quoted."""
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        lots = [_lot(lot_id=1, closing_date=None, original_quantity=original_quantity, open_quantity=original_quantity, reference_unit_price=reference_unit_price, reference_price_source="exact" if reference_unit_price is not None else None)]
        _patch_metadata(monkeypatch, _metadata(quote_base_quantity=quote_base_quantity))
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, lots, quote_base_quantity=quote_base_quantity))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        (row,) = envelope.payload["lots"]
        assert row["opening_reference_unit_price"] == reference_unit_price
        market_value = row["opening_market_value"]
        assert (Decimal(market_value) if market_value is not None else None) == expected_market_value

    def test_lot_row_money_fields_accept_null_as_unavailable(self):
        """B3b: the seven money fields a missing FX rate can leave unknown are nullable on the row, and keep the null.

        Null there means unavailable; a 0 would claim a recorded zero (no cost, no proceeds, no fee). EX-B1: the two the
        lot is born with are given once, the other five on each side of their FIFO/LIFO pair."""
        row = AssetLotDetailRow.model_validate(
            {
                "lot_ref": "L1",
                "opening_broker_id": 1,
                "opening_date": date(2025, 6, 1),
                "original_quantity": Decimal("10"),
                "open_quantity": _same(Decimal("4")),
                "realized_quantity": _same(Decimal("6")),
                "open_value": _same(None),
                "unrealized_pnl": _same(None),
                "total_pnl": _same(None),
                "net_total_pnl": _same(None),
                "value_source": _same(None),
                "net_metrics_status": _same("UNAVAILABLE"),
                "states": _same(()),
                "closing_date": _same(None),
                "current_custody": _same(()),
                **{name: _unknown(name) for name in _UNVALUED_LOT_ROW_FIELDS},
            }
        )

        assert {name: row.model_dump(mode="json")[name] for name in _UNVALUED_LOT_ROW_FIELDS} == {name: _unknown(name) for name in _UNVALUED_LOT_ROW_FIELDS}

    @pytest.mark.asyncio
    async def test_unvalued_lot_figures_are_exported_as_null_never_zero(self, monkeypatch):
        """B3b: a lot whose cost, proceeds, realized P&L, income, fees and taxes the lots analysis could not value in
        the target currency (a missing FX rate) reaches `asset.lot_detail` with those figures null. The builder passes
        the None through -- never a 0, which would read as a recorded zero -- and still exports the lot, its
        quantities and its UNAVAILABLE net metrics. A valued lot beside it keeps its figures."""
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        lots = [
            _lot(lot_id=1, opening_date=date(2025, 6, 1)),
            # partially closed: its closures had no rate either, so its proceeds and realized P&L are unknown too
            _unvalued_lot(lot_id=2, opening_date=date(2025, 7, 1), original_quantity=10, open_quantity=4),
        ]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, lots))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        rows = {row["lot_ref"]: row for row in envelope.payload["lots"]}
        assert set(rows) == {"L1", "L2"}  # by opening date: L1 the valued lot, L2 the unvalued one
        # The fake reads the same lots in FIFO and LIFO: each paired figure is null, or valued, on both sides.
        assert (rows["L2"]["original_quantity"], rows["L2"]["open_quantity"], rows["L2"]["net_metrics_status"]) == ("10", _same("4"), _same("UNAVAILABLE"))
        assert {name: rows["L2"][name] for name in _UNVALUED_LOT_ROW_FIELDS} == {name: _unknown(name) for name in _UNVALUED_LOT_ROW_FIELDS}
        assert {name: rows["L1"][name] for name in _UNVALUED_LOT_ROW_FIELDS} == {
            "opening_unit_price": "100",
            "original_cost": "1000",
            "cumulative_proceeds": _same("0"),
            "realized_pnl": _same("0"),
            "income": _same("0"),
            "allocated_fees": _same("0"),
            "allocated_taxes": _same("0"),
        }

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("case", "exported", "expected"),
        [
            pytest.param("all-valued", 2, 0, id="all-valued"),
            pytest.param("one-unvalued", 2, 1, id="one-unvalued"),
            pytest.param("unvalued-but-not-exported", 1, 0, id="unvalued-but-not-exported"),
        ],
    )
    async def test_lot_detail_counts_the_exported_lots_with_an_unknown_amount(self, monkeypatch, case, exported, expected):
        """B3b: `unavailable_amount_lot_count` counts the payload's lots with at least one of the seven nullable amounts
        unknown. The valued lots have no market price nor reference: their open value, P&L and opening reference/market
        value are None, which does not count -- those are unknown for other reasons, and stated elsewhere. A lot closed
        before the period is not in `lots`, so it does not count however unvalued."""
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        valued = _lot(lot_id=1, opening_date=date(2025, 6, 1))
        lots = {
            "all-valued": [valued, _lot(lot_id=2, opening_date=date(2025, 7, 1), original_quantity=10, open_quantity=4)],
            "one-unvalued": [valued, _unvalued_lot(lot_id=2, opening_date=date(2025, 7, 1), original_quantity=10, open_quantity=4)],
            "unvalued-but-not-exported": [valued, _unvalued_lot(lot_id=3, opening_date=date(2025, 7, 1), original_quantity=10, open_quantity=0, closing_date=date(2025, 12, 1))],
        }[case]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, lots))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        assert len(envelope.payload["lots"]) == exported
        assert envelope.payload.get("unavailable_amount_lot_count") == expected

    @pytest.mark.asyncio
    @pytest.mark.parametrize("row_field", list(_UNVALUED_LOT_ROW_FIELDS))
    async def test_lot_detail_counts_a_lot_with_only_one_unknown_amount(self, monkeypatch, row_field):
        """B3b: each of the seven nullable amounts, alone unknown, makes its lot count -- e.g. only the fees, on a lot a
        FEE pool split by trades in mixed currencies reaches."""
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        one_unknown = LotSummarySchema.model_validate({**_lot(lot_id=2, opening_date=date(2025, 7, 1)).model_dump(), _UNVALUED_LOT_ROW_FIELDS[row_field]: None})
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, [_lot(lot_id=1, opening_date=date(2025, 6, 1)), one_unknown]))
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.lot_detail", required=True)

        rows = {row["lot_ref"]: row for row in envelope.payload["lots"]}
        assert (set(rows), rows["L2"][row_field]) == ({"L1", "L2"}, _unknown(row_field))
        assert envelope.payload.get("unavailable_amount_lot_count") == 1

    @pytest.mark.asyncio
    async def test_lot_detail_unavailable_amount_lot_count_is_required_and_never_negative(self, monkeypatch):
        """B3b: a stated count, never a default. The builder's own payload validates; the same payload without the count,
        or with a negative one, does not."""
        scope = _scope(period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        _patch_lots(monkeypatch, _lots_response(scope, [_lot(lot_id=1)]))
        context = _make_context(scope, _make_async_session())
        payload = (await context.resolve("asset.lot_detail", required=True)).payload

        AssetLotDetailPayload.model_validate(payload)
        with pytest.raises(ValidationError):
            AssetLotDetailPayload.model_validate({name: value for name, value in payload.items() if name != "unavailable_amount_lot_count"})
        with pytest.raises(ValidationError):
            AssetLotDetailPayload.model_validate({**payload, "unavailable_amount_lot_count": -1})

    @pytest.mark.asyncio
    async def test_lot_detail_component_is_versioned_v6_in_registry_and_placeholder(self):
        """B3b bumped asset.lot_detail to version 3 (F6 had made it 2): seven of its money fields became nullable.
        J-12 (N81) bumps it to 4: it states `lot_reconstruction_status` and `failure_codes`, and a FAILED
        reconstruction exports no lot (before J-12: 3). 78 Q bumps it to 5: its lots count the owner's share of each
        broker, as the asset's positions (before 78 Q: 4). EX-B1 bumps it to 6: each lot gives FIFO and LIFO side by
        side (before EX-B1: 5).
        The real spec and the frozen catalog placeholder must move together -- the catalog checks their parity on
        import; this pins the number itself on both sides, so a revert, or a bump on one side only, cannot stay
        green. The catalog is imported here rather than at module level, so a parity failure on import reds this
        test only."""
        from backend.app.services.ai_export.components import catalog  # noqa: PLC0415 — test-local: a real/placeholder parity failure on import must red this test only

        real = next(spec for spec in asset_core.ASSET_CORE_COMPONENTS if spec.component_id == "asset.lot_detail")
        placeholder = next(spec for spec in catalog.ALL_FOUNDATION_COMPONENTS if spec.component_id == "asset.lot_detail")
        assert (real.version, placeholder.version) == (6, 6)


# =============================================================================
# Optional lot failure fails soft, no placeholder leaks
# =============================================================================


class TestOptionalLotFailureFailsSoft:
    @pytest.mark.asyncio
    async def test_lot_detail_failure_is_isolated_when_resolved_as_optional(self, monkeypatch):
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=[_holding(1)]))
        _patch_lots(monkeypatch, RuntimeError("lots analysis backend unavailable"))
        context = _make_context(scope, _make_async_session())

        result = await context.resolve("asset.lot_detail", required=False)

        assert result is None
        assert any(d.component_id == "asset.lot_detail" for d in context.diagnostics)

        # An unrelated required component in the same request still succeeds -
        # the lot failure never leaks a placeholder or breaks sibling components.
        positions_envelope = await context.resolve("asset.positions_by_broker", required=True)
        assert len(positions_envelope.payload["positions"]) == 1


# =============================================================================
# Memoization: one report/metadata load shared across every component
# =============================================================================


class TestMemoization:
    @pytest.mark.asyncio
    async def test_single_report_load_shared_across_every_dependent_component(self, monkeypatch):
        scope = _scope()
        holdings = [_holding(1)]
        contributions = PositionsContribution(positions=[_contribution(1)])
        metadata_calls = _patch_metadata(monkeypatch, _metadata())
        report_calls = _patch_report(monkeypatch, _report(scope, holdings=holdings, contribution=contributions))
        context = _make_context(scope, _make_async_session())

        for component_id in ("asset.position_scope", "asset.positions_by_broker", "asset.cost_value_pl", "asset.performance"):
            await context.resolve(component_id, required=True)

        assert len(report_calls) == 1
        assert len(metadata_calls) == 1

    @pytest.mark.asyncio
    async def test_single_metadata_load_shared_across_all_eight_components(self, monkeypatch):
        scope = _scope()
        holdings = [_holding(1)]
        metadata_calls = _patch_metadata(monkeypatch, _metadata())
        _patch_market_snapshot(monkeypatch, _price_results(observed_close=50))
        _patch_report(monkeypatch, _report(scope, holdings=holdings, contribution=PositionsContribution(positions=[_contribution(1)])))
        _patch_lots(monkeypatch, _lots_response(scope, []))
        context = _make_context(scope, _make_async_session())

        for component_id in (
            "asset.identity",
            "asset.market_snapshot",
            "asset.position_scope",
            "asset.provenance",
            "asset.positions_by_broker",
            "asset.cost_value_pl",
            "asset.performance",
            "asset.lot_detail",
        ):
            await context.resolve(component_id, required=True)

        assert len(metadata_calls) == 1


# =============================================================================
# Malicious free text remains inert data
# =============================================================================


class TestMaliciousTextRemainsData:
    @pytest.mark.asyncio
    async def test_identity_v2_exports_no_classification_even_when_the_asset_has_one(self, monkeypatch):
        """D5 (plan 68): `asset.identity` v2 carries no `classification` — the description, countries and sectors
        are profile voices now, exported by `asset.profile` (where the free-text `description` keeps the «verbatim,
        never interpreted» guarantee: `test_ai_export_components_asset_fx_integration.py`). The asset's metadata
        resource has no classification (D7a), and the identity payload declares none.

        Before D5: `payload["classification"]["short_description"]` was the text, verbatim."""
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        assert "classification" not in AssetMetadataResource.__dataclass_fields__
        context = _make_context(scope, _make_async_session())

        envelope = await context.resolve("asset.identity", required=True)

        assert "classification" not in envelope.payload
        assert "classification" not in asset_payloads.AssetIdentityPayload.model_fields
        # Everything else of the identity is unchanged.
        assert envelope.payload["asset_id"] == ASSET_ID
        assert envelope.payload["identifiers"]["ticker"] == "TST"


# =============================================================================
# D5 (plan 68): asset.identity v2, asset.profile v1 — the specs and the typed failure
# =============================================================================


def _profile_spec():
    """`asset_core.ASSET_PROFILE_SPEC`, read by name so that its absence reds the tests that need it, not the file."""
    spec = getattr(asset_core, "ASSET_PROFILE_SPEC", None)
    assert spec is not None, "asset_core.ASSET_PROFILE_SPEC is missing (D5: asset.profile v1)"
    return spec


class TestIdentityV2AndProfileSpecs:
    def test_identity_component_is_versioned_v2_in_registry_and_placeholder(self):
        """D5: the identity payload loses `classification`, so `asset.identity` moves to version 2 on the real spec
        AND the frozen catalog placeholder (before D5: 1 and 1). The catalog is imported here, so a parity failure on
        import reds this test only."""
        from backend.app.services.ai_export.components import catalog  # noqa: PLC0415 — test-local: a real/placeholder parity failure on import must red this test only

        placeholder = next(spec for spec in catalog.ALL_FOUNDATION_COMPONENTS if spec.component_id == "asset.identity")
        assert (asset_core.ASSET_IDENTITY_SPEC.version, placeholder.version) == (2, 2)

    def test_profile_spec_is_an_asset_core_component_with_the_contract_metadata(self):
        from backend.app.services.ai_export.components import catalog  # noqa: PLC0415 — test-local: a real/placeholder parity failure on import must red this test only

        spec = _profile_spec()
        assert spec in asset_core.ASSET_CORE_COMPONENTS
        payload_model = getattr(asset_payloads, "AssetProfilePayload", None)
        assert payload_model is not None, "asset_payloads.AssetProfilePayload is missing"
        assert spec.output_model is payload_model
        assert (spec.component_id, spec.version, spec.domains, spec.dependencies, spec.period_behavior) == (
            "asset.profile",
            1,
            frozenset({Domain.ASSET}),
            (),
            PeriodBehavior.WINDOWED,
        )
        placeholder = next((p for p in catalog.ALL_FOUNDATION_COMPONENTS if p.component_id == "asset.profile"), None)
        assert placeholder is not None, "components.catalog has no asset.profile placeholder"
        assert (placeholder.version, placeholder.domains, placeholder.dependencies, placeholder.period_behavior) == (1, frozenset({Domain.ASSET}), (), PeriodBehavior.WINDOWED)

    def test_profile_payload_is_strict_and_flat(self):
        """The top-level fields of the contract, and nothing else: unknown fields are refused (strict model)."""
        payload_model = getattr(asset_payloads, "AssetProfilePayload", None)
        assert payload_model is not None, "asset_payloads.AssetProfilePayload is missing"
        thinned_model = getattr(asset_payloads, "AssetProfileThinnedVoice", None)
        assert thinned_model is not None, "asset_payloads.AssetProfileThinnedVoice is missing"
        assert set(payload_model.model_fields) == {
            "asset_id",
            "no_profile_data",
            "history_starts_on",
            "source_semantics",
            "percentages",
            "amounts",
            "values",
            "weights",
            "coupon_schedule",
            "emptied",
            "thinned",
            "freshness",
        }
        assert set(thinned_model.model_fields) == {"voice", "changes_in_window"}
        freshness_model = getattr(asset_payloads, "AssetProfileFreshnessRow", None)
        assert freshness_model is not None, "asset_payloads.AssetProfileFreshnessRow is missing (D1d)"
        assert set(freshness_model.model_fields) == {"voice", "confirmed_on", "stale"}
        with pytest.raises(ValidationError):
            thinned_model.model_validate({"voice": "ter", "changes_in_window": 2, "extra": 1})

    @pytest.mark.asyncio
    async def test_profile_of_a_missing_asset_is_the_typed_not_found_failure(self, monkeypatch):
        """Like every other asset component, `asset.profile` resolves the asset first: a missing asset is the typed
        `AssetNotFoundError`, never an empty profile."""
        assert _profile_spec() in asset_core.ASSET_CORE_COMPONENTS
        scope = _scope()
        _patch_metadata(monkeypatch, AssetNotFoundError(f"Asset {ASSET_ID} not found"))
        context = _make_context(scope, _make_async_session())

        with pytest.raises(RequiredComponentBuildError) as exc_info:
            await context.resolve("asset.profile", required=True)

        # The chain: RequiredComponentBuildError.cause → ResourceLoadError.cause → AssetNotFoundError
        chain = []
        error: BaseException | None = exc_info.value
        while error is not None and len(chain) < 10:
            chain.append(error)
            error = getattr(error, "cause", None) or error.__cause__
        assert any(isinstance(link, AssetNotFoundError) for link in chain), [type(link).__name__ for link in chain]


# =============================================================================
# Deterministic output
# =============================================================================


class TestDeterministicOutput:
    @pytest.mark.asyncio
    async def test_same_inputs_produce_identical_payloads_across_independent_builds(self, monkeypatch):
        scope = _scope()
        holdings = [_holding(2), _holding(1)]
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))

        context_a = _make_context(scope, _make_async_session())
        context_b = _make_context(scope, _make_async_session())

        envelope_a = await context_a.resolve("asset.position_scope", required=True)
        envelope_b = await context_b.resolve("asset.position_scope", required=True)

        assert envelope_a.payload == envelope_b.payload


# =============================================================================
# Portfolio-role basis (asset.position_scope) — deterministic weight/role data
# =============================================================================


def _role(envelope) -> dict:
    """Extracts the serialized `portfolio_role` object from a position_scope envelope."""
    role = envelope.payload["portfolio_role"]
    assert role is not None
    return role


class TestPortfolioRoleBasis:
    @pytest.mark.asyncio
    async def test_single_broker_whole_portfolio_asset_is_full_weight(self, monkeypatch):
        scope = _scope()
        # Only this asset is held -> it IS the whole portfolio (ratio == 1).
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=(_holding(1, current_value=500),)))
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        assert role["broker_scope_mode"] == "OWNED_BROKERS"
        assert role["target_currency"] == CURRENCY
        assert role["valuation_basis"] == "current_market_value"
        assert role["denominator_basis"] == "gross_absolute_open_position_value"
        assert role["asset_market_value"] == "500"
        assert role["asset_gross_absolute_value"] == "500"
        assert role["portfolio_gross_absolute_value"] == "500"
        assert role["portfolio_weight_ratio"] == "1"
        assert role["position_leg_count"] == 1
        assert role["broker_count"] == 1
        assert role["unavailable"] == []

    @pytest.mark.asyncio
    async def test_multi_broker_duplicate_asset_legs_aggregated_once(self, monkeypatch):
        scope = _scope()
        # Same asset across three brokers + one unrelated asset leg in the portfolio.
        holdings = (
            _holding(1, current_value=200),
            _holding(2, current_value=300),
            _holding(3, current_value=500),
            _holding(1, asset_id=99, current_value=1000),
        )
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        # Asset legs aggregated once: 200 + 300 + 500.
        assert role["asset_market_value"] == "1000"
        assert role["asset_gross_absolute_value"] == "1000"
        assert role["position_leg_count"] == 3
        assert role["broker_count"] == 3
        # Denominator spans the whole scoped portfolio incl. the unrelated asset.
        assert role["portfolio_gross_absolute_value"] == "2000"
        assert role["portfolio_weight_ratio"] == "0.5"

    @pytest.mark.asyncio
    async def test_scoped_vs_whole_portfolio_denominator(self, monkeypatch):
        # Whole portfolio: asset (500) + other (1500) -> ratio 0.25.
        whole_holdings = (_holding(1, current_value=500), _holding(2, asset_id=99, current_value=1500))
        scope_whole = _scope()
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope_whole, holdings=whole_holdings))
        context_whole = _make_context(scope_whole, _make_async_session())
        role_whole = _role(await context_whole.resolve("asset.position_scope", required=True))

        assert role_whole["broker_scope_mode"] == "OWNED_BROKERS"
        assert role_whole["portfolio_gross_absolute_value"] == "2000"
        assert role_whole["portfolio_weight_ratio"] == "0.25"

        # Broker-scoped: PortfolioService returns only broker 1's leg (the asset).
        scope_scoped = _scope(broker_scope=(1,))
        _patch_report(monkeypatch, _report(scope_scoped, holdings=(_holding(1, current_value=500),)))
        context_scoped = _make_context(scope_scoped, _make_async_session())
        role_scoped = _role(await context_scoped.resolve("asset.position_scope", required=True))

        assert role_scoped["broker_scope_mode"] == "REQUESTED_BROKERS"
        assert role_scoped["portfolio_gross_absolute_value"] == "500"
        assert role_scoped["portfolio_weight_ratio"] == "1"

    @pytest.mark.asyncio
    async def test_short_negative_values_use_gross_absolute_semantics(self, monkeypatch):
        scope = _scope()
        # A short/negative leg for another asset must contribute its magnitude,
        # never cancel the asset's long value in the denominator.
        holdings = (
            _holding(1, quantity=10, current_value=600),
            _holding(2, asset_id=99, quantity=-4, current_value=-400),
        )
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        assert role["asset_market_value"] == "600"
        assert role["asset_gross_absolute_value"] == "600"
        # Gross absolute denominator = |600| + |-400| = 1000 (not net 200).
        assert role["portfolio_gross_absolute_value"] == "1000"
        assert role["portfolio_weight_ratio"] == "0.6"

    @pytest.mark.asyncio
    async def test_asset_own_short_leg_nets_value_but_gross_is_magnitude(self, monkeypatch):
        scope = _scope()
        # This asset itself has a long and a short leg across brokers.
        holdings = (
            _holding(1, quantity=10, current_value=500),
            _holding(2, quantity=-3, current_value=-150),
        )
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        assert role["asset_market_value"] == "350"  # net 500 + (-150)
        assert role["asset_gross_absolute_value"] == "650"  # |500| + |-150|
        assert role["portfolio_gross_absolute_value"] == "650"
        assert role["position_leg_count"] == 2
        assert role["broker_count"] == 2

    @pytest.mark.asyncio
    async def test_empty_portfolio_ratio_unavailable_not_zero(self, monkeypatch):
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=()))
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        assert role["asset_market_value"] == "0"
        assert role["portfolio_gross_absolute_value"] == "0"
        assert role["portfolio_weight_ratio"] is None
        assert role["position_leg_count"] == 0
        assert role["broker_count"] == 0
        reasons = {u["field"]: u["reason"] for u in role["unavailable"]}
        assert "portfolio_weight_ratio" in reasons
        assert "zero" in reasons["portfolio_weight_ratio"].lower()

    @pytest.mark.asyncio
    async def test_missing_asset_valuation_yields_unavailable_reason_not_zero(self, monkeypatch):
        scope = _scope()
        # One of the asset's legs has no current_value.
        holdings = (
            _holding(1, current_value=500),
            _holding(2, current_value=None),
        )
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        assert role["asset_market_value"] is None
        assert role["asset_gross_absolute_value"] is None
        assert role["portfolio_weight_ratio"] is None
        # Leg count still reflects both brokers hold the asset.
        assert role["position_leg_count"] == 2
        reasons = {u["field"]: u["reason"] for u in role["unavailable"]}
        assert "asset_market_value" in reasons
        assert "portfolio_weight_ratio" in reasons

    @pytest.mark.asyncio
    async def test_missing_portfolio_leg_valuation_breaks_denominator_only(self, monkeypatch):
        scope = _scope()
        # This asset is fully valued, but an unrelated portfolio leg is not.
        holdings = (
            _holding(1, current_value=500),
            _holding(3, asset_id=99, current_value=None),
        )
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        assert role["asset_market_value"] == "500"
        assert role["asset_gross_absolute_value"] == "500"
        assert role["portfolio_gross_absolute_value"] is None
        assert role["portfolio_weight_ratio"] is None
        reasons = {u["field"]: u["reason"] for u in role["unavailable"]}
        assert "portfolio_gross_absolute_value" in reasons
        assert "portfolio_weight_ratio" in reasons

    @pytest.mark.asyncio
    async def test_ratio_reconciles_with_numerator_and_denominator(self, monkeypatch):
        scope = _scope()
        holdings = (
            _holding(1, current_value=333),
            _holding(2, asset_id=99, current_value=667),
        )
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        numerator = Decimal(role["asset_gross_absolute_value"])
        denominator = Decimal(role["portfolio_gross_absolute_value"])
        ratio = Decimal(role["portfolio_weight_ratio"])
        # Backend precomputes the ratio; it reconciles with the exposed basis.
        assert numerator == Decimal("333")
        assert denominator == Decimal("1000")
        assert ratio == numerator / denominator

    @pytest.mark.asyncio
    async def test_ratio_is_precomputed_backend_value_no_frontend_calc(self, monkeypatch):
        scope = _scope()
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(
            monkeypatch,
            _report(scope, holdings=(_holding(1, current_value=250), _holding(2, asset_id=99, current_value=750))),
        )
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        # Every value a renderer needs is already present as data (string
        # Decimal / int), so the frontend never has to compute the weight.
        assert isinstance(role["portfolio_weight_ratio"], str)
        assert role["portfolio_weight_ratio"] == "0.25"
        assert isinstance(role["position_leg_count"], int)
        assert isinstance(role["broker_count"], int)

    @pytest.mark.asyncio
    async def test_denominator_delegates_user_and_broker_access_to_portfolio_service(self, monkeypatch):
        # The portfolio denominator is only ever what PortfolioService returns
        # for this user_id + broker scope, so access control is never bypassed.
        scope = _scope(user_id=7, broker_scope=(1, 2))
        _patch_metadata(monkeypatch, _metadata())
        captured: dict = {}

        async def _fake_get_report(self, user_id, query):  # noqa: ARG001
            captured["user_id"] = user_id
            captured["broker_ids"] = query.broker_ids
            return _report(scope, holdings=(_holding(1, current_value=500),))

        monkeypatch.setattr(PortfolioService, "get_report", _fake_get_report)
        context = _make_context(scope, _make_async_session())

        role = _role(await context.resolve("asset.position_scope", required=True))

        assert captured["user_id"] == 7
        assert captured["broker_ids"] == [1, 2]
        assert role["broker_scope_mode"] == "REQUESTED_BROKERS"
        assert role["portfolio_gross_absolute_value"] == "500"

    @pytest.mark.asyncio
    async def test_role_deterministic_across_independent_builds(self, monkeypatch):
        scope = _scope()
        holdings = (_holding(2, current_value=300), _holding(1, current_value=200), _holding(3, asset_id=99, current_value=500))
        _patch_metadata(monkeypatch, _metadata())
        _patch_report(monkeypatch, _report(scope, holdings=holdings))

        context_a = _make_context(scope, _make_async_session())
        context_b = _make_context(scope, _make_async_session())
        role_a = _role(await context_a.resolve("asset.position_scope", required=True))
        role_b = _role(await context_b.resolve("asset.position_scope", required=True))

        assert role_a == role_b
