"""A risk request's scope: who may read it, which assets it holds with which weights, and their prepared series."""

from __future__ import annotations

import math
from collections.abc import Collection, Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, AssetProviderAssignment, PriceHistory
from backend.app.logging_config import get_logger
from backend.app.schemas.common import DateRangeModel, MinStartDateRangeModel, OpenDateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityExclusionReason, DataQualityReport
from backend.app.schemas.portfolio.report import PortfolioReportQuery, PortfolioReportResponse
from backend.app.schemas.risk.results import RiskExcludedAsset, RiskWarning
from backend.app.schemas.risk.scope import AssetRiskScope, AssetSetRiskScope, PortfolioRiskScope, RiskQueryRequest
from backend.app.schemas.risk.series import PreparedAssetSeries, PreparedAssetSeriesSet
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskMode
from backend.app.services.assets import price_query
from backend.app.services.assets.market_calendar import ensure_market_holidays
from backend.app.services.assets.observed_prices import ObservedPrices, first_point_day, observe_together
from backend.app.services.assets.price_rows import read_price_rows
from backend.app.services.assets.profile.freshness import voice_freshness
from backend.app.services.assets.profile.store import ProfileStep, profile_today, read_steps
from backend.app.services.financial_math.portfolio.held_spans import asset_held_spans
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterStep, perimeter_returns
from backend.app.services.financial_math.portfolio.scope_reads import PortfolioReads
from backend.app.services.financial_math.portfolio.short_positions import is_short
from backend.app.services.financial_math.weights import share_of
from backend.app.services.market_series import days_before_the_joint_calendar, prepare_asset_series_set, prepare_asset_series_set_from_readings, series_from_the_beginning
from backend.app.services.platform.data_quality_thresholds import is_stale
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.risk.base import RiskAssetClassification, resource_limit_error
from backend.app.services.risk.benchmark_days import LastPrice
from backend.app.services.risk.eligibility import first_useful_day, load_price_window_facts, quote_days
from backend.app.services.risk.plan import OWN_DAYS_ANALYTICS
from backend.app.services.risk.scenario_catalog import get_loaded_risk_scenario_catalog
from backend.app.utils.date_range_limits import range_span_floor
from backend.app.utils.datetime_utils import latest_range_end

logger = get_logger(__name__)


class RiskScopeNotFoundError(ValueError):
    """Requested risk scope does not exist."""


class RiskScopeAccessError(PermissionError):
    """Current user cannot access the requested risk scope."""


@dataclass(frozen=True, slots=True)
class HeldHistory:
    """When the portfolio, or a slice of it, held each asset, the ones sold since included, the quote days of those, whether
    its history in the range opens from zero, on a day that brought money in, and its daily returns (`load_held_history`)."""

    spans: Mapping[int, tuple[tuple[date, date], ...]]
    # The assets held on some day of the range read
    held_in_range: tuple[int, ...] = ()
    sold_quote_dates: Mapping[int, frozenset[date]] = field(default_factory=dict)
    # Those of the assets still held that the series preparation leaves out: with no series of their own, read as the sold ones
    excluded_quote_dates: Mapping[int, frozenset[date]] = field(default_factory=dict)
    # The first and the last quote of each asset held in the range, in its whole history up to the range's end
    quoted_spans: Mapping[int, tuple[date, date]] = field(default_factory=dict)
    opens_from_zero: bool = False
    series: tuple[PerimeterStep, ...] = ()


@dataclass(frozen=True, slots=True)
class CompositionError:
    """Why today's composition cannot be weighed: what the analytics that read its weights answer."""

    message: str
    code: RiskErrorCode = RiskErrorCode.DATA_UNAVAILABLE
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ScopeInputs:
    requested_asset_ids: tuple[int, ...]
    # Below zero for an asset sold short
    weights: dict[int, float]
    asset_values: dict[int, Decimal]
    cash_weight: float
    scope_value: Optional[Decimal]
    portfolio_report: Optional[PortfolioReportResponse]
    data_quality: DataQualityReport
    warnings: tuple[RiskWarning, ...]
    composition_error: Optional[CompositionError] = None
    broker_ids: tuple[int, ...] = ()
    composition_as_of: Optional[date] = None
    # The assets of the slice held at the end of the range, the ones with a weight; its past is in ``held_history``
    slice_asset_ids: tuple[int, ...] = ()
    # The past of the portfolio or of its slice: its returns and the days they are read on (historical mode). None: only
    # today's holdings are known
    held_history: Optional[HeldHistory] = None


