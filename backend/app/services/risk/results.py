"""From prepared series to analytic results: the execution context, the result envelopes, their metadata and warnings."""

from __future__ import annotations

import json
from bisect import bisect_left, bisect_right
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityReport, DataQualityStatus
from backend.app.schemas.risk.results import RiskAnalyticResult, RiskError, RiskExcludedAsset, RiskResultMetadata, RiskWarning
from backend.app.schemas.risk.scope import AssetRiskScope, RiskAnalyticRequest, RiskQueryRequest
from backend.app.schemas.risk.series import PreparedAssetSeriesSet
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskMode, RiskResultStatus, RiskReturnBasis, RiskScopeKind, RiskStressMethod
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState, PerimeterStep
from backend.app.services.financial_math.returns import observed_annualization
from backend.app.services.financial_math.series_steps import value_at
from backend.app.services.platform.data_quality_thresholds import first_stale_day
from backend.app.services.risk.base import (
    RiskComputation,
    RiskExecutionContext,
    RiskUnavailableError,
)
from backend.app.services.risk.data_quality import data_quality_warnings, merge_data_quality, plan_data_quality
from backend.app.services.risk.level_chain import closing_move
from backend.app.services.risk.metrics import (
    current_buy_and_hold_returns,
    period_returns_from_cumulative,
)
from backend.app.services.risk.plan import AnalyticPlan, reads_days_of_its_own, reads_no_price_series, reads_the_twrr_alone
from backend.app.services.risk.scope import ScopeInputs, portfolio_reference, scope_exclusions, scope_reference
from backend.app.utils.datetime_utils import days_through

# What the scope says about its per-asset composition: the assets left without a series, and a
# zero-return residual that includes value in transit. Neither enters the portfolio TWRR.
_COMPOSITION_WARNING_CODES = frozenset({"assets_excluded", "zero_risk_residual_includes_in_transit"})
# RN-11: what the per-asset preparation says about its own window. A TWRR reader measures another series, and a
# hypothetical shock no window at all, so neither carries them.
_HISTORY_WINDOW_WARNING_CODES = frozenset({"analysis_starts_late", "short_history"})


def _portfolio_quote_dates(prepared: PreparedAssetSeriesSet, scope_inputs: ScopeInputs) -> dict[int, frozenset[date]]:
    """The quote days of each asset the portfolio held in the period, the ones sold since included; not a benchmark's."""
    requested = set(scope_inputs.requested_asset_ids)
    quotes: dict[int, frozenset[date]] = {series.returns.asset_id: frozenset(series.quote_dates) for series in prepared.series if series.returns.asset_id in requested}
    if scope_inputs.held_history is not None:
        quotes.update(scope_inputs.held_history.sold_quote_dates)
        quotes.update(scope_inputs.held_history.excluded_quote_dates)
    return quotes


def opening_day_is_observed(prepared: PreparedAssetSeriesSet, scope_inputs: ScopeInputs) -> bool:
    """Whether the day the portfolio's history opens on from zero is an observation of its own: an asset bought that day
    was quoted. A first day in cash, or with a purchase nobody quoted, is only where the series starts."""
    history = scope_inputs.held_history
    if history is None or not history.opens_from_zero or not history.series:
        return False
    opening = history.series[0].date
    quotes = _portfolio_quote_dates(prepared, scope_inputs)
    return any(opening in quotes.get(asset_id, frozenset()) and any(start <= opening <= end for start, end in held) for asset_id, held in history.spans.items())


