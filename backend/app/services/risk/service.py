"""Bulk orchestration for risk analytics: the request's plans, run against one scope."""

from __future__ import annotations

from collections.abc import Set as AbstractSet
from dataclasses import replace
from datetime import date

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.logging_config import get_logger
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityExclusionReason
from backend.app.schemas.risk.results import RiskAnalyticResult, RiskError, RiskQueryResponse
from backend.app.schemas.risk.scope import RiskAssetEligibility, RiskEligibilityRequest, RiskEligibilityResponse, RiskMissingFx, RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskEligibilityLevel, RiskEligibilityReason, RiskErrorCode, RiskResultStatus, RiskScopeKind
from backend.app.services.assets.market_calendar import ensure_market_holidays
from backend.app.services.financial_math.portfolio.scope_reads import PortfolioReads
from backend.app.services.market_series import starts_inside_the_range
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS, STALE_PRICE_THRESHOLD_DAYS
from backend.app.services.risk.base import RiskExecutionContext, RiskUnavailableError
from backend.app.services.risk.benchmark_days import LastPrice
from backend.app.services.risk.data_quality import merge_data_quality, plan_data_quality, with_asset_set_quality_issues
from backend.app.services.risk.eligibility import (
    analysis_eligibility,
    common_quoted_range,
    load_price_window_facts,
    period_limits_coverage,
    quote_days,
    suggested_analysis_ranges,
)
from backend.app.services.risk.plan import AnalyticPlan, is_geography_hypothetical_plan, is_historical_replay_plan, is_simulation_plan, is_trajectory_plan, is_yearly_returns_plan, reads_a_benchmark_beside_the_twrr, reads_asset_profile, reads_days_of_its_own, reads_the_twrr_alone
from backend.app.services.risk.registry import RiskAnalyticRegistry
from backend.app.services.risk.replay import prepare_historical_replay_context
from backend.app.services.risk.results import available_observations, build_execution_context, requires_valid_composition, result_metadata, success_result, unavailable_result, with_warning_asset_names
from backend.app.services.risk.scope import RiskScopeNotFoundError, bounded_range, geography_group_members, last_prices_on, load_asset_classifications, load_existing_asset_ids, load_never_priced_asset_ids, load_scope_inputs, prepare_asset_series, prepare_from_the_beginning, scope_exclusions
from backend.app.services.risk.simulation_window import prepare_simulation_context
from backend.app.services.risk.trajectory import TrajectoryContexts
from backend.app.services.risk.yearly import yearly_context

logger = get_logger(__name__)