def bounded_range(date_range: DateRangeModel) -> DateRangeModel:
    """``date_range`` as a risk analysis may walk it, day by day over prices (R13-SEC8-1b).

    It ends by ``latest_range_end()`` (tomorrow) and starts no earlier than ``range_span_floor()`` of that end
    (``RANGE_SPAN_LIMIT_DAYS``, 100 years before it: X-R55's span limit); a start after that end moves to it. The price
    query bounds only the end and backward-fills a range from its start, so without the floor a price stored long ago
    would let a range starting just after it walk every day since. A range already within those bounds comes back as
    it is.
    """
    requested_end = date_range.end or date_range.start
    end = min(requested_end, latest_range_end())
    start = min(max(date_range.start, range_span_floor(end)), end)
    if (start, end) == (date_range.start, requested_end):
        return date_range
    return DateRangeModel(start=start, end=end)


def scope_reference(
    request: RiskQueryRequest,
    *,
    broker_ids: tuple[int, ...] = (),
    slice_asset_ids: tuple[int, ...] = (),
) -> str:
    scope = request.scope
    if isinstance(scope, AssetRiskScope):
        return f"asset:{scope.asset_id}"
    if isinstance(scope, AssetSetRiskScope):
        return "asset_set:" + ",".join(str(asset_id) for asset_id in scope.asset_ids)
    return portfolio_reference(broker_ids, slice_asset_ids)


def portfolio_reference(broker_ids: tuple[int, ...], slice_asset_ids: tuple[int, ...] = ()) -> str:
    suffix = ",".join(str(broker_id) for broker_id in broker_ids) or "none"
    reference = f"portfolio:{suffix}"
    if slice_asset_ids:
        reference += "/assets:" + ",".join(str(asset_id) for asset_id in sorted(slice_asset_ids))
    return reference


def scope_exclusions(
    scope_asset_ids: tuple[int, ...],
    prepared: PreparedAssetSeriesSet,
    never_priced_asset_ids: frozenset[int] = frozenset(),
) -> tuple[RiskExcludedAsset, ...]:
    """The scope assets left without a return series, each with the reason the preparation recorded.

    `insufficient_history` when it recorded none: the asset has prices, but no return series came out
    of them. A missing price is `no_price_source` for an asset nothing has ever priced — a permanent
    state, where `missing_price` is an occasional one.
    """
    usable_asset_ids = {item.returns.asset_id for item in prepared.series if item.returns.points}
    return excluded_assets_of(tuple(asset_id for asset_id in scope_asset_ids if asset_id not in usable_asset_ids), prepared.data_quality, never_priced_asset_ids)


def excluded_assets_of(asset_ids: tuple[int, ...], data_quality: DataQualityReport, never_priced_asset_ids: frozenset[int] = frozenset()) -> tuple[RiskExcludedAsset, ...]:
    """``asset_ids``, all left without a series, each with the reason :func:`scope_exclusions` gives."""
    recorded = {item.asset_id: item.reason.value for item in data_quality.unusable_assets}
    exclusions: list[RiskExcludedAsset] = []
    for asset_id in asset_ids:
        reason = recorded.get(asset_id, "insufficient_history")
        if reason == DataQualityExclusionReason.MISSING_PRICE and asset_id in never_priced_asset_ids:
            reason = "no_price_source"
        exclusions.append(RiskExcludedAsset(asset_id=asset_id, reason=reason))
    return tuple(exclusions)