def observation_days(quotes: Mapping[int, AbstractSet[date]], quoted_spans: Mapping[int, tuple[date, date]], held_spans: Mapping[int, Sequence[tuple[date, date]]], *, date_from: date, date_to: date) -> frozenset[date]:
    """The days from ``date_from`` to ``date_to`` the return of what was held is read on; for a slice, pass its assets alone.

    A day on which an asset held that day has a quote of its own (``quotes``): held that day, not at the end of the period,
    so an asset sold since counts until its sale and one bought since from its purchase. A day without a quote is held back
    only by an asset between the first quote it has in its whole history and the day its last one is stale
    (``quoted_spans``): it may have moved, and a zero there would be false. Read from the history, not from the period, that
    stretch is the same wherever the reading starts. Outside it the asset stands still like cash, at its cost or its last
    price. When every asset held stands still, a day on which any asset of ``quotes`` has a quote counts: what was held stood
    still while the market was open.

    Declared limit: that last rule reads every asset of ``quotes``. A reading that starts earlier brings the quotes of an
    asset sold before the period, which can add days on which only cash or still assets were held.
    """
    quoted = frozenset(day for days in quotes.values() for day in days if date_from <= day <= date_to)
    calendar = sorted(quoted)
    in_hand: set[date] = set()  # the quoted days on which an asset held may have moved without a quote to say so
    observed: set[date] = set()
    for asset_id, held in held_spans.items():
        own = quotes.get(asset_id, frozenset())
        first, last = quoted_spans.get(asset_id, (None, None))
        for start, end in held:
            days = calendar[bisect_left(calendar, start) : bisect_right(calendar, end)]
            observed.update(own.intersection(days))
            if first is not None and last is not None:
                in_hand.update(day for day in days if first <= day < first_stale_day(last))
    return frozenset(observed | (quoted - in_hand))


def held_quote_dates(prepared: PreparedAssetSeriesSet, scope_inputs: ScopeInputs) -> frozenset[date]:
    """The days the portfolio's return is read on (:func:`observation_days`): a benchmark's quotes don't count.
    Without ``held_history`` the assets held at the end count on every day."""
    quotes = _portfolio_quote_dates(prepared, scope_inputs)
    quoted = frozenset().union(*quotes.values())
    history = scope_inputs.held_history
    if history is None or not quoted:
        return quoted
    return observation_days(quotes, history.quoted_spans, history.spans, date_from=min(quoted), date_to=max(quoted))