class RiskService:
    """Resolve one scope and execute multiple DB-free analytics in isolation."""

    def __init__(self, db: AsyncSession, reads: PortfolioReads | None = None) -> None:
        """``reads``: what the caller's request has read already; without it each question reads anew (EX-P7d)."""
        self.db = db
        self.reads = reads

    @staticmethod
    def catalog():
        return RiskAnalyticRegistry.list_definitions()

    async def execute(  # noqa: C901 — per-analytic orchestration loop; branches are guard/exception continues
        self,
        *,
        user_id: int,
        request: RiskQueryRequest,
    ) -> RiskQueryResponse:
        # R13-SEC8-1b: the scope's prices and its report walk the range day by day, so every step reads it bounded.
        request = request.model_copy(update={"date_range": bounded_range(request.date_range)})
        plans: dict[int, AnalyticPlan] = {}
        results: dict[int, RiskAnalyticResult] = {}
        for index, analytic_request in enumerate(request.analytics):
            analytic_class = RiskAnalyticRegistry.get_plugin(analytic_request.analytic_code)
            if analytic_class is None:
                results[index] = unavailable_result(
                    analytic_request,
                    RiskErrorCode.ANALYTIC_NOT_FOUND,
                    f"Unknown risk analytic '{analytic_request.analytic_code}'",
                )
                continue
            if request.scope.kind not in analytic_class.supported_scopes:
                results[index] = unavailable_result(
                    analytic_request,
                    RiskErrorCode.INCOMPATIBLE_SCOPE,
                    f"Analytic '{analytic_request.analytic_code}' does not support scope '{request.scope.kind.value}'",
                )
                continue
            if request.mode not in analytic_class.supported_modes:
                results[index] = unavailable_result(
                    analytic_request,
                    RiskErrorCode.INCOMPATIBLE_MODE,
                    f"Analytic '{analytic_request.analytic_code}' does not support mode '{request.mode.value}'",
                )
                continue
            try:
                params = analytic_class.validate_params(analytic_request.parameters)
            except ValidationError as exc:
                results[index] = unavailable_result(
                    analytic_request,
                    RiskErrorCode.INVALID_PARAMETERS,
                    f"Invalid parameters for analytic '{analytic_request.analytic_code}'",
                    details={"validation_errors": [error["msg"] for error in exc.errors(include_url=False)]},
                )
                continue
            plans[index] = AnalyticPlan(
                request=analytic_request,
                analytic_class=analytic_class,
                analytic=analytic_class(),
                params=params,
            )

        reads = self.reads or PortfolioReads(self.db)
        scope_inputs = await load_scope_inputs(
            self.db,
            user_id=user_id,
            request=request,
            reads=reads,
        )
        comparison_dependency_asset_ids = {int(comparison_asset_id) for plan in plans.values() if (comparison_asset_id := getattr(plan.params, "comparison_asset_id", None)) is not None}
        replay_proxy_asset_ids = {int(proxy.proxy_asset_id) for plan in plans.values() if is_historical_replay_plan(plan) for proxy in getattr(plan.params, "proxy_assets", ())}
        yearly_benchmark_ids = {asset_id for plan in plans.values() if is_yearly_returns_plan(plan) for asset_id in plan.params.benchmark_asset_ids}
        existing_asset_ids = await load_existing_asset_ids(self.db, set(scope_inputs.requested_asset_ids) | comparison_dependency_asset_ids | replay_proxy_asset_ids | yearly_benchmark_ids)
        missing_scope_asset_ids = set(scope_inputs.requested_asset_ids) - existing_asset_ids
        if missing_scope_asset_ids:
            raise RiskScopeNotFoundError(f"Unknown asset IDs in risk scope: {sorted(missing_scope_asset_ids)}")

        # One holiday table per request, handed to every preparation and reading of it (see `market_calendar`).
        market_holidays = await ensure_market_holidays()
        # The trajectory layers and the yearly returns read other days than the period's: with nothing else asked, it is not read.
        only_own_days = bool(plans) and all(reads_days_of_its_own(plan) for plan in plans.values())
        try:
            prepared = await prepare_asset_series(
                self.db,
                asset_ids=() if only_own_days else tuple(sorted(set(scope_inputs.requested_asset_ids) | (comparison_dependency_asset_ids & existing_asset_ids))),
                date_range=request.date_range,
                target_currency=request.target_currency,
                market_holidays=market_holidays,
            )
        except RiskUnavailableError as exc:
            # J-50: a scope refused as a whole (its prices exceed a size limit) answers every planned analytic with that
            # refusal; one already answered (unknown, invalid parameters) keeps its own.
            for index, plan in plans.items():
                if index not in results:
                    results[index] = unavailable_result(plan.request, exc.code, str(exc), details=exc.details)
            return await self._response(request, results)
        never_priced_asset_ids = await load_never_priced_asset_ids(
            self.db,
            tuple(item.asset_id for item in scope_exclusions(scope_inputs.requested_asset_ids, prepared) if item.reason == DataQualityExclusionReason.MISSING_PRICE),
        )
        if scope_inputs.held_history is not None and not only_own_days:
            # An asset left out of the measures on single assets was still held: the portfolio's return is read on its quote days
            own_series = {item.returns.asset_id for item in prepared.series}
            left_out = [asset_id for asset_id in scope_inputs.requested_asset_ids if asset_id not in own_series]
            excluded_quote_dates = await quote_days(self.db, asset_ids=left_out, date_range=request.date_range, target_currency=request.target_currency, market_holidays=market_holidays)
            scope_inputs = replace(scope_inputs, held_history=replace(scope_inputs.held_history, excluded_quote_dates=excluded_quote_dates))
        context = build_execution_context(
            request=request,
            scope_inputs=scope_inputs,
            prepared=prepared,
            never_priced_asset_ids=never_priced_asset_ids,
        )
        if only_own_days:
            # An unread period excludes nobody: each analytic states its own exclusions.
            context = replace(context, excluded_assets=(), execution_warnings=scope_inputs.warnings)
        if starts_inside_the_range(prepared) and any(reads_a_benchmark_beside_the_twrr(plan, context) for plan in plans.values()):
            # The joint calendar waits for the first price of every asset, the portfolio's own history does not: its benchmark
            # is read on the days before it too, as the trajectory reads it.
            benchmark_ids = {item.returns.asset_id for item in prepared.series} & comparison_dependency_asset_ids
            benchmark_series, earlier_quality = await prepare_from_the_beginning(self.db, prepared, asset_ids=tuple(sorted(benchmark_ids)), market_holidays=market_holidays)
            context = replace(context, benchmark_series=benchmark_series, prepared_data_quality=merge_data_quality(prepared.data_quality, earlier_quality))
        if beside_the_twrr := {int(plan.params.comparison_asset_id) for plan in plans.values() if reads_a_benchmark_beside_the_twrr(plan, context)}:
            context = replace(context, benchmark_last_prices=await self._benchmark_last_prices(context, beside_the_twrr))
        if any(reads_asset_profile(plan) for plan in plans.values()):
            context = replace(
                context,
                asset_classifications=await load_asset_classifications(self.db, scope_inputs.requested_asset_ids, request.date_range.end or request.date_range.start),
                geography_groups=(geography_group_members() if any(is_geography_hypothetical_plan(plan) for plan in plans.values()) else {}),
            )

        trajectories = TrajectoryContexts(self.db, user_id=user_id, request=request, scope_inputs=scope_inputs, context=context, market_holidays=market_holidays, reads=reads)
        for index, plan in plans.items():
            if index in results:
                continue
            comparison_asset_id = getattr(plan.params, "comparison_asset_id", None)
            if comparison_asset_id is not None and comparison_asset_id not in existing_asset_ids:
                results[index] = unavailable_result(
                    plan.request,
                    RiskErrorCode.INVALID_PARAMETERS,
                    f"Comparison asset {comparison_asset_id} does not exist",
                    details={"comparison_asset_id": comparison_asset_id},
                    metadata=result_metadata(plan, context),
                    data_quality=plan_data_quality(plan, context),
                )
                continue
            if is_yearly_returns_plan(plan) and (unknown_asset_ids := [asset_id for asset_id in plan.params.benchmark_asset_ids if asset_id not in existing_asset_ids]):
                results[index] = unavailable_result(
                    plan.request,
                    RiskErrorCode.INVALID_PARAMETERS,
                    f"Benchmark assets {unknown_asset_ids} do not exist",
                    details={"benchmark_asset_ids": unknown_asset_ids},
                    metadata=result_metadata(plan, context),
                    data_quality=plan_data_quality(plan, context),
                )
                continue
            if requires_valid_composition(plan, context) and scope_inputs.composition_error:
                results[index] = unavailable_result(
                    plan.request,
                    scope_inputs.composition_error.code,
                    scope_inputs.composition_error.message,
                    details=scope_inputs.composition_error.details,
                    metadata=result_metadata(plan, context),
                    data_quality=plan_data_quality(plan, context),
                )
                continue
            plan_context = context
            if is_historical_replay_plan(plan) or is_simulation_plan(plan) or reads_days_of_its_own(plan):
                try:
                    if is_trajectory_plan(plan):
                        plan_context = await trajectories.context_for(plan)
                    elif is_yearly_returns_plan(plan):
                        plan_context = await yearly_context(
                            self.db,
                            user_id=user_id,
                            request=request,
                            scope_inputs=scope_inputs,
                            context=context,
                            benchmark_asset_ids=tuple(plan.params.benchmark_asset_ids),
                            include_portfolio=plan.params.include_portfolio,
                            market_holidays=market_holidays,
                            reads=reads,
                        )
                    elif is_simulation_plan(plan):
                        plan_context = await prepare_simulation_context(
                            self.db,
                            request=request,
                            scope_inputs=scope_inputs,
                            never_priced_asset_ids=never_priced_asset_ids,
                            horizon_days=plan.params.horizon_days,
                            market_holidays=market_holidays,
                            history_start=plan.params.history_start,
                            history_end=plan.params.history_end,
                        )
                    else:
                        plan_context = await prepare_historical_replay_context(
                            self.db,
                            plan=plan,
                            context=context,
                            scope_inputs=scope_inputs,
                            existing_asset_ids=existing_asset_ids,
                            target_currency=request.target_currency,
                            market_holidays=market_holidays,
                        )
                except RiskUnavailableError as exc:
                    results[index] = unavailable_result(
                        plan.request,
                        exc.code,
                        str(exc),
                        details=exc.details,
                        metadata=result_metadata(plan, context),
                        data_quality=plan_data_quality(plan, context),
                    )
                    continue
            if (series_error := plan_context.primary_series_error) is not None and reads_the_twrr_alone(plan, plan_context):
                results[index] = unavailable_result(
                    plan.request,
                    series_error.code,
                    str(series_error),
                    details=series_error.details,
                    metadata=result_metadata(plan, plan_context),
                    data_quality=plan_data_quality(plan, plan_context),
                )
                continue
            observations = available_observations(plan, plan_context)
            if observations is not None and observations < plan.analytic_class.min_observations:
                results[index] = unavailable_result(
                    plan.request,
                    RiskErrorCode.INSUFFICIENT_HISTORY,
                    f"Analytic '{plan.request.analytic_code}' requires at least {plan.analytic_class.min_observations} observations",
                    details={
                        "observations": observations,
                        "required": plan.analytic_class.min_observations,
                    },
                    metadata=result_metadata(plan, plan_context),
                    data_quality=plan_data_quality(plan, plan_context),
                )
                continue
            try:
                computation = await plan.analytic.execute(
                    plan.params,
                    plan_context,
                )
            except RiskUnavailableError as exc:
                results[index] = unavailable_result(
                    plan.request,
                    exc.code,
                    str(exc),
                    details=exc.details,
                    metadata=result_metadata(plan, plan_context),
                    data_quality=plan_data_quality(plan, plan_context),
                )
                continue
            except Exception as exc:
                # Every failure that a plugin did not DECLARE lands here, and it is
                # reported as ours rather than as a property of the user's data.
                #
                # This branch used to be preceded by `except (ValueError,
                # ArithmeticError)`, which answered the same class of event with
                # `UNDEFINED_METRIC` -- "The metric is undefined for these data." --
                # and, unlike this one, WITHOUT logging. Two consequences made that
                # the wrong pairing, and neither is a matter of taste:
                #
                #  * a violated internal invariant was delivered to the user as a
                #    verdict about their portfolio. Nobody reports a bug they have
                #    been told is a limitation of their own data, so the defect was
                #    both invisible to us (no log) and un-actionable for them;
                #  * an over-reported fault gets investigated and then narrowed into
                #    an explicit code; an under-reported one stays silent forever.
                #    The two errors are not symmetric, so the safe default is the
                #    one that says "we failed" rather than "your data cannot".
                #
                # A metric that is genuinely undefined for well-formed data is NOT
                # expressed by raising: it is a per-value `RiskValueStatus.UNDEFINED`
                # (see `correlation.py`), which keeps the rest of the result usable.
                # So an exception arriving here never meant "undefined metric" in the
                # first place. `UNDEFINED_METRIC` stays in the enum for a plugin that
                # declares it through `RiskUnavailableError`, caught above.
                #
                # `str(exc)` is deliberately NOT propagated: internal English prose
                # would reach the payload while the client renders only the code. The
                # detail belongs in the log, where it is actionable; the code is what
                # crosses the wire.
                logger.exception(
                    "Risk analytic execution failed",
                    analytic_code=plan.request.analytic_code,
                    error_type=type(exc).__name__,
                )
                results[index] = RiskAnalyticResult(
                    instance_id=plan.request.instance_id,
                    analytic_code=plan.request.analytic_code,
                    status=RiskResultStatus.FAILED,
                    metadata=result_metadata(plan, plan_context),
                    data_quality=plan_data_quality(plan, plan_context),
                    error=RiskError(
                        code=RiskErrorCode.EXECUTION_FAILED,
                        message="Risk analytic execution failed",
                        details={"error_type": type(exc).__name__},
                    ),
                )
                continue
            results[index] = success_result(
                plan=plan,
                context=plan_context,
                computation=computation,
            )

        return await self._response(request, results)

    async def _benchmark_last_prices(self, context: RiskExecutionContext, asset_ids: AbstractSet[int]) -> dict[int, dict[date, LastPrice]]:
        """The last price of each benchmark on the days of the portfolio's returns, and on the one they start from, that its
        prepared series has no value on."""
        if context.primary_baseline_date is None:
            return {}
        days = (context.primary_baseline_date, *context.primary_return_dates)
        last_prices: dict[int, dict[date, LastPrice]] = {}
        for series in context.prepared_series.series:
            asset_id = series.returns.asset_id
            if asset_id in asset_ids:
                valued = {point.valuation_date for point in (context.benchmark_series.get(asset_id) or series).valuations.points}
                last_prices[asset_id] = await last_prices_on(self.db, asset_id=asset_id, days=[day for day in days if day not in valued], target_currency=context.target_currency)
        return last_prices

    async def _response(self, request: RiskQueryRequest, results: dict[int, RiskAnalyticResult]) -> RiskQueryResponse:
        """The response: one result per requested analytic, in request order, with its warnings' asset names."""
        items = await with_warning_asset_names(self.db, [results[index] for index in range(len(request.analytics))])
        if request.scope.kind == RiskScopeKind.ASSET_SET:
            items = await with_asset_set_quality_issues(self.db, items)
        return RiskQueryResponse(items=items)

    async def asset_eligibility(self, request: RiskEligibilityRequest) -> RiskEligibilityResponse:
        """Whether each asset can take part in a risk analysis of the requested period.

        Read from the asset's own quotes, not from a joint calendar, so the answer for one asset does
        not depend on what else is selected. An unknown asset has no quotes and is ineligible.
        """
        start = request.date_range.start
        end = request.date_range.end or start
        asset_ids = list(dict.fromkeys(request.asset_ids))
        market_holidays = await ensure_market_holidays()
        facts = await load_price_window_facts(self.db, asset_ids=asset_ids, window_start=start, window_end=end, target_currency=request.target_currency, market_holidays=market_holidays)
        items: list[RiskAssetEligibility] = []
        for asset_id in asset_ids:
            fact = facts[asset_id]
            level, reasons = analysis_eligibility(fact, start, end)
            items.append(
                RiskAssetEligibility(
                    asset_id=asset_id,
                    level=level,
                    reasons=list(reasons),
                    first_quote=fact.first_quote,
                    last_quote=fact.last_quote,
                    quotes_in_period=fact.quotes_in_window,
                    missing_fx=RiskMissingFx(from_currency=fact.currency, to_currency=request.target_currency, first_rate_date=fact.fx_first_rate_date) if RiskEligibilityReason.MISSING_FX in reasons and fact.currency else None,
                    zero_price_date=fact.zero_price_date,
                )
            )
        # A common period is proposed only when the chosen period is what troubles a quoted asset —
        # it starts late, stops early or is quoted only outside the period (developer's decision of
        # 24/09/2026); an asset without any quote cannot be helped by any period.
        quoted_ids = [asset_id for asset_id in asset_ids if facts[asset_id].first_quote_ever is not None]
        common = common_quoted_range(facts[asset_id] for asset_id in quoted_ids)
        suggested = None
        if any(period_limits_coverage(facts[asset_id], start, end) for asset_id in quoted_ids):
            for candidate in suggested_analysis_ranges(common, start, end):
                if await self._every_asset_eligible(quoted_ids, candidate, request.target_currency, market_holidays):
                    suggested = candidate
                    break
        return RiskEligibilityResponse(
            items=items,
            min_quotes=RISK_MIN_OBSERVATIONS,
            stale_days=STALE_PRICE_THRESHOLD_DAYS,
            common_range=DateRangeModel(start=common[0], end=common[1]) if common else None,
            suggested_range=DateRangeModel(start=suggested[0], end=suggested[1]) if suggested else None,
        )

    async def _every_asset_eligible(self, asset_ids: list[int], window: tuple[date, date], target_currency: str, market_holidays: AbstractSet[date] = frozenset()) -> bool:
        """Whether every asset is eligible, without warnings, for an analysis of `window`."""
        start, end = window
        facts = await load_price_window_facts(self.db, asset_ids=asset_ids, window_start=start, window_end=end, target_currency=target_currency, market_holidays=market_holidays)
        return all(analysis_eligibility(facts[asset_id], start, end)[0] == RiskEligibilityLevel.ELIGIBLE for asset_id in asset_ids)


__all__ = [
    "RiskService",
]