async def load_scope_inputs(  # noqa: C901 — scope-variant dispatch + sequential composition validation
    db: AsyncSession,
    *,
    user_id: int,
    request: RiskQueryRequest,
    reads: PortfolioReads | None = None,
) -> ScopeInputs:
    scope = request.scope
    if isinstance(scope, AssetRiskScope):
        return ScopeInputs(
            requested_asset_ids=(scope.asset_id,),
            weights={},
            asset_values={},
            cash_weight=0,
            scope_value=None,
            portfolio_report=None,
            data_quality=DataQualityReport(),
            warnings=(),
        )
    if isinstance(scope, AssetSetRiskScope):
        return ScopeInputs(
            requested_asset_ids=tuple(scope.asset_ids),
            weights={},
            asset_values={},
            cash_weight=0,
            scope_value=None,
            portfolio_report=None,
            data_quality=DataQualityReport(),
            warnings=(),
        )

    if not isinstance(scope, PortfolioRiskScope):  # pragma: no cover - discriminated Pydantic union prevents this
        raise TypeError(f"Unsupported risk scope: {type(scope).__name__}")

    reads = reads or PortfolioReads(db)
    accessible_broker_ids = await load_accessible_broker_ids(reads, user_id)
    requested_broker_ids = tuple(scope.broker_ids or ())
    if requested_broker_ids:
        inaccessible_broker_ids = tuple(sorted(set(requested_broker_ids) - set(accessible_broker_ids)))
        if inaccessible_broker_ids:
            broker_list = ", ".join(str(broker_id) for broker_id in inaccessible_broker_ids)
            raise RiskScopeAccessError(f"Broker subset is not fully accessible: {broker_list}")
        effective_broker_ids = requested_broker_ids
        report_broker_ids: Optional[list[int]] = list(effective_broker_ids)
    else:
        effective_broker_ids = accessible_broker_ids
        report_broker_ids = None

    # R13-SEC7-1: the report (and the composition date) end by latest_range_end(); a start after that end moves to it
    date_end = min(request.date_range.end or request.date_range.start, latest_range_end())
    report = await PortfolioService(db, reads).get_report(
        user_id=user_id,
        query=PortfolioReportQuery(
            broker_ids=report_broker_ids,
            date_range=OpenDateRangeModel(
                start=min(request.date_range.start, date_end),
                end=date_end,
            ),
            target_currency=request.target_currency,
            include_summary=True,
            # The returns come from the portfolio's own series (held_history), so no history is asked for
            include_history=False,
            include_allocation_history=False,
            include_breakdown=False,
            include_positions_contribution=False,
            # MF6-3: the broker page's risk counts the whole broker, as its report does
            apply_ownership_share=scope.apply_ownership_share,
        ),
    )
    summary = report.summary
    if summary is None:
        raise RuntimeError("Portfolio report omitted required summary")

    requested_asset_ids = tuple(sorted({holding.asset_id for holding in summary.holdings}))
    warnings: list[RiskWarning] = []
    slice_asset_ids: tuple[int, ...] = ()
    if scope.asset_ids:
        held_asset_ids = set(requested_asset_ids)
        slice_asset_ids = tuple(asset_id for asset_id in scope.asset_ids if asset_id in held_asset_ids)
        if not slice_asset_ids:
            raise RiskScopeNotFoundError(f"No requested asset is held in the selected portfolio scope: {sorted(scope.asset_ids)}")
        unheld_asset_ids = tuple(asset_id for asset_id in scope.asset_ids if asset_id not in held_asset_ids)
        if unheld_asset_ids:
            warnings.append(
                RiskWarning(
                    code="slice_assets_not_held",
                    message="Some requested assets are not held in the selected portfolio scope and were ignored.",
                    details={"asset_ids": list(unheld_asset_ids)},
                    message_i18n_key="risk.warnings.slice_assets_not_held",
                )
            )
        requested_asset_ids = slice_asset_ids

    asset_values: dict[int, Decimal] = {asset_id: Decimal("0") for asset_id in requested_asset_ids}
    quantities: dict[int, Decimal] = dict(asset_values)
    for holding in summary.holdings:
        if holding.asset_id in quantities:
            quantities[holding.asset_id] += holding.quantity
        if holding.asset_id in asset_values and holding.current_value is not None:
            asset_values[holding.asset_id] += holding.current_value

    # A slice is renormalized to 100% of itself (D59): its denominator is the slice
    # value, not net worth, so monetary outputs stay coherent with its weights.
    scope_value = sum(asset_values.values(), Decimal("0")) if slice_asset_ids else summary.net_worth.amount
    weights: dict[int, float] = {}
    composition_error: Optional[CompositionError] = None
    if scope_value > 0:
        weights = {asset_id: float(share_of(value, scope_value)) for asset_id, value in asset_values.items()}
        if any(value < 0 for value in asset_values.values()):
            # Units owned at a price below zero; a short, which is below zero too, is told apart at the end.
            composition_error = CompositionError("Negative asset values are outside the current-composition contract")
    elif requested_asset_ids:
        composition_error = CompositionError("Current composition requires positive slice value" if slice_asset_ids else "Current composition requires positive scope NAV")

    asset_weight = sum(weights.values())
    if asset_weight > 1 + 1e-9:
        composition_error = CompositionError("Negative cash or leveraged composition is outside the first-wave contract")
        cash_weight = 0.0
    else:
        cash_weight = max(0.0, 1.0 - asset_weight)

    # The asset's own exposure in the scope: owned at one broker and sold short at another, it is their net. Said first,
    # whatever else is wrong, since it names what to look at.
    short_asset_ids = [asset_id for asset_id, quantity in quantities.items() if is_short(quantity)]
    if short_asset_ids:
        composition_error = CompositionError("An asset sold short is outside the current-composition contract", code=RiskErrorCode.SHORT_POSITION_OPEN, details={"asset_ids": short_asset_ids})

    # A slice carries no cash residual, so the in-transit comparison below — which
    # only describes the zero-return residual of a whole scope — does not apply.
    # No share on a scope value at or below zero: the warning then compares with 0, as the residual above is 0 too.
    explicit_cash_share = share_of(summary.cash_total.amount, scope_value)
    explicit_cash_weight = float(explicit_cash_share) if explicit_cash_share is not None else 0.0
    if not slice_asset_ids and summary.in_transit_market_value is not None and summary.in_transit_market_value.amount != 0 and not abs(cash_weight - explicit_cash_weight) < 1e-9:
        warnings.append(
            RiskWarning(
                code="zero_risk_residual_includes_in_transit",
                message="The zero-return residual includes in-transit value not represented by an asset return series.",
                message_i18n_key="risk.warnings.zero_risk_residual_includes_in_transit",
            )
        )

    held_history: Optional[HeldHistory] = None
    # The trajectory's layers and the yearly returns load the history they read themselves
    only_own_days = all(analytic.analytic_code in OWN_DAYS_ANALYTICS for analytic in request.analytics)
    if request.mode == RiskMode.HISTORICAL and not only_own_days:
        # Every asset picked for the slice, not only the ones held at the end: one sold since is part of what the slice did
        held_history = await load_held_history(
            db,
            user_id=user_id,
            broker_ids=report_broker_ids,
            apply_ownership_share=scope.apply_ownership_share,
            request=request,
            held_at_end=requested_asset_ids,
            slice_asset_ids=tuple(scope.asset_ids or ()),
            reads=reads,
        )

    return ScopeInputs(
        requested_asset_ids=requested_asset_ids,
        weights=weights,
        asset_values=asset_values,
        cash_weight=cash_weight,
        scope_value=scope_value,
        portfolio_report=report,
        data_quality=report.data_quality or DataQualityReport(),
        warnings=tuple(warnings),
        composition_error=composition_error,
        broker_ids=effective_broker_ids,
        composition_as_of=date_end,
        slice_asset_ids=slice_asset_ids,
        held_history=held_history,
    )