def portfolio_twrr_returns(
    series: Sequence[PerimeterStep],
    observation_dates: AbstractSet[date] = frozenset(),
    *,
    opening_observed: bool = False,
) -> tuple[
    Optional[date],
    tuple[date, ...],
    tuple[float, ...],
    int,
    Optional[float],
    float,
]:
    """The portfolio TWRR as period returns, read on the observation days (developer's decision of 30/09/2026).

    ``series`` is the portfolio's own daily series in steps, unrounded (``financial_math.portfolio.perimeter_returns``): a step
    holds from its ``date`` to its ``through``, and the cumulative TWRR of a day is that of the step that holds it. A day on
    which nothing held was quoted is a zero return that no market produced. With `observation_dates` — the days a held asset
    was quoted — only those days are kept after the baseline, and each return is chain-linked from the cumulative TWRR across
    the days dropped; coverage is then measured against those days, not against the calendar. With none (nothing held has a
    quote), every calendar day is kept. What moved the value after the last of them is told on the day it last moved
    (``level_chain.closing_move``), so the returns always compound to the period's TWRR.

    The baseline is the series' first day, whose level is 0: when that day started from zero its own return (the TWRR's
    first point) is chained into the first observation. With `opening_observed` (:func:`opening_day_is_observed`) that day
    is an observation itself, so the baseline is the day before it, when the portfolio was worth nothing.

    A loss of the whole capital or more (possible with a negative cash balance) leaves nothing to compound the next day's
    return on: the series does not exist, and the call answers `undefined_metric`. So it does when the value is not known on
    some day of the period (a slice alone can be: `PerimeterState.UNKNOWN`): that day had a return, and nobody knows it.
    """
    if (unknown := next((step for step in series if step.state is PerimeterState.UNKNOWN), None)) is not None:
        raise RiskUnavailableError("The value of what was held is not known on some days of the period: its returns are undefined", code=RiskErrorCode.UNDEFINED_METRIC, details={"first_unknown_day": unknown.date.isoformat()})
    with_twrr = [step for step in series if step.cumulative is not None]
    if not with_twrr:
        return None, (), (), 0, None, 0.0
    baseline_day, last_day = with_twrr[0].date, with_twrr[-1].through
    if observation_dates:
        kept_days = [baseline_day, *(day for day in sorted(observation_dates) if baseline_day < day <= last_day and (step := value_at(series, day)) is not None and step.cumulative is not None)]
        points = [(day, value_at(series, day).cumulative) for day in kept_days]
        told = 1 + points[-1][1] if len(points) > 1 or opening_observed else Decimal("1")
        closing_day = closing_move([step.date for step in with_twrr], [1 + step.cumulative for step in with_twrr], after=kept_days[-1], told=told, through=last_day)
        if closing_day is not None:
            points.append((closing_day, value_at(series, closing_day).cumulative))
    else:
        points = [(day, step.cumulative) for step in with_twrr for day in days_through(max(step.date, baseline_day), step.through)]
    if opening_observed:
        points = [(baseline_day - timedelta(days=1), 0), *points]
    if len(points) < 2:
        return None, (), (), 0, None, 0.0
    cumulative = [0.0, *(float(twrr) for _day, twrr in points[1:])]
    if min(cumulative) <= -1.0:
        raise RiskUnavailableError("The portfolio's return reached -100% or less: the returns after it are undefined", code=RiskErrorCode.UNDEFINED_METRIC)
    returns = tuple(period_returns_from_cumulative(cumulative))
    return_dates = tuple(day for day, _twrr in points[1:])
    baseline = points[0][0]
    calendar_days = (return_dates[-1] - baseline).days
    annualization_factor = observed_annualization(len(returns), baseline, return_dates[-1])[1] if calendar_days > 0 else None
    if observation_dates:
        candidates = len({day for day in observation_dates if baseline < day <= return_dates[-1]} | {return_dates[-1]})
        coverage = min(1.0, len(returns) / candidates) if candidates else 0.0
    else:
        coverage = min(1.0, len(returns) / calendar_days) if calendar_days > 0 else 0.0
    return (
        baseline,
        return_dates,
        returns,
        calendar_days,
        annualization_factor,
        coverage,
    )


def context_analyzed_range(
    context: RiskExecutionContext,
) -> DateRangeModel:
    if context.primary_return_dates:
        return DateRangeModel(
            start=context.primary_return_dates[0],
            end=context.primary_return_dates[-1],
        )
    if context.prepared_series is not None and context.prepared_series.effective_range is not None:
        return context.prepared_series.effective_range
    return context.requested_range


def warning_asset_ids(warning: RiskWarning) -> list[int]:
    """The assets a warning is about, from `details.asset_ids` or a single `details.asset_id`."""
    raw = warning.details.get("asset_ids")
    if raw is None and "asset_id" in warning.details:
        raw = [warning.details["asset_id"]]
    return [asset_id for asset_id in (raw or []) if isinstance(asset_id, int) and not isinstance(asset_id, bool)]


def history_window_warnings(prepared: PreparedAssetSeriesSet, requested_range: DateRangeModel) -> list[RiskWarning]:
    """The late start of the prepared series, as warnings (RN-11, Q14, D383).

    The preparation flags it (`market_series.py`): `baseline_inside_requested_range` when no complete
    day lies before the requested start — a start on a Saturday has its Friday, so it raises nothing —
    and `short_history:<id>` for each asset with no point before it. Two warnings, neither degrading:
    the day the analysis really starts (the start of the analysed range, so the sentence and the
    level's box say the same day) and the assets whose history begins inside the period, named by
    `with_warning_asset_names`.
    """
    flags = set(prepared.warnings)
    warnings: list[RiskWarning] = []
    if "baseline_inside_requested_range" in flags and prepared.effective_range is not None:
        start = prepared.effective_range.start.isoformat()
        warnings.append(
            RiskWarning(
                code="analysis_starts_late",
                message_i18n_key="risk.warnings.analysis_starts_late",
                message_params={"start": start},
                message=f"The analysis starts on {start}: there is no complete day of prices before the requested start.",
                details={"start": start, "requested_start": requested_range.start.isoformat()},
                degrades_result=False,
            )
        )
    short_ids = sorted(int(flag.split(":", 1)[1]) for flag in flags if flag.startswith("short_history:") and flag.split(":", 1)[1].isdigit())
    if short_ids:
        warnings.append(
            RiskWarning(
                code="short_history",
                message_i18n_key="risk.warnings.short_history",
                message="Some assets have no price before the requested start: their history begins inside the period.",
                details={"asset_ids": short_ids},
                degrades_result=False,
            )
        )
    return warnings


