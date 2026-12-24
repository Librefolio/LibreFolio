"""The returns by calendar year over the portfolio's whole life, with the benchmarks beside it."""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, field_validator

from backend.app.schemas.risk.outputs import RiskYearlyBenchmark, RiskYearlyReturn, RiskYearlyReturnsOutput
from backend.app.schemas.risk.results import RiskExcludedAsset
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskMode, RiskOutputKind, RiskReturnBasis, RiskScopeKind
from backend.app.services.financial_math.returns import observed_annualization
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.risk.base import RiskAnalytic, RiskComputation, RiskExecutionContext, RiskSeriesInputs, RiskUnavailableError
from backend.app.services.risk.metrics import CalendarYearReturn, calendar_year_returns
from backend.app.services.risk.registry import RiskAnalyticRegistry

MAX_BENCHMARKS = 20


class YearlyReturnsParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    benchmark_asset_ids: list[PositiveInt] = Field(default_factory=list, max_length=MAX_BENCHMARKS)
    # False for a benchmark added to bars already on screen: the portfolio's are the same, and cost the most
    include_portfolio: bool = True

    @field_validator("benchmark_asset_ids")
    @classmethod
    def validate_unique(cls, value: list[int]) -> list[int]:
        if len(value) != len(set(value)):
            raise ValueError("benchmark_asset_ids must not hold duplicates")
        return value


@register_plugin(RiskAnalyticRegistry)
class YearlyReturnsAnalytic(RiskAnalytic):
    """The bars of each calendar year, from the first day the portfolio was worth something.

    The period of the request changes nothing: ``risk/yearly.py`` reads the whole life of the portfolio, and each benchmark
    alone inside it. Every series has its own years, its own dates and its own partial ones.
    """

    analytic_code = "yearly_returns"
    # 1.1.0 (release 1.5, Trajectory) — the returns do not move; a year whose value moved after its last observation ends on the
    # day of that move, no more on its own last day, unless a week and more stood still after it.
    # 1.4.0 (release 1.5, Trajectory) — a day on which nothing of a known value is above zero has an
    # unknown return, where it read as a loss of everything: its year has no bar.
    algorithm_version = "1.4.0"
    name_i18n_key = "risk.analytics.yearlyReturns.name"
    description_i18n_key = "risk.analytics.yearlyReturns.description"
    output_kind = RiskOutputKind.YEARLY_RETURNS
    supported_scopes = (RiskScopeKind.PORTFOLIO,)
    supported_modes = (RiskMode.HISTORICAL,)
    params_model = YearlyReturnsParams
    # A return is a fact, not a statistic: one is enough for a bar, which says from when to when it runs
    min_observations = 1
    series_inputs = RiskSeriesInputs.PRIMARY

    def compute(self, params: YearlyReturnsParams, context: RiskExecutionContext) -> RiskComputation:
        readings = context.yearly
        if readings is None:
            raise RiskUnavailableError("The portfolio's whole life is not prepared", code=RiskErrorCode.DATA_UNAVAILABLE)
        portfolio_dates = [day for span in readings.portfolio for day in span.dates]
        if params.include_portfolio and not portfolio_dates and not any(benchmark.spans for benchmark in readings.benchmarks):
            raise RiskUnavailableError("No series has a return yet", code=RiskErrorCode.INSUFFICIENT_HISTORY, details={"observations": 0, "required": self.min_observations})
        window_end = context.composition_as_of or readings.life.end
        years = calendar_year_returns(readings.portfolio, window_end=window_end)
        published = [year for year in years if year.year not in readings.unknown_years]
        benchmarks = [
            RiskYearlyBenchmark(
                asset_id=benchmark.asset_id,
                years=_published(calendar_year_returns(benchmark.spans, window_end=window_end)),
                unavailable_reason=benchmark.unavailable_reason,
            )
            for benchmark in readings.benchmarks
        ]
        told = {year.year for year in published}
        calendar_days, annualization_factor = observed_annualization(len(portfolio_dates), readings.portfolio[0].baseline, portfolio_dates[-1]) if portfolio_dates else (0, None)
        return RiskComputation(
            output=RiskYearlyReturnsOutput(portfolio_years=_published(published), benchmarks=benchmarks),
            method=self.analytic_code,
            excluded_assets=tuple(RiskExcludedAsset(asset_id=benchmark.asset_id, reason=benchmark.unavailable_reason) for benchmark in readings.benchmarks if benchmark.unavailable_reason is not None),
            analyzed_range=readings.life,
            n_observations=len(portfolio_dates),
            calendar_days=calendar_days,
            annualization_factor=annualization_factor,
            # The part of the portfolio's observations that a bar tells: not those of a year with an unknown value
            coverage=sum(day.year in told for day in portfolio_dates) / len(portfolio_dates) if portfolio_dates else 0.0,
            return_basis=RiskReturnBasis.TWRR,
        )


def _published(years: Sequence[CalendarYearReturn]) -> list[RiskYearlyReturn]:
    return [RiskYearlyReturn(year=year.year, start_date=year.start, end_date=year.end, period_return=year.period_return, complete=year.complete) for year in years]