async def load_accessible_broker_ids(reads: PortfolioReads, user_id: int) -> tuple[int, ...]:
    return tuple(right.broker_id for right in await reads.rights(user_id))


async def load_existing_asset_ids(db: AsyncSession, asset_ids: set[int]) -> set[int]:
    if not asset_ids:
        return set()
    result = await db.execute(select(Asset.id).where(Asset.id.in_(asset_ids)))
    return set(result.scalars().all())


async def load_never_priced_asset_ids(db: AsyncSession, asset_ids: tuple[int, ...]) -> frozenset[int]:
    """The assets among `asset_ids` that no provider is assigned to and no price was ever stored for.

    Nothing will price them, so their missing price is permanent (developer's decision of
    29/09/2026). Both facts are asked in one statement, issued only for a request that excludes
    some asset for a missing price.
    """
    if not asset_ids:
        return frozenset()
    sourced = exists().where(AssetProviderAssignment.asset_id == Asset.id)
    priced = exists().where(PriceHistory.asset_id == Asset.id)
    result = await db.execute(select(Asset.id).where(Asset.id.in_(asset_ids), ~sourced, ~priced))
    return frozenset(result.scalars().all())


#: The profile voices the hypothetical stress reads (plan 68, D3): an asset's countries and sectors.
_EXPOSURE_VOICES = ("geography", "sector")
#: The profile voice the rates scenario reads (RN-25): an asset's modified duration, in years.
_DURATION_VOICE = "modified_duration"