def assets_excluded_warnings(excluded_assets: tuple[RiskExcludedAsset, ...]) -> list[RiskWarning]:
    """One `assets_excluded` warning per reason, so the sentence can say why the assets are missing.

    Keys are written out branch by branch: the i18n audit reads backend keys from their literal
    assignments, and one built at runtime would look unused.
    """
    by_reason: dict[str, list[int]] = {}
    for item in excluded_assets:
        by_reason.setdefault(item.reason, []).append(item.asset_id)
    code = "assets_excluded"
    message = "One or more scope assets were excluded from risk calculations."
    warnings: list[RiskWarning] = []
    for reason, asset_ids in sorted(by_reason.items()):
        details: dict = {"asset_ids": asset_ids, "reason": reason}
        if reason == "missing_price":
            warnings.append(RiskWarning(code=code, message=message, details=details, message_i18n_key="risk.warnings.assets_excluded_missing_price"))
        elif reason == "no_price_source":
            warnings.append(RiskWarning(code=code, message=message, details=details, message_i18n_key="risk.warnings.assets_excluded_no_price_source"))
        elif reason == "missing_fx":
            warnings.append(RiskWarning(code=code, message=message, details=details, message_i18n_key="risk.warnings.assets_excluded_missing_fx"))
        elif reason == "invalid_currency":
            warnings.append(RiskWarning(code=code, message=message, details=details, message_i18n_key="risk.warnings.assets_excluded_invalid_currency"))
        elif reason == "zero_price":
            warnings.append(RiskWarning(code=code, message=message, details=details, message_i18n_key="risk.warnings.assets_excluded_zero_price"))
        else:
            warnings.append(RiskWarning(code=code, message=message, details=details, message_i18n_key="risk.warnings.assets_excluded_insufficient_history"))
    return warnings


def dedupe_warnings(
    warnings: tuple[RiskWarning, ...],
) -> tuple[RiskWarning, ...]:
    seen: set[str] = set()
    result: list[RiskWarning] = []
    for warning in warnings:
        # `degrades_result` is off the wire (`exclude=True`), hence out of `model_dump`: named here, since the
        # result's OK or PARTIAL status reads it.
        key = json.dumps(
            {**warning.model_dump(mode="json"), "degrades_result": warning.degrades_result},
            sort_keys=True,
        )
        if key not in seen:
            seen.add(key)
            result.append(warning)
    return tuple(result)


def dedupe_exclusions(
    exclusions: tuple[RiskExcludedAsset, ...],
) -> tuple[RiskExcludedAsset, ...]:
    seen: set[tuple[int, str]] = set()
    result: list[RiskExcludedAsset] = []
    for exclusion in exclusions:
        key = (exclusion.asset_id, exclusion.reason)
        if key not in seen:
            seen.add(key)
            result.append(exclusion)
    return tuple(result)


