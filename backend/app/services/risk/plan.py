"""The plan of one analytic in a risk request, and the kind of calculation it asks for."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel

from backend.app.schemas.risk.scope import RiskAnalyticRequest
from backend.app.schemas.risk.vocabulary import RiskOutputKind, RiskReturnBasis, RiskStressMethod
from backend.app.services.risk.base import (
    RiskAnalytic,
    RiskExecutionContext,
    RiskSeriesInputs,
)

PORTFOLIO_TRACK = "trajectory_portfolio"
# The layers of the trajectory: none reads the portfolio's history of the period (the portfolio's own reads a longer one)
TRAJECTORY_ANALYTICS = frozenset({"trajectory_positions", "trajectory_ratios", "trajectory_benchmark", PORTFOLIO_TRACK})
# The portfolio's returns by calendar year, over its whole life
YEARLY_RETURNS = "yearly_returns"
# The analytics that read days of their own: a request for them alone reads neither the period's prices nor its history
OWN_DAYS_ANALYTICS = TRAJECTORY_ANALYTICS | {YEARLY_RETURNS}


@dataclass(frozen=True, slots=True)
class AnalyticPlan:
    request: RiskAnalyticRequest
    analytic_class: type[RiskAnalytic]
    analytic: RiskAnalytic
    params: BaseModel


def is_historical_replay_plan(plan: AnalyticPlan) -> bool:
    return plan.request.analytic_code == "stress" and getattr(plan.params, "method", None) == RiskStressMethod.HISTORICAL_REPLAY


def is_simulation_plan(plan: AnalyticPlan) -> bool:
    """The simulation prepares its own history (RN-16, developer's Q4 c): all the common history, never the period."""
    return plan.request.analytic_code == "simulation"


def is_trajectory_plan(plan: AnalyticPlan) -> bool:
    """One layer of the trajectory: it reads the prices from one window before the period, on a calendar of its own."""
    return plan.request.analytic_code in TRAJECTORY_ANALYTICS


def is_yearly_returns_plan(plan: AnalyticPlan) -> bool:
    """The returns by calendar year: they read the portfolio's whole life, whatever the period."""
    return plan.request.analytic_code == YEARLY_RETURNS


def reads_days_of_its_own(plan: AnalyticPlan) -> bool:
    return plan.request.analytic_code in OWN_DAYS_ANALYTICS


def is_hypothetical_plan(plan: AnalyticPlan) -> bool:
    return plan.request.analytic_code == "stress" and getattr(plan.params, "method", None) == RiskStressMethod.HYPOTHETICAL


def reads_no_price_series(plan: AnalyticPlan) -> bool:
    """Whether the plan's figures come from no price series: the hypothetical stress (shocks on today's weights) and the
    rates scenario (the profile's duration, RN-25). The series' data quality, history warnings and exclusions are not
    theirs."""
    return is_hypothetical_plan(plan) or plan.request.analytic_code == "rate_shock"


def reads_asset_profile(plan: AnalyticPlan) -> bool:
    """Whether the plan reads the assets' profile: the hypothetical stress (countries and sectors, D3) and the rates
    scenario (the modified duration, RN-25)."""
    return is_hypothetical_plan(plan) or plan.request.analytic_code == "rate_shock"


def is_geography_hypothetical_plan(plan: AnalyticPlan) -> bool:
    return is_hypothetical_plan(plan) and getattr(getattr(plan, "params", None), "dimension", None).value == "geography"


def series_inputs_of(plan: AnalyticPlan, context: RiskExecutionContext) -> RiskSeriesInputs:
    """The series this request reads: what the analytic declares, but for the risk/return of a portfolio on its real history.
    There it publishes the whole and no holding, so it reads the TWRR alone, where the other mode reads each asset too."""
    if plan.analytic_class.output_kind == RiskOutputKind.RISK_RETURN and context.primary_return_basis == RiskReturnBasis.TWRR:
        return RiskSeriesInputs.PRIMARY
    return plan.analytic_class.series_inputs


def reads_a_benchmark_beside_the_twrr(plan: AnalyticPlan, context: RiskExecutionContext) -> bool:
    """Whether the analytic compares the portfolio TWRR with an asset over the period; the trajectory reads days of its own."""
    return context.primary_return_basis == RiskReturnBasis.TWRR and not is_trajectory_plan(plan) and series_inputs_of(plan, context) == RiskSeriesInputs.PRIMARY_AND_BENCHMARK


def reads_the_twrr_alone(plan: AnalyticPlan, context: RiskExecutionContext) -> bool:
    """Whether the analytic reads the portfolio TWRR and no scope asset series (developer's decision of 29/09/2026).

    The TWRR already values every holding, so such a result loses nothing when a scope asset has no
    series of its own, and does not inherit the scope's exclusions.
    """
    return context.primary_return_basis == RiskReturnBasis.TWRR and series_inputs_of(plan, context) != RiskSeriesInputs.SCOPE_ASSETS