def _exposures(asset_id: int, voice: str, steps: Mapping[str, Sequence[ProfileStep]]) -> tuple[Optional[dict[str, float]], bool]:
    """The exposures of one voice on the analysis day (its single step), and whether its stored value is unreadable.

    No step, or a value emptied on purpose: no exposure. A value that is not a map of numbers (a row written before a
    catalogue rule was tightened, handed back as it was stored): no exposure, and the asset's metadata is invalid.
    """
    voice_steps = steps.get(voice)
    if not voice_steps or voice_steps[-1].value is None:
        return None, False
    value = voice_steps[-1].value
    try:
        return {str(bucket): float(weight) for bucket, weight in value.items()}, False
    except (AttributeError, TypeError, ValueError) as error:
        logger.warning("Unreadable asset profile exposure", asset_id=asset_id, voice=voice, exc_info=error)
        return None, True


def _duration(asset_id: int, voice_steps: Sequence[ProfileStep], day: date) -> tuple[Optional[float], Optional[ProfileStep]]:
    """The modified duration holding ``day`` and its step, or none.

    ``voice_steps`` are the voice's steps from its first reading, not clipped, so a step's ``date`` is the day its value
    was first read. The step holding the day; before the first reading, the first one (plan I18, «for a date we do not
    have, the oldest we have», as D3 reads countries and sectors). No step, a value emptied on purpose, or a value that
    is not a finite non-negative number (logged): no duration.
    """
    if not voice_steps:
        return None, None
    holding = [step for step in voice_steps if step.date <= day]
    step = holding[-1] if holding else voice_steps[0]
    if step.value is None:
        return None, None
    try:
        value = float(step.value)
    except (TypeError, ValueError) as error:
        logger.warning("Unreadable asset profile duration", asset_id=asset_id, exc_info=error)
        return None, None
    if not math.isfinite(value) or value < 0:
        logger.warning("Unusable asset profile duration", asset_id=asset_id, value=value)
        return None, None
    return value, step


async def load_asset_classifications(
    db: AsyncSession,
    asset_ids: tuple[int, ...],
    day: date,
    *,
    today: Optional[date] = None,
) -> dict[int, RiskAssetClassification]:
    """Each asset's class and its countries and sectors on ``day``, the analysis day (plan 68, D3).

    Countries and sectors come from the asset profile, the step holding ``day``, the first value carried back when the
    profile starts later (plan I18, «for a date we do not have, the oldest we have»). An asset with no row of a voice
    has no exposure there. The modified duration (RN-25) is read the same way, with the day its value was read and its
    source; when that value is the profile's «now», the day it was last confirmed and whether that is more than 30 days
    before ``today`` (D1d; the profile's today when not given).
    """
    if not asset_ids:
        return {}
    result = await db.execute(select(Asset.id, Asset.asset_type).where(Asset.id.in_(asset_ids)))
    steps = await read_steps(db, list(asset_ids), DateRangeModel(start=day), _EXPOSURE_VOICES, carry_back=True)
    # The duration from its first reading, not clipped to the day: the page says the day its value was read (RN-25).
    duration_steps = await read_steps(db, list(asset_ids), MinStartDateRangeModel(start="min", end=max(day, latest_range_end())), (_DURATION_VOICE,))
    fresh = await voice_freshness(db, list(asset_ids), today=today if today is not None else await profile_today(db), keys=(_DURATION_VOICE,))
    classifications: dict[int, RiskAssetClassification] = {}
    for asset_id, asset_type in result.all():
        voices = steps.get(int(asset_id), {})
        sector, sector_unreadable = _exposures(int(asset_id), "sector", voices)
        geography, geography_unreadable = _exposures(int(asset_id), "geography", voices)
        voice_steps = duration_steps.get(int(asset_id), {}).get(_DURATION_VOICE, [])
        duration, duration_step = _duration(int(asset_id), voice_steps, day)
        # The signal belongs to «now» only: the step holding the day is the voice's last one
        now = fresh.get(int(asset_id), {}).get(_DURATION_VOICE) if duration_step is not None and duration_step is voice_steps[-1] else None
        classifications[int(asset_id)] = RiskAssetClassification(
            asset_class=(asset_type.value if hasattr(asset_type, "value") else str(asset_type)),
            sector_exposures=sector,
            geography_exposures=geography,
            metadata_error="invalid_classification_metadata" if sector_unreadable or geography_unreadable else None,
            modified_duration=duration,
            modified_duration_read_on=duration_step.date if duration_step is not None else None,
            modified_duration_source=duration_step.source if duration_step is not None else None,
            modified_duration_confirmed_on=now.confirmed_on if now is not None else None,
            modified_duration_stale=now.stale if now is not None else False,
        )
    return classifications