async def with_warning_asset_names(db: AsyncSession, items: list[RiskAnalyticResult]) -> list[RiskAnalyticResult]:
    """Name the assets a warning is about, so its translated sentence can list them.

    Warnings carry asset ids in `details.asset_ids` (or a single `details.asset_id`); the display
    names are read once for the whole response and added to `message_params` as `names`
    (comma-separated) and `count`.
    """
    ids = sorted({asset_id for item in items for warning in item.warnings if warning.message_i18n_key for asset_id in warning_asset_ids(warning)})
    if not ids:
        return items
    names = dict((await db.execute(select(Asset.id, Asset.display_name).where(Asset.id.in_(ids)))).all())
    enriched: list[RiskAnalyticResult] = []
    for item in items:
        warnings = []
        for warning in item.warnings:
            asset_ids = warning_asset_ids(warning)
            if warning.message_i18n_key and asset_ids:
                params = {**warning.message_params, "names": ", ".join(names.get(asset_id, f"#{asset_id}") for asset_id in asset_ids), "count": len(asset_ids)}
                warning = warning.model_copy(update={"message_params": params})
            warnings.append(warning)
        enriched.append(item.model_copy(update={"warnings": warnings}))
    return enriched


def build_execution_context(
    *,
    request: RiskQueryRequest,
    scope_inputs: ScopeInputs,
    prepared: PreparedAssetSeriesSet,
    never_priced_asset_ids: frozenset[int] = frozenset(),
) -> RiskExecutionContext:
    prepared_by_asset = {item.returns.asset_id: item for item in prepared.series if item.returns.points}
    usable_scope_asset_ids = tuple(asset_id for asset_id in scope_inputs.requested_asset_ids if asset_id in prepared_by_asset)
    excluded_assets = scope_exclusions(scope_inputs.requested_asset_ids, prepared, never_priced_asset_ids)
    data_quality = merge_data_quality(
        scope_inputs.data_quality,
        prepared.data_quality,
    )
    execution_warnings = list(scope_inputs.warnings)
    execution_warnings.extend(assets_excluded_warnings(excluded_assets))
    execution_warnings.extend(history_window_warnings(prepared, request.date_range))

    primary_baseline_date: Optional[date] = None
    primary_return_dates: tuple[date, ...] = ()
    primary_returns: tuple[float, ...] = ()
    primary_return_basis = RiskReturnBasis.PRICE_ONLY
    annualization_factor = prepared.annualization_factor
    calendar_days = prepared.calendar_days
    coverage = prepared.calendar_coverage
    primary_series_error: Optional[RiskUnavailableError] = None
    primary_closing_day: Optional[date] = None

    series_sliced_asset_ids: tuple[int, ...] = ()

    # Historical mode reads what was really held day by day, for the whole portfolio, for its brokers and for a slice
    # of its assets alike. Today's weights replayed over the past are the other mode.
    if request.scope.kind == RiskScopeKind.PORTFOLIO and request.mode == RiskMode.HISTORICAL:
        observed = held_quote_dates(prepared, scope_inputs)
        try:
            twrr = portfolio_twrr_returns(scope_inputs.held_history.series if scope_inputs.held_history is not None else (), observation_dates=observed, opening_observed=opening_day_is_observed(prepared, scope_inputs))
        except RiskUnavailableError as exc:
            # Only the analytics that read this series pay for it (the service answers them with this error)
            primary_series_error = exc
            twrr = (None, (), (), 0, None, 0.0)
        primary_baseline_date, primary_return_dates, primary_returns, calendar_days, annualization_factor, coverage = twrr
        if observed and primary_return_dates and primary_return_dates[-1] not in observed:
            primary_closing_day = primary_return_dates[-1]
        primary_return_basis = RiskReturnBasis.TWRR
        if scope_inputs.slice_asset_ids and scope_inputs.held_history is not None:
            series_sliced_asset_ids = tuple(sorted({*scope_inputs.slice_asset_ids, *scope_inputs.held_history.held_in_range}))
    elif request.scope.kind == RiskScopeKind.PORTFOLIO:
        rows = {asset_id: tuple(float(point.value) for point in prepared_by_asset[asset_id].returns.points) for asset_id in usable_scope_asset_ids}
        usable_weights = {asset_id: scope_inputs.weights.get(asset_id, 0.0) for asset_id in usable_scope_asset_ids}
        usable_cash_weight = max(
            0.0,
            1.0 - sum(usable_weights.values()),
        )
        if rows and scope_inputs.composition_error is None:
            primary_returns = tuple(
                current_buy_and_hold_returns(
                    rows,
                    usable_weights,
                    cash_weight=usable_cash_weight,
                )
            )
            primary_return_dates = tuple(prepared.joint_return_dates)
            primary_baseline_date = prepared.baseline_date
            # The series is today's weights replayed over past asset returns, which is
            # neither a plain price series nor what the portfolio actually did. It is
            # declared as its own basis so the UI can say "backtest" as a fact read from
            # the result instead of inferring it from the request.
            primary_return_basis = RiskReturnBasis.CURRENT_COMPOSITION_BACKTEST
    elif isinstance(request.scope, AssetRiskScope):
        item = prepared_by_asset.get(request.scope.asset_id)
        if item is not None:
            primary_returns = tuple(float(point.value) for point in item.returns.points)
            primary_return_dates = tuple(point.date for point in item.returns.points)
            primary_baseline_date = item.returns.points[0].previous_valuation_date if item.returns.points else None

    usable_weights = {asset_id: scope_inputs.weights.get(asset_id, 0.0) for asset_id in usable_scope_asset_ids}
    usable_cash_weight = max(0.0, 1.0 - sum(usable_weights.values())) if scope_inputs.weights else scope_inputs.cash_weight
    return RiskExecutionContext(
        scope_kind=request.scope.kind,
        scope_reference=scope_reference(
            request,
            broker_ids=scope_inputs.broker_ids,
            slice_asset_ids=scope_inputs.slice_asset_ids,
        ),
        requested_range=request.date_range,
        target_currency=request.target_currency,
        mode=request.mode,
        composition_policy=request.composition_policy,
        scope_asset_ids=usable_scope_asset_ids,
        prepared_series=prepared,
        primary_baseline_date=primary_baseline_date,
        primary_return_dates=primary_return_dates,
        primary_returns=primary_returns,
        primary_return_basis=primary_return_basis,
        annualization_factor=annualization_factor,
        calendar_days=calendar_days,
        coverage=coverage,
        data_quality=data_quality,
        requested_scope_asset_ids=scope_inputs.requested_asset_ids,
        excluded_assets=excluded_assets,
        execution_warnings=tuple(execution_warnings),
        portfolio_data_quality=scope_inputs.data_quality,
        prepared_data_quality=prepared.data_quality,
        weights=scope_inputs.weights,
        asset_values=scope_inputs.asset_values,
        cash_weight=usable_cash_weight,
        excluded_weight=sum((scope_inputs.weights.get(item.asset_id, 0.0) for item in excluded_assets), 0.0),
        scope_value=scope_inputs.scope_value,
        broker_ids=scope_inputs.broker_ids,
        composition_as_of=scope_inputs.composition_as_of,
        primary_series_error=primary_series_error,
        primary_closing_day=primary_closing_day,
        sliced_asset_ids=scope_inputs.slice_asset_ids,
        series_sliced_asset_ids=series_sliced_asset_ids,
    )


