"""Price and signal loading for one asset, and the held-asset universe of a Portfolio or Broker."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.report import PortfolioReportResponse
from backend.app.schemas.portfolio.summary import AssetPeriodContribution
from backend.app.schemas.prices import FAPriceQueryItem
from backend.app.services.ai_export.components.payloads.portfolio_broker import load_portfolio_report
from backend.app.services.ai_export.components.resources import (
    ASSET_PRICE_RESULTS_RESOURCE,
    BROKER_PRICE_RESULTS_RESOURCE,
    BROKER_REPORT_RESOURCE,
    PORTFOLIO_PRICE_RESULTS_RESOURCE,
    PORTFOLIO_REPORT_RESOURCE,
    PriceResultsResource,
)
from backend.app.services.ai_export.components.technical_shared.bundles import build_asset_annotation_requests, build_asset_signal_requests
from backend.app.services.ai_export.components.technical_shared.series_processes import load_price_results, read_what_is_shared_out
from backend.app.services.ai_export.components.types import Domain, ResourceKey
from backend.app.services.ai_export.dependencies import (
    BuildContext,
)
from backend.app.services.assets.manager import AssetSourceManager
from backend.app.services.financial_math.weights import gross_weights

# =============================================================================
# Asset (single target) price + signal loading
# =============================================================================


async def load_asset_price_results(context: BuildContext) -> PriceResultsResource:
    """Loads a homogeneous native-market series plus curated signals.

    Warm-up is computed internally by `AssetSourceManager.get_prices_bulk` from
    the `SignalService` plan, and the returned `result.prices`/signal series are
    already sliced to the requested visible period. Financial valuation uses a
    separate target-currency resource so technical calculations never mix
    native and converted observations.
    """
    scope = context.scope
    assert scope is not None and scope.asset_id is not None

    async def _loader(session: AsyncSession) -> PriceResultsResource:
        item = FAPriceQueryItem(
            asset_id=scope.asset_id,
            date_range=DateRangeModel(start=scope.period_start, end=scope.period_end),
            include_price=True,
            include_events=False,
            target_currency=None,
            signals=list(build_asset_signal_requests()),
            annotation_requests=list(build_asset_annotation_requests()),
        )
        results = await AssetSourceManager.get_prices_bulk([item], session)
        return PriceResultsResource.from_results(results)

    return await context.db_resource(ASSET_PRICE_RESULTS_RESOURCE, _loader)


# =============================================================================
# Portfolio/Broker held-asset universe + bulk price/signal loading
# =============================================================================


async def load_portfolio_or_broker_report(context: BuildContext, *, report_key: ResourceKey[PortfolioReportResponse]) -> PortfolioReportResponse:
    """Loads the `PortfolioReportResponse` backing `PORTFOLIO_REPORT_RESOURCE`/`BROKER_REPORT_RESOURCE`.

    Delegates to the sibling Portfolio/Broker financial workstream's own
    shared `load_portfolio_report` helper (`payloads/portfolio_broker.py`)
    instead of re-implementing a second, differently-scoped loader for the
    same resource key: both workstreams then request the *same*
    `PortfolioReportQuery` shape (summary+history+breakdown+positions
    contribution) under the *same* key, so `BuildContext.db_resource`'s "at
    most once per request" memoization is correctness-safe regardless of
    which sibling component resolves it first (requirement 5) - unlike the
    hand-rolled FX rate series case (see `_FX_TECHNICAL_RATE_SERIES_RESOURCE`),
    reusing the exact same loader here removes the race entirely rather than
    just working around it.
    """
    scope = context.scope
    assert scope is not None
    return await load_portfolio_report(context, scope, report_key)


def eligible_positions(report: PortfolioReportResponse) -> tuple[AssetPeriodContribution, ...]:
    """Currently-held positions at period end: not fully sold and a non-zero end value.

    Analyzes the *complete* eligible universe - no Compact-level asset
    selection (requirement 5).
    """
    contribution = report.positions_contribution
    if contribution is None:
        return ()
    return tuple(position for position in contribution.positions if not position.is_fully_sold and position.end_value is not None and position.end_value != 0)


def eligible_asset_ids(positions: Sequence[AssetPeriodContribution]) -> tuple[int, ...]:
    return tuple(sorted({position.asset_id for position in positions}))


def period_position_leg_count(report: PortfolioReportResponse) -> int:
    """Count of period ``(broker_id, asset_id)`` position-contribution legs before eligibility.

    One leg per contribution row, so the *same* asset held at two brokers
    counts as two legs, and a leg that was fully sold *inside* the period is
    still counted (it contributed period P&L). This is the raw pre-eligibility
    leg denominator - NOT a unique-asset count (see
    `period_contributor_asset_count`) and NOT the currently-held eligible
    universe (see `eligible_positions`).
    """
    contribution = report.positions_contribution
    return len(contribution.positions) if contribution is not None else 0


def period_contributor_asset_count(report: PortfolioReportResponse) -> int:
    """Count of unique asset IDs across ALL period contribution legs before eligibility.

    Broker-deduplicated over the same raw pre-eligibility legs counted by
    `period_position_leg_count` (so an asset held at two brokers counts once,
    and an asset fully sold inside the period still counts). Always
    ``<= period_position_leg_count`` and ``>= eligible_asset_count``.
    """
    contribution = report.positions_contribution
    if contribution is None:
        return 0
    return len({position.asset_id for position in contribution.positions})


def compute_nav_weights(positions: Sequence[AssetPeriodContribution]) -> Mapping[int, Decimal]:
    """Gross (absolute) NAV weight per asset_id, so leveraged/short positions still weigh in.

    Returns an empty mapping when total gross exposure is zero (e.g. an
    all-cash or genuinely empty eligible universe).
    """
    gross_by_asset: dict[int, Decimal] = {}
    for position in positions:
        if position.end_value is None:
            continue
        gross_by_asset[position.asset_id] = gross_by_asset.get(
            position.asset_id,
            Decimal(0),
        ) + abs(position.end_value)

    return MappingProxyType(gross_weights(dict(sorted(gross_by_asset.items()))))


def _series_items(context: BuildContext, asset_ids: Sequence[int]) -> list[FAPriceQueryItem]:
    """What an export asks about each held asset: its prices and the curated signals over the period."""
    scope = context.scope
    assert scope is not None
    signals = list(build_asset_signal_requests())
    annotations = list(build_asset_annotation_requests())
    return [
        FAPriceQueryItem(
            asset_id=asset_id,
            date_range=DateRangeModel(start=scope.period_start, end=scope.period_end),
            include_price=True,
            include_events=False,
            target_currency=None,
            signals=signals,
            annotation_requests=annotations,
        )
        for asset_id in asset_ids
    ]


@dataclass(frozen=True, slots=True)
class TechnicalUniverseBundle:
    """Held-asset universe + bulk price/signal results for one Portfolio/Broker technical request."""

    positions: tuple[AssetPeriodContribution, ...]
    asset_ids: tuple[int, ...]
    current_position_asset_ids: tuple[int, ...]
    excluded_current_assets: Mapping[int, str]
    current_scope_weights: Mapping[int, Decimal]
    current_unvalued_asset_ids: tuple[int, ...]
    period_position_leg_count: int
    period_contributor_asset_count: int
    weights: Mapping[int, Decimal]
    price_results: PriceResultsResource


async def load_technical_universe_bundle(  # noqa: C901 — thin wrapper; complexity from flat nested _build closure
    context: BuildContext,
    *,
    report_key: ResourceKey[PortfolioReportResponse],
    price_key: ResourceKey[PriceResultsResource],
    bundle_key: ResourceKey[TechnicalUniverseBundle],
) -> TechnicalUniverseBundle:
    """Loads (and memoizes) the full held-asset universe + bulk price/signal bundle.

    `report_key`/`price_key` are the shared, stable resource keys the parent
    Portfolio/Broker financial workstream can also reuse; `bundle_key` is this
    technical wave's own memoized combination of the two, so every one of
    `portfolio.technical_{prices,indicators,breadth,events}` /
    `broker.technical_{prices,indicators,breadth,events}` shares one identical
    universe/price/signal computation per request (requirement 5).
    """

    async def _build() -> TechnicalUniverseBundle:  # noqa: C901 — flat bundle assembly with reason-mapping chain
        report = await load_portfolio_or_broker_report(context, report_key=report_key)
        positions = eligible_positions(report)
        asset_ids = eligible_asset_ids(positions)
        current_position_asset_ids = tuple(sorted({holding.asset_id for holding in report.summary.holdings})) if report.summary is not None else ()
        current_values_by_asset: dict[int, Decimal] = {}
        valued_asset_ids: set[int] = set()
        if report.summary is not None:
            for holding in report.summary.holdings:
                if holding.current_value is None:
                    continue
                valued_asset_ids.add(holding.asset_id)
                current_values_by_asset[holding.asset_id] = current_values_by_asset.get(holding.asset_id, Decimal("0")) + abs(holding.current_value)
        current_scope_weights = MappingProxyType(gross_weights(dict(sorted(current_values_by_asset.items()))))
        current_unvalued_asset_ids = tuple(sorted(set(current_position_asset_ids) - valued_asset_ids))
        contributions_by_asset: dict[int, list[AssetPeriodContribution]] = {}
        if report.positions_contribution is not None:
            for contribution in report.positions_contribution.positions:
                contributions_by_asset.setdefault(contribution.asset_id, []).append(contribution)
        excluded_current_assets: dict[int, str] = {}
        for asset_id in sorted(set(current_position_asset_ids) - set(asset_ids)):
            contributions = contributions_by_asset.get(asset_id, [])
            if not contributions:
                reason = "no_period_contribution"
            elif all(contribution.is_fully_sold for contribution in contributions):
                reason = "fully_sold_by_period_end"
            elif all(contribution.end_value is None for contribution in contributions):
                reason = "end_value_unavailable"
            elif all(contribution.end_value is None or contribution.end_value == 0 for contribution in contributions):
                reason = "zero_end_value"
            else:
                reason = "technical_eligibility_unavailable"
            excluded_current_assets[asset_id] = reason
        leg_count = period_position_leg_count(report)
        contributor_asset_count = period_contributor_asset_count(report)
        weights = compute_nav_weights(positions)
        price_results = await load_price_results(context, price_key, _series_items(context, asset_ids))
        return TechnicalUniverseBundle(
            positions=positions,
            asset_ids=asset_ids,
            current_position_asset_ids=current_position_asset_ids,
            excluded_current_assets=MappingProxyType(excluded_current_assets),
            current_scope_weights=current_scope_weights,
            current_unvalued_asset_ids=current_unvalued_asset_ids,
            period_position_leg_count=leg_count,
            period_contributor_asset_count=contributor_asset_count,
            weights=weights,
            price_results=price_results,
        )

    return await context.resource(bundle_key, _build)


PORTFOLIO_TECHNICAL_BUNDLE_RESOURCE: ResourceKey[TechnicalUniverseBundle] = ResourceKey("portfolio.technical_bundle", TechnicalUniverseBundle)
BROKER_TECHNICAL_BUNDLE_RESOURCE: ResourceKey[TechnicalUniverseBundle] = ResourceKey("broker.technical_bundle", TechnicalUniverseBundle)

PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS: Mapping[str, ResourceKey] = MappingProxyType(
    {
        "report_key": PORTFOLIO_REPORT_RESOURCE,
        "price_key": PORTFOLIO_PRICE_RESULTS_RESOURCE,
        "bundle_key": PORTFOLIO_TECHNICAL_BUNDLE_RESOURCE,
    }
)
BROKER_TECHNICAL_UNIVERSE_KWARGS: Mapping[str, ResourceKey] = MappingProxyType(
    {
        "report_key": BROKER_REPORT_RESOURCE,
        "price_key": BROKER_PRICE_RESULTS_RESOURCE,
        "bundle_key": BROKER_TECHNICAL_BUNDLE_RESOURCE,
    }
)
HELD_UNIVERSE_KWARGS: Mapping[Domain, Mapping[str, ResourceKey]] = MappingProxyType({Domain.PORTFOLIO: PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS, Domain.BROKER: BROKER_TECHNICAL_UNIVERSE_KWARGS})


async def read_held_series(context: BuildContext) -> bool:
    """Read the rows of the held assets now, when other processes are going to compute them: see ``build_ahead.py``."""
    scope = context.scope
    assert scope is not None
    keys = HELD_UNIVERSE_KWARGS[scope.domain]
    report = await load_portfolio_or_broker_report(context, report_key=keys["report_key"])
    return await read_what_is_shared_out(context, keys["price_key"], _series_items(context, eligible_asset_ids(eligible_positions(report))))


async def load_held_series(context: BuildContext) -> None:
    """What every section with ``reads_held_series`` waits for."""
    scope = context.scope
    assert scope is not None
    await load_technical_universe_bundle(context, **HELD_UNIVERSE_KWARGS[scope.domain])