def geography_group_members() -> dict[str, frozenset[str]]:
    return get_loaded_risk_scenario_catalog().geography_members()


async def prepare_asset_series(
    db: AsyncSession,
    *,
    asset_ids: tuple[int, ...],
    date_range: DateRangeModel,
    target_currency: str,
    market_holidays: AbstractSet[date] = frozenset(),
) -> PreparedAssetSeriesSet:
    if not asset_ids:
        return prepare_asset_series_set(
            [],
            requested_range=date_range,
            target_currency=target_currency,
            market_holidays=market_holidays,
        )
    return prepare_asset_series_set_from_readings(
        await read_observed_prices(db, asset_ids=asset_ids, date_range=date_range, target_currency=target_currency),
        requested_range=date_range,
        target_currency=target_currency,
        market_holidays=market_holidays,
    )


async def prepare_from_the_beginning(db: AsyncSession, prepared: PreparedAssetSeriesSet, *, asset_ids: tuple[int, ...], market_holidays: AbstractSet[date] = frozenset()) -> tuple[dict[int, PreparedAssetSeries], DataQualityReport]:
    """:func:`series_from_the_beginning` for some assets of the set, read from the period's start to the day it begins."""
    before = days_before_the_joint_calendar(prepared)
    readings = await read_observed_prices(db, asset_ids=asset_ids, date_range=before, target_currency=prepared.target_currency)
    return series_from_the_beginning(prepared, readings, market_holidays=market_holidays)


async def read_observed_prices(db: AsyncSession, *, asset_ids: tuple[int, ...], date_range: DateRangeModel, target_currency: str) -> list[ObservedPrices]:
    """Each asset's prices from the day before ``date_range`` to its end, refused past the price-day budget.

    The last price on or before each day at that day's rate, and the days the asset is quoted. All of them are read together
    (EX-P7d): the rows in two statements and the rates in one, whatever the number of assets."""
    date_end = date_range.end or date_range.start
    load_start = date_range.start
    if load_start > date.min:
        load_start -= timedelta(days=1)
    # R1: the series are read by observation (``ObservedPrices``), and the preparation builds points only on the days it uses.
    # The per-day budget (J-50) is the one the price query keeps, counted as it counted: one point a day from the first one.
    asset_rows = await read_price_rows(db, dict.fromkeys(asset_ids, (load_start, date_end)))
    item_days = 0
    for asset_id in asset_ids:
        first_day = first_point_day(asset_rows[asset_id].rows, asset_rows[asset_id].seed, load_start)
        if first_day is not None:
            item_days += (date_end - first_day).days + 1
        if item_days > price_query.MAX_BULK_ITEM_DAYS:
            # J-50: these assets over this period are more per-day points than one request may build (Z-25): a size limit, refused
            # as every other one is (D379), with the settings that bring it back within reach. Counted up to the asset that
            # crossed the budget, before any day is built.
            raise resource_limit_error(
                f"The prices of {len(asset_ids)} asset(s) over this period would build {item_days} per-day points, more than {price_query.MAX_BULK_ITEM_DAYS}",
                metric="price_item_days",
                actual=item_days,
                limit=price_query.MAX_BULK_ITEM_DAYS,
            )
    readings = await observe_together(db, asset_rows, load_start, date_end, target_currency)
    return [readings[asset_id] for asset_id in asset_ids]