def available_observations(
    plan: AnalyticPlan,
    context: RiskExecutionContext,
) -> Optional[int]:
    if plan.request.analytic_code == "correlation":
        # The plugin holds each cell to its own floor. Without a series in the scope there is no cell to mark, and the
        # prepared set does not say so: it may hold the benchmark's series.
        return None if context.scope_asset_ids else 0
    if plan.request.analytic_code == "risk_contribution" and not context.scope_asset_ids:
        # Nothing of the scope to contribute: the prepared set below may still hold the benchmark's series.
        return 0
    if reads_days_of_its_own(plan):
        # Each trajectory window has its own count, held to the floor where the tracks are prepared (risk/trajectory.py);
        # each yearly series has its own bars, and the plugin refuses only when none has a return.
        return None
    if plan.request.analytic_code in {
        "risk_contribution",
        "portfolio_optimization",
        # The weightless multi-asset family. A scope with no weights has no
        # aggregate series, so `context.n_observations` — which counts the
        # scope's own primary returns — is zero for it. Left on that branch
        # these analytics are refused for insufficient history before their
        # compute() is ever called, whatever their declared minimum: the
        # gate would be measuring the absence of a series they never asked
        # for. What they consume is the prepared set, so that is what is
        # counted, exactly as it already is for the two analytics above.
        "asset_set_kpi",
        "asset_set_var",
        "asset_set_drawdown",
        "asset_set_risk_return",
        "asset_set_comparison",
    }:
        return context.prepared_series.n_observations if context.prepared_series is not None else 0
    if plan.request.analytic_code == "rate_shock":
        # RN-25: the price change comes from the profile's duration, not from a return series.
        return None
    if plan.request.analytic_code == "stress":
        if getattr(plan.params, "method", None) == RiskStressMethod.HYPOTHETICAL:
            return None
        if context.historical_replay is None:
            return 0
        if not context.historical_replay.source_asset_ids:
            return None
        return context.historical_replay.prepared_series.n_observations
    return context.n_observations


