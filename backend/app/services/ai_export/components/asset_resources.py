"""Typed raw resources and `ResourceKey` loaders for the Asset core components.

This module owns the Asset-domain (workstream E2, "Asset core" wave)
request-scoped raw resource loaders for the eight non-technical
`ComponentSpec` builders in `asset_core.py`:
`asset.identity`, `asset.market_snapshot`, `asset.position_scope`,
`asset.provenance`, `asset.positions_by_broker`, `asset.cost_value_pl`,
`asset.performance`, `asset.lot_detail`.

Deliberately kept separate from `backend.app.services.ai_export.components.
resources` (the shared cross-domain resource module). Technical prices use a
native-market series, while `asset.market_snapshot` uses a distinct
target-currency request because the two consumers have different currency
semantics.

Every loader is a plain callable `(AsyncSession) -> Awaitable[T]` meant to be
passed to `BuildContext.db_resource`, which memoizes it (success or failure)
for the lifetime of one request - see `backend.app.services.ai_export.
dependencies.BuildContext`. No loader here ever serializes a raw resource
directly as a section payload; that is the job of the builders in
`asset_core.py`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date as Date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, AssetProviderAssignment
from backend.app.schemas.common import Currency, DateRangeModel, OpenDateRangeModel
from backend.app.schemas.portfolio.lots import LotAnalysisType, LotsAnalysisMethodsResponse
from backend.app.schemas.portfolio.report import PortfolioReportQuery, PortfolioReportResponse
from backend.app.schemas.prices import FAPriceQueryItem, FAPriceQueryResult
from backend.app.services.ai_export.components.broker_scope import scope_broker_ids
from backend.app.services.ai_export.components.payloads.lot_methods import LOT_MATCHING_METHODS
from backend.app.services.ai_export.components.payloads.portfolio_broker import counts_ownership_share
from backend.app.services.ai_export.components.resources import PriceResultsResource
from backend.app.services.ai_export.components.types import BuildScope, ResourceKey
from backend.app.services.assets.manager import AssetSourceManager
from backend.app.services.assets.profile.freshness import VoiceFreshness, holding_now, voice_freshness
from backend.app.services.assets.profile.store import ProfileStep, first_read_days, profile_today, read_steps
from backend.app.services.financial_math.portfolio.scope_reads import PortfolioReads
from backend.app.services.financial_math.valuation import normalize_quote_base_quantity
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService
from backend.app.services.portfolio.portfolio_service import PortfolioService


class AssetNotFoundError(ValueError):
    """Typed failure raised when `BuildScope.asset_id` has no matching `Asset` row.

    Every Asset-core component (see `asset_core.py`) resolves
    `ASSET_METADATA_RESOURCE` before doing anything else, so this failure is
    consistently surfaced (wrapped as `ResourceLoadError`/
    `RequiredComponentBuildError` by `BuildContext`) regardless of which
    component_id a caller happens to request first - not only `asset.identity`.
    """


@dataclass(frozen=True, slots=True)
class AssetMetadataResource:
    """Extracted, immutable snapshot of one `Asset` row plus its provider assignment (if any).

    Deliberately holds plain scalar/tuple values rather than the live ORM
    `Asset` instance: builders consuming this resource must never trigger a
    lazy-load or otherwise touch the session outside `db_resource`'s
    serialization boundary.
    """

    asset_id: int
    display_name: str
    currency: str
    asset_type: str
    quote_base_quantity: int
    active: bool
    identifier_isin: str | None
    identifier_ticker: str | None
    identifier_cusip: str | None
    identifier_sedol: str | None
    identifier_figi: str | None
    identifier_other: tuple[str, ...]
    provider_code: str | None
    provider_identifier: str | None
    provider_identifier_type: str | None
    provider_last_fetch_date: Date | None


@dataclass(frozen=True, slots=True)
class AssetTotalReturnResource:
    """The period return of one asset over all the brokers of the scope: None when it has none."""

    period_pnl_percent: Decimal | None


def load_asset_metadata(scope: BuildScope):
    """Builds the `db_resource` loader for `ASSET_METADATA_RESOURCE`.

    Raises `AssetNotFoundError` if `scope.asset_id` has no matching `Asset`
    row - the canonical "missing asset" typed failure every Asset-core
    component guards against.
    """

    async def _load(session: AsyncSession) -> AssetMetadataResource:
        asset = await session.get(Asset, scope.asset_id)
        if asset is None:
            raise AssetNotFoundError(f"Asset {scope.asset_id} not found")

        assignment_stmt = select(AssetProviderAssignment).where(AssetProviderAssignment.asset_id == scope.asset_id)
        assignment = (await session.execute(assignment_stmt)).scalars().first()

        return AssetMetadataResource(
            asset_id=scope.asset_id,
            display_name=asset.display_name,
            currency=asset.currency,
            asset_type=str(asset.asset_type.value if hasattr(asset.asset_type, "value") else asset.asset_type),
            quote_base_quantity=normalize_quote_base_quantity(asset.quote_base_quantity),
            active=asset.active,
            identifier_isin=asset.identifier_isin,
            identifier_ticker=asset.identifier_ticker,
            identifier_cusip=asset.identifier_cusip,
            identifier_sedol=asset.identifier_sedol,
            identifier_figi=asset.identifier_figi,
            identifier_other=tuple(asset.identifier_other or ()),
            provider_code=assignment.provider_code if assignment else None,
            provider_identifier=assignment.identifier if assignment else None,
            provider_identifier_type=(str(assignment.identifier_type.value if hasattr(assignment.identifier_type, "value") else assignment.identifier_type) if assignment else None),
            provider_last_fetch_date=(assignment.last_fetch_at.date() if assignment and assignment.last_fetch_at else None),
        )

    return _load


@dataclass(frozen=True, slots=True)
class AssetPriceObservationData:
    """One observed daily close price for the asset, in its native currency."""

    date: Date
    close: Decimal
    currency: str
    source_plugin_key: str


@dataclass(frozen=True, slots=True)
class AssetMarketSnapshotResource:
    """Latest observed price (native currency) plus its target-currency conversion, if any.

    `observation` is `None` when no priced observation exists at or before
    `snapshot_as_of` - a valid, empty-but-successful outcome (see the
    component-runtime "empty is a property of the data" semantics), never a
    build failure by itself. FX conversion failures (e.g. no rate available)
    DO propagate as build failures - see `market_snapshot_from_price_result`.
    """

    observation: AssetPriceObservationData | None
    converted_amount: Currency | None
    conversion_rate_date: Date | None
    conversion_direction: str | None  # "identity" | "direct" | "inverse"
    conversion_backward_fill_applied: bool | None


_EMPTY_MARKET_SNAPSHOT = AssetMarketSnapshotResource(
    observation=None,
    converted_amount=None,
    conversion_rate_date=None,
    conversion_direction=None,
    conversion_backward_fill_applied=None,
)


def market_snapshot_from_price_result(result: FAPriceQueryResult | None, scope: BuildScope) -> AssetMarketSnapshotResource:
    """Derives the observed-price market snapshot from an already-loaded `FAPriceQueryResult`.

    Consolidates what used to be this module's own raw-SQL `PriceHistory`
    query (single most-recent-row lookup) into the *same* canonical
    `PriceResultsResource` the technical sibling wave loads via
    `backend.app.services.ai_export.components.technical_shared.
    load_asset_price_results` (`ASSET_PRICE_RESULTS_RESOURCE`): both
    `asset.market_snapshot` and `asset.ohlc_returns`/`asset.indicators`/
    `asset.states_events` now share one DB read per request for Asset
    prices, regardless of which component resolves it first (parent
    integration gate, requirement 4).

    Selects the most recent point at or before `scope.snapshot_as_of` whose
    *price* was genuinely observed on that calendar date -
    `point.backward_fill_info is None` (no backward-fill of any kind) or
    `point.backward_fill_info.days_back == 0` (the composed
    `AssetBackwardFillInfo` may still carry a *separate* `fx_days_back > 0`
    when only the currency conversion fell back to an older FX rate - see
    `AssetBackwardFillInfo`'s decoupled price/FX staleness dimensions -
    the price itself was not carried forward from an earlier trading day
    either way). A point with `days_back > 0` (the asset price itself was
    backward-filled) is never selected, even when no earlier genuinely
    observed point exists within the loaded range: `observation=None`
    remains a valid, empty-but-successful outcome, exactly like the
    previous "no PriceHistory row" case.

    `native_price`/`native_currency` are recovered from
    `original_close`/`original_currency` when the bulk loader already
    converted the point to `scope.target_currency` (both are `None` when no
    conversion happened, i.e. the asset's own currency already IS
    `scope.target_currency`) - this module never re-derives or re-fetches
    the native-currency price separately.
    """
    if result is None or not result.prices:
        return _EMPTY_MARKET_SNAPSHOT

    candidates = [point for point in result.prices if point.date <= scope.snapshot_as_of and (point.backward_fill_info is None or point.backward_fill_info.days_back == 0)]
    if not candidates:
        return _EMPTY_MARKET_SNAPSHOT

    point = max(candidates, key=lambda candidate: candidate.date)
    native_currency = point.original_currency or point.currency
    native_close = point.original_close if point.original_close is not None else point.close
    observation = AssetPriceObservationData(date=point.date, close=native_close, currency=native_currency, source_plugin_key=point.source_plugin_key)

    if native_currency == scope.target_currency:
        return AssetMarketSnapshotResource(
            observation=observation,
            converted_amount=Currency(code=scope.target_currency, amount=point.close),
            conversion_rate_date=point.date,
            conversion_direction="identity",
            conversion_backward_fill_applied=False,
        )

    bfi = point.backward_fill_info
    fx_rate_date = bfi.fx_rate_date if bfi is not None and bfi.fx_rate_date is not None else point.date
    fx_backward_fill_applied = bool(bfi is not None and bfi.fx_days_back is not None and bfi.fx_days_back > 0)
    direction = "direct" if native_currency < scope.target_currency else "inverse"
    return AssetMarketSnapshotResource(
        observation=observation,
        converted_amount=Currency(code=scope.target_currency, amount=point.close),
        conversion_rate_date=fx_rate_date,
        conversion_direction=direction,
        conversion_backward_fill_applied=fx_backward_fill_applied,
    )


def load_asset_report(scope: BuildScope, reads: PortfolioReads | None = None):
    """Builds the `db_resource` loader for `ASSET_REPORT_RESOURCE`.

    Runs `PortfolioService.get_report` exactly once per request (memoized by
    `BuildContext.db_resource`), scoped to `scope.broker_scope` (empty =
    no broker, 78 L10b) and the AI Export period, with
    `include_positions_contribution=True` so per-asset period P&L
    attribution is available without a second engine run. Holdings/
    contributions are filtered down to `scope.asset_id` by each consuming
    builder in `asset_core.py`, not here - this resource is intentionally
    scope-wide (shared by `position_scope`, `positions_by_broker`,
    `cost_value_pl` and `performance`) so it is loaded at most once. An empty
    scope holds no broker (78 L10b): `scope_broker_ids` refuses it.
    """

    async def _load(session: AsyncSession) -> PortfolioReportResponse:
        query = PortfolioReportQuery(
            broker_ids=scope_broker_ids(scope, reader="asset report"),
            date_range=OpenDateRangeModel(start=scope.period_start, end=scope.period_end),
            target_currency=scope.target_currency,
            include_summary=True,
            include_history=False,
            include_allocation_history=False,
            include_breakdown=False,
            include_positions_contribution=True,
        )
        return await PortfolioService(session, reads).get_report(user_id=scope.user_id, query=query)

    return _load


def load_asset_total_return(scope: BuildScope, reads: PortfolioReads | None = None):
    """Builds the `db_resource` loader for `ASSET_TOTAL_RETURN_RESOURCE`: the asset's period return over all its brokers.

    The row «Global» shows on the Dashboard: the report of `load_asset_report` with one row per asset, its contribution
    alone, so the two resolve the same days, shares and engine run. The brokers' rows cannot give it: what one of them sent to another is in the
    receiver's base, and counts once for the asset (`financial_math.portfolio.asset_groups.group_contributions`).
    """

    async def _load(session: AsyncSession) -> AssetTotalReturnResource:
        query = PortfolioReportQuery(
            broker_ids=scope_broker_ids(scope, reader="asset total return"),
            date_range=OpenDateRangeModel(start=scope.period_start, end=scope.period_end),
            target_currency=scope.target_currency,
            include_summary=False,
            include_history=False,
            include_allocation_history=False,
            include_breakdown=False,
            include_positions_contribution=True,
            group_by="asset",
        )
        report = await PortfolioService(session, reads).get_report(user_id=scope.user_id, query=query)
        rows = report.positions_contribution.positions if report.positions_contribution is not None else ()
        return AssetTotalReturnResource(period_pnl_percent=next((row.period_pnl_percent for row in rows if row.asset_id == scope.asset_id), None))

    return _load


def load_asset_market_prices(scope: BuildScope):
    """Build the target-currency price loader for `asset.market_snapshot`."""

    async def _load(session: AsyncSession) -> PriceResultsResource:
        results = await AssetSourceManager.get_prices_bulk(
            [
                FAPriceQueryItem(
                    asset_id=scope.asset_id,  # type: ignore[arg-type]
                    date_range=DateRangeModel(
                        start=scope.period_start,
                        end=scope.period_end,
                    ),
                    include_price=True,
                    include_events=False,
                    target_currency=scope.target_currency,
                )
            ],
            session,
        )
        return PriceResultsResource.from_results(results)

    return _load


def load_asset_lots(scope: BuildScope):
    """Builds the `db_resource` loader for `ASSET_LOTS_RESOURCE` (LOT_SUMMARY only, FIFO and LIFO: EX-B1).

    Requests the full lot history (`date_from=None`) up to
    `scope.period_end` so `asset_core.build_lot_detail` can apply the
    "all open/partial + closed with closing_date >= period_start" rule
    itself - restricting `date_from` here would silently drop lots this
    component is required to retain.
    """

    async def _load(session: AsyncSession) -> LotsAnalysisMethodsResponse:
        return await LotsAnalysisService(session).get_lots_analysis_methods(
            user_id=scope.user_id,
            asset_id=scope.asset_id,  # type: ignore[arg-type]  # ASSET scope guarantees asset_id is set
            broker_ids=scope_broker_ids(scope, reader="asset lots"),
            date_from=None,
            date_to=scope.period_end,
            target_currency=scope.target_currency,
            selected_lot_ids=None,
            requested_analyses=[LotAnalysisType.LOT_SUMMARY],
            # EX-B1 (J-10): the lot table gives FIFO and LIFO side by side; one replay request answers both.
            matching_methods=LOT_MATCHING_METHODS,
            # 78 Q: the lots at the owner's share of each broker, as the asset's positions (`load_asset_report`)
            apply_ownership_share=counts_ownership_share(scope),
        )

    return _load


@dataclass(frozen=True, slots=True)
class AssetProfileResource:
    """The asset's profile in the export period (plan 68, D5): each voice's steps, never carried back, and the first day
    its profile has (None: no row at all)."""

    steps: Mapping[str, tuple[ProfileStep, ...]]
    history_starts_on: Date | None
    # D1d: for the volatile voices whose last step in the window holds «now», how fresh «now» is
    freshness: Mapping[str, VoiceFreshness] = field(default_factory=dict)


def load_asset_profile(scope: BuildScope):
    """Builds the `db_resource` loader for `ASSET_PROFILE_RESOURCE`: the steps of every voice in
    ``[period_start, period_end]``, facts only (no carry-back, plan I18), and how fresh «now» is for the volatile voices
    whose last step in the window holds it (D1d)."""

    async def _load(session: AsyncSession) -> AssetProfileResource:
        asset_id: int = scope.asset_id  # type: ignore[assignment]  # ASSET scope guarantees asset_id is set
        window = DateRangeModel(start=scope.period_start, end=scope.period_end)
        steps = (await read_steps(session, [asset_id], window)).get(asset_id, {})
        first = (await first_read_days(session, [asset_id])).get(asset_id)
        known = (await voice_freshness(session, [asset_id], today=await profile_today(session))).get(asset_id, {})
        fresh = {voice: now for voice, voice_steps in steps.items() if (now := holding_now(known.get(voice), voice_steps)) is not None}
        return AssetProfileResource(steps={voice: tuple(voice_steps) for voice, voice_steps in steps.items()}, history_starts_on=first, freshness=fresh)

    return _load


ASSET_METADATA_RESOURCE = ResourceKey("asset.core.metadata", AssetMetadataResource)
ASSET_PROFILE_RESOURCE = ResourceKey("asset.core.profile", AssetProfileResource)
ASSET_REPORT_RESOURCE = ResourceKey("asset.core.report", PortfolioReportResponse)
ASSET_TOTAL_RETURN_RESOURCE = ResourceKey("asset.core.total_return", AssetTotalReturnResource)
ASSET_LOTS_RESOURCE = ResourceKey("asset.core.lots", LotsAnalysisMethodsResponse)
ASSET_MARKET_PRICES_RESOURCE = ResourceKey(
    "asset.core.market_prices",
    PriceResultsResource,
)


def scoped_holdings(report: PortfolioReportResponse, asset_id: int) -> Sequence:
    """Deterministically ordered (by broker_id) holdings for `asset_id` within `report`."""
    holdings = [] if report.summary is None else [h for h in report.summary.holdings if h.asset_id == asset_id and h.broker_id is not None]
    return tuple(sorted(holdings, key=lambda h: h.broker_id))


def all_open_holdings(report: PortfolioReportResponse) -> Sequence:
    """Every open-position holding leg in the scoped report, ordered by (asset_id, broker_id).

    Unlike `scoped_holdings` (which narrows to one asset), this returns the
    whole scoped-portfolio open-position universe the `asset.position_scope`
    portfolio-role denominator aggregates over. The report is already scoped
    to `BuildScope.broker_scope` at load time (see `load_asset_report`), so
    this is exactly the accessible/whole or broker-scoped portfolio depending
    on whether a broker scope was requested. Legs with a `None` `broker_id`
    (broker-less reconciliation rows) are excluded, matching `scoped_holdings`.
    """
    holdings = [] if report.summary is None else [h for h in report.summary.holdings if h.broker_id is not None]
    return tuple(sorted(holdings, key=lambda h: (h.asset_id, h.broker_id)))


def scoped_contributions(report: PortfolioReportResponse, asset_id: int) -> Sequence:
    """Deterministically ordered (by broker_id) period contributions for `asset_id` within `report`."""
    if report.positions_contribution is None:
        return ()
    contributions = [c for c in report.positions_contribution.positions if c.asset_id == asset_id]
    return tuple(sorted(contributions, key=lambda c: c.broker_id))


__all__ = [
    "ASSET_LOTS_RESOURCE",
    "ASSET_MARKET_PRICES_RESOURCE",
    "ASSET_METADATA_RESOURCE",
    "ASSET_REPORT_RESOURCE",
    "ASSET_TOTAL_RETURN_RESOURCE",
    "AssetMarketSnapshotResource",
    "AssetMetadataResource",
    "AssetNotFoundError",
    "AssetPriceObservationData",
    "AssetTotalReturnResource",
    "all_open_holdings",
    "load_asset_lots",
    "load_asset_market_prices",
    "load_asset_metadata",
    "load_asset_report",
    "load_asset_total_return",
    "market_snapshot_from_price_result",
    "scoped_contributions",
    "scoped_holdings",
]