async def last_prices_on(db: AsyncSession, *, asset_id: int, days: Collection[date], target_currency: str) -> dict[date, LastPrice]:
    """What an asset was worth on ``days`` it may not be quoted on: its last price, at the exchange rate of the day.

    The caller decides what to make of a stale one. No entry before its first price, or without a rate.
    """
    if not days:
        return {}
    (reading,) = await read_observed_prices(db, asset_ids=(asset_id,), date_range=DateRangeModel(start=min(days), end=max(days)), target_currency=target_currency)
    prices: dict[date, LastPrice] = {}
    for day in days:
        point = reading.point_on(day)
        if point is None or point.currency != target_currency or point.close <= 0:
            continue
        quoted_on = point.backward_fill_info.actual_rate_date if point.backward_fill_info is not None else day
        prices[day] = LastPrice(point.close, stale=is_stale(quoted_on, day))
    return prices


async def load_held_history(
    db: AsyncSession, *, user_id: int, broker_ids: Optional[list[int]], apply_ownership_share: bool, request: RiskQueryRequest, held_at_end: tuple[int, ...], slice_asset_ids: tuple[int, ...] = (), read_from: Optional[date] = None, reads: PortfolioReads | None = None
) -> HeldHistory:
    """When the portfolio held each asset, and the quote days, inside the request's range, of those held on some day of
    it and sold since (``held_at_end``: the others). With them, the portfolio's own daily returns (``perimeter_returns``).

    The first and the last come from the engine run of the scope's report, asked with the same arguments and so read from
    the engine's cache. The second takes no part in the scope: only the days the portfolio's return is read on need it. It
    is read by ``quote_days``, all of them together, on the rule of the preparation every other asset goes through.

    With ``slice_asset_ids`` everything is the slice's own: its assets' spans, its first day, its returns. ``read_from`` starts
    the reading before the request's range, on the same engine run: the run always replays from the first movement.
    """
    date_end = min(request.date_range.end or request.date_range.start, latest_range_end())
    date_start = min(request.date_range.start, date_end)
    run = await PortfolioService(db, reads)._engine_run(user_id=user_id, broker_ids=broker_ids, date_to=date_end, target_currency=request.target_currency, apply_ownership_share=apply_ownership_share)
    read_from = min(read_from or date_start, date_start)
    held_spans = {asset_id: spans for asset_id, spans in asset_held_spans(run).items() if not slice_asset_ids or asset_id in slice_asset_ids}
    held_in_range = [asset_id for asset_id, spans in held_spans.items() if any(start <= date_end and end >= read_from for start, end in spans)]
    market_holidays = await ensure_market_holidays()
    sold_since = [asset_id for asset_id in held_in_range if asset_id not in held_at_end]
    sold = await quote_days(db, asset_ids=sold_since, date_range=DateRangeModel(start=read_from, end=date_end), target_currency=request.target_currency, market_holidays=market_holidays)
    facts = await load_price_window_facts(db, asset_ids=held_in_range, window_start=read_from, window_end=date_end, target_currency=request.target_currency, market_holidays=market_holidays)
    # A quote counts from the first rate that converts it: before, the asset stands at its cost
    quoted_spans: dict[int, tuple[date, date]] = {}
    for asset_id, fact in facts.items():
        first = first_useful_day(fact.first_quote, fact.fx_first_rate_date)
        if first is not None and fact.last_quote is not None and (fact.fx_available or fact.fx_first_rate_date is not None):
            quoted_spans[asset_id] = (first, fact.last_quote)
    series = perimeter_returns(run, slice_asset_ids=slice_asset_ids or None, date_from=read_from, date_to=date_end)
    return HeldHistory(spans=held_spans, held_in_range=tuple(sorted(held_in_range)), sold_quote_dates=sold, quoted_spans=quoted_spans, opens_from_zero=bool(series) and series[0].opens_from_zero, series=series)