def requires_valid_composition(
    plan: AnalyticPlan,
    context: RiskExecutionContext,
) -> bool:
    if context.mode != RiskMode.CURRENT_COMPOSITION:
        return False
    if context.scope_kind != RiskScopeKind.PORTFOLIO:
        return False
    return plan.request.analytic_code in {
        "risk_contribution",
        "stress",
        "comparison",
        "historical_var",
        "simulation",
    }


def never_held_warnings(warnings: Sequence[RiskWarning], held_asset_ids: AbstractSet[int]) -> tuple[RiskWarning, ...]:
    """``warnings`` for a reader of the slice's own series: `slice_assets_not_held` names the assets not held at the end,
    and one held on some day of the range is in that series. It stays for the ones never held."""
    kept: list[RiskWarning] = []
    for warning in warnings:
        if warning.code == "slice_assets_not_held":
            never_held = [asset_id for asset_id in warning_asset_ids(warning) if asset_id not in held_asset_ids]
            if not never_held:
                continue
            warning = warning.model_copy(update={"details": {**warning.details, "asset_ids": never_held}})
        kept.append(warning)
    return tuple(kept)


def success_result(
    *,
    plan: AnalyticPlan,
    context: RiskExecutionContext,
    computation: RiskComputation,
) -> RiskAnalyticResult:
    data_quality = plan_data_quality(plan, context)
    context_warnings = context.execution_warnings
    context_exclusions = context.excluded_assets
    if reads_no_price_series(plan):
        context_warnings = tuple(warning for warning in context_warnings if warning.code != "assets_excluded" and warning.code not in _HISTORY_WINDOW_WARNING_CODES)
        context_exclusions = ()
    elif reads_the_twrr_alone(plan, context):
        context_warnings = tuple(warning for warning in context_warnings if warning.code not in _COMPOSITION_WARNING_CODES | _HISTORY_WINDOW_WARNING_CODES)
        context_warnings = never_held_warnings(context_warnings, set(context.series_sliced_asset_ids))
        context_exclusions = ()
    warnings = dedupe_warnings(
        (
            *context_warnings,
            *computation.warnings,
        )
    )
    if data_quality.data_quality_status != DataQualityStatus.OK:
        warnings = dedupe_warnings((*warnings, *data_quality_warnings(data_quality)))
    status = RiskResultStatus.PARTIAL if any(warning.degrades_result for warning in warnings) or context_exclusions or computation.excluded_assets or data_quality.data_quality_status != DataQualityStatus.OK else RiskResultStatus.OK
    return RiskAnalyticResult(
        instance_id=plan.request.instance_id,
        analytic_code=plan.request.analytic_code,
        status=status,
        output=computation.output,
        metadata=result_metadata(
            plan,
            context,
            computation=computation,
        ),
        data_quality=data_quality,
        warnings=list(warnings),
    )


