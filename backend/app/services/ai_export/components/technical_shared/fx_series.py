"""The daily FX rate series of the technical wave (warm-up included) and its curated signals."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.schemas.common import BackwardFillInfo, Currency, DateRangeModel
from backend.app.schemas.signals.inputs import SignalExecutionContext, SignalPricePoint, SignalSourceCapability
from backend.app.schemas.signals.result import SignalResult
from backend.app.schemas.signals.vocabulary import SignalCadence, SignalDomain
from backend.app.services.ai_export.components.resources import (
    FxRateObservation,
    FxRateSeriesResource,
)
from backend.app.services.ai_export.components.technical_shared.bundles import build_fx_annotation_requests, build_fx_signal_requests
from backend.app.services.ai_export.components.types import BuildScope, ResourceKey
from backend.app.services.ai_export.dependencies import (
    BuildContext,
)
from backend.app.services.fx.conversion import convert_bulk
from backend.app.services.signals.planning import SignalExecutionPlan
from backend.app.services.signals.service import SignalService
from backend.app.utils.datetime_utils import days_through

# =============================================================================
# FX daily rate series (existing FX service, requirement 6)
# =============================================================================

#: This technical wave's own resource key for the warm-up-inclusive daily
#: base->quote series, deliberately DISTINCT from the sibling FX-core
#: workstream's `FX_RATE_SERIES_RESOURCE` (which is scoped to the visible
#: period only - see `fx_core.py`'s `_load_rate_series`): both loaders share
#: the same `FxRateSeriesResource` *type* and the same underlying
#: `backend.app.services.fx.conversion.convert_bulk` source of truth, but a shared
#: request-scoped cache key must always mean the exact same date range to
#: every caller. Reusing the literal `FX_RATE_SERIES_RESOURCE` key here would
#: make correctness depend on which sibling component resolves it first
#: (whichever range is memoized "wins" for every other caller within the
#: request) - a decision this technical wave cannot make unilaterally without
#: risking silently truncating the other workstream's series or vice versa.
_FX_TECHNICAL_RATE_SERIES_RESOURCE: ResourceKey[FxRateSeriesResource] = ResourceKey("fx.technical_rate_series", FxRateSeriesResource)


class FxRateHistoryError(RuntimeError):
    """Typed FX source-history failure surfaced through AI Export problem details."""

    def __init__(self, reason_code: str, message: str) -> None:
        self.reason_code = reason_code
        super().__init__(message)


def _fx_warmup_days(scope: BuildScope) -> int:
    context = SignalExecutionContext(
        domain=SignalDomain.FX,
        requested_range=DateRangeModel(start=scope.period_start, end=scope.period_end),
        cadence=SignalCadence.DAILY,
        source_reference=f"fx:{scope.base_currency}/{scope.quote_currency}",
    )
    plan: SignalExecutionPlan = SignalService().prepare_plan(
        list(build_fx_signal_requests()),
        context,
        list(build_fx_annotation_requests()),
    )
    warmup_days = plan.max_history_days_before_visible
    return min(warmup_days, (scope.period_start - date.min).days)


async def load_fx_rate_series(context: BuildContext) -> FxRateSeriesResource:
    """Loads a daily base->quote conversion rate series over the warm-up + visible range.

    Routed entirely through the existing `backend.app.services.fx.conversion.convert_bulk`
    batch conversion service (unlimited backward-fill, no invented economics -
    requirement 6), exactly like the sibling FX-core workstream's own rate
    series loader, just over a wider (warm-up-inclusive) date range and under
    this technical wave's own resource key (see `_FX_TECHNICAL_RATE_SERIES_RESOURCE`).
    """
    scope = context.scope
    assert scope is not None and scope.base_currency is not None and scope.quote_currency is not None

    async def _loader(session: AsyncSession) -> FxRateSeriesResource:
        warmup_days = _fx_warmup_days(scope)
        load_start = scope.period_start - timedelta(days=warmup_days)
        dates = tuple(days_through(load_start, scope.period_end))
        conversions = [(Currency(code=scope.base_currency, amount=Decimal(1)), scope.quote_currency, day) for day in dates]
        results, _errors = await convert_bulk(session, conversions, raise_on_error=False)

        observations: list[FxRateObservation] = []
        source_history_started = False
        for requested_date, result in zip(dates, results, strict=True):
            if result is None:
                if source_history_started:
                    raise FxRateHistoryError(
                        "fx_minimum_payload_unavailable",
                        f"FX source history became unavailable after it had started for {scope.base_currency}->{scope.quote_currency} on {requested_date.isoformat()}",
                    )
                continue
            source_history_started = True
            converted, actual_date, backward_filled = result
            if converted.code != scope.quote_currency or converted.amount <= 0:
                raise FxRateHistoryError(
                    "fx_minimum_payload_unavailable",
                    f"invalid FX conversion result for {scope.base_currency}->{scope.quote_currency} on {requested_date.isoformat()}",
                )
            observations.append(
                FxRateObservation(
                    requested_date=requested_date,
                    actual_date=actual_date,
                    rate=Decimal(str(converted.amount)),
                    backward_filled=bool(backward_filled),
                )
            )
        if not observations or observations[-1].requested_date != scope.period_end:
            raise FxRateHistoryError(
                "fx_no_usable_rate",
                f"no FX rate exists for {scope.base_currency}->{scope.quote_currency} on or before {scope.period_end.isoformat()}",
            )
        return FxRateSeriesResource.from_observations(observations)

    return await context.db_resource(_FX_TECHNICAL_RATE_SERIES_RESOURCE, _loader)


@dataclass(frozen=True, slots=True)
class FxTechnicalBundle:
    """FX rate series + curated signal results for one FX technical request."""

    rate_series: FxRateSeriesResource
    signal_results: tuple[SignalResult, ...]


_FX_TECHNICAL_BUNDLE_RESOURCE: ResourceKey[FxTechnicalBundle] = ResourceKey("fx.technical_bundle", FxTechnicalBundle)


async def load_fx_technical_bundle(context: BuildContext) -> FxTechnicalBundle:
    """Computes the curated signal bundle over the FX rate series (no volume field - requirement 6)."""
    scope = context.scope
    assert scope is not None

    async def _build() -> FxTechnicalBundle:
        rate_series = await load_fx_rate_series(context)
        source_start = rate_series.observations[0].requested_date
        effective_start = max(scope.period_start, source_start)
        price_points = tuple(
            SignalPricePoint(
                date=observation.requested_date,
                close=observation.rate,
                backward_fill_info=(
                    BackwardFillInfo(
                        actual_rate_date=observation.actual_date,
                        days_back=(observation.requested_date - observation.actual_date).days,
                    )
                    if observation.backward_filled or observation.actual_date != observation.requested_date
                    else None
                ),
            )
            for observation in rate_series.observations
        )
        signal_context = SignalExecutionContext(
            domain=SignalDomain.FX,
            requested_range=DateRangeModel(start=effective_start, end=scope.period_end),
            cadence=SignalCadence.DAILY,
            source_reference=f"fx:{scope.base_currency}/{scope.quote_currency}",
        )
        results = await SignalService().compute(
            list(build_fx_signal_requests()),
            price_points,
            signal_context,
            annotation_requests=list(build_fx_annotation_requests()),
            source_capability=SignalSourceCapability(),
        )
        return FxTechnicalBundle(rate_series=rate_series, signal_results=tuple(results))

    return await context.resource(_FX_TECHNICAL_BUNDLE_RESOURCE, _build)