def result_metadata(
    plan: AnalyticPlan,
    context: RiskExecutionContext,
    *,
    computation: Optional[RiskComputation] = None,
) -> RiskResultMetadata:
    n_observations = computation.n_observations if computation is not None and computation.n_observations is not None else context.n_observations
    calendar_days = computation.calendar_days if computation is not None and computation.calendar_days is not None else context.calendar_days
    annualization_factor = computation.annualization_factor if computation is not None and computation.annualization_factor is not None else context.annualization_factor
    coverage = computation.coverage if computation is not None and computation.coverage is not None else context.coverage
    if n_observations == 0:
        calendar_days = 0
        annualization_factor = None

    analyzed_range = computation.analyzed_range if computation is not None and computation.analyzed_range is not None else context_analyzed_range(context)
    reads_the_twrr = reads_the_twrr_alone(plan, context)
    context_exclusions = () if reads_no_price_series(plan) or reads_the_twrr else context.excluded_assets
    # What this figure was measured on: a slice's own series holds the assets sold since, the per-asset series do not
    own_slice = context.series_sliced_asset_ids if reads_the_twrr else ()
    sliced_asset_ids = own_slice or context.sliced_asset_ids
    computation_exclusions = computation.excluded_assets if computation is not None else ()
    exclusions = dedupe_exclusions(
        (
            *context_exclusions,
            *computation_exclusions,
        )
    )
    return RiskResultMetadata(
        analyzed_range=analyzed_range,
        n_observations=n_observations,
        calendar_days=calendar_days,
        annualization_factor=annualization_factor,
        coverage=max(0.0, min(1.0, coverage)),
        currency=context.target_currency,
        scope=context.scope_kind,
        scope_reference=portfolio_reference(context.broker_ids, own_slice) if own_slice else context.scope_reference,
        broker_ids=(list(context.broker_ids) if context.scope_kind == RiskScopeKind.PORTFOLIO else None),
        sliced_asset_ids=(list(sliced_asset_ids) if context.scope_kind == RiskScopeKind.PORTFOLIO and sliced_asset_ids else None),
        composition_as_of=(context.composition_as_of if context.scope_kind == RiskScopeKind.PORTFOLIO else None),
        method=computation.method if computation is not None else None,
        params=plan.params.model_dump(mode="json", exclude_none=True),
        mode=context.mode,
        composition_policy=context.composition_policy,
        return_basis=(computation.return_basis if computation is not None and computation.return_basis is not None else context.primary_return_basis),
        comparison_asset_id=(computation.comparison_asset_id if computation is not None else getattr(plan.params, "comparison_asset_id", None)),
        risk_free=computation.risk_free if computation is not None else None,
        excluded_assets=list(exclusions),
        algorithm_version=plan.analytic_class.algorithm_version,
        computed_at=datetime.now(UTC),
        sampling_method=(computation.sampling_method if computation is not None else None),
        path_count=computation.path_count if computation is not None else None,
        random_seed=(computation.random_seed if computation is not None else None),
        sobol_start_index=(computation.sobol_start_index if computation is not None else None),
        bootstrap_seed=(computation.bootstrap_seed if computation is not None else None),
        historical_replay_audit=(computation.historical_replay_audit if computation is not None else None),
    )


def unavailable_result(
    request: RiskAnalyticRequest,
    code: RiskErrorCode,
    message: str,
    *,
    details: Optional[dict] = None,
    metadata: Optional[RiskResultMetadata] = None,
    data_quality: Optional[DataQualityReport] = None,
) -> RiskAnalyticResult:
    return RiskAnalyticResult(
        instance_id=request.instance_id,
        analytic_code=request.analytic_code,
        status=RiskResultStatus.UNAVAILABLE,
        metadata=metadata,
        data_quality=data_quality,
        error=RiskError(
            code=code,
            message=message,
            details=details or {},
        ),
    )
