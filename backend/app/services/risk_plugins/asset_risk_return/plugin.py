"""Risk against expected return: the whole and, in today's composition, one point per holding."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.risk.outputs import RiskReturnItem, RiskReturnOutput
from backend.app.schemas.risk.results import RiskWarning
from backend.app.schemas.risk.series import RiskFreeReference
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskMode, RiskOutputKind, RiskScopeKind
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.risk.analytic_helpers import (
    held_cash_weight,
    prepared_asset_returns,
    require_annualization_factor,
    require_primary_returns,
)
from backend.app.services.risk.base import (
    RiskAnalytic,
    RiskComputation,
    RiskUnavailableError,
)
from backend.app.services.risk.metrics import (
    annualized_expected_return,
    annualized_sharpe,
    annualized_sortino,
    annualized_volatility,
    capital_market_line_slope,
)
from backend.app.services.risk.registry import RiskAnalyticRegistry


class AssetRiskReturnParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_free_annual_rate: float = Field(
        0.0,
        gt=-1,
        json_schema_extra={
            "x-i18n-key": "chartSettings.params.riskFreeAnnualRate",
            "x-control-order": 1,
            "x-step": 0.001,
        },
    )
    target_annual_return: float = Field(
        0.0,
        gt=-1,
        json_schema_extra={
            "x-i18n-key": "risk.params.targetAnnualReturn",
            "x-control-order": 2,
            "x-step": 0.001,
        },
    )


@register_plugin(RiskAnalyticRegistry)
class AssetRiskReturnAnalytic(RiskAnalytic):
    """Per-asset volatility and expected return, plus the portfolio's own pair.

    WHY THIS IS A PLUGIN OF ITS OWN and not two more columns on ``risk_contribution``.
    The two analytics consume the same prepared series and even the same covariance
    diagonal, so merging them would have been cheaper by a few lines. But a
    contribution payload answers "who produces the risk", and a payload carrying
    expected returns answers "who is paying for it" — a different question, read by a
    different level of the panel. Naming one after the other is how a contract starts
    meaning whatever its newest field needed.

    TWO MODES (release 1.5, Trajectory). A point per holding speaks of today's composition, each on its own prices
    (the prepared asset series, on their calendar and annualized with their factor), so a portfolio has them in
    ``current_composition`` only. In ``historical`` it publishes the whole and nothing else, ``items`` empty: the
    portfolio it really held, on its own series (the TWRR, on its observation days) with that series' factor, so its
    volatility is ``historical_kpi``'s on the same request. No weight is read or made up for that answer; the fields
    about the composition (cash, what is left out) stay today's. ``method`` names the mode asked, ``return_basis``
    the series the pair was read on, and the metadata counts that series' observations.

    ⚠️ THE RETURN IS ARITHMETIC, AND THAT IS THE WHOLE GEOMETRY. See
    ``metrics.annualized_expected_return``: paired with the annualized volatility it
    makes the slope from the risk-free intercept the Sharpe ratio — exactly at a rate of 0, closely otherwise (the
    line takes the annual rate, the Sharpe the rate of each observation) — which
    is what licenses reading "above the line" as "better paid for the risk". It is the
    same convention the optimizer already uses, so an efficient frontier can one day be
    drawn on these axes without converting anything.

    ON ONE ASSET (scope ``asset``, RN-17) the asset is its own whole: one point, weight 1,
    on its own series, so the portfolio pair *is* the asset's pair — its annualized
    volatility and ``annualized_expected_return``. The Asset Detail's levels read it (L3,
    and RN-18's «how does it move?»); no second formula exists for one asset.
    """

    analytic_code = "asset_risk_return"
    # 1.1.0 — the reported numbers are unchanged; the payload additionally carries
    # `excluded_weight`, so a client can tell a zero excluded weight apart from a server
    # that predates the field.
    # 1.2.0 — every point also carries its Sharpe and Sortino, charged the rate and the target
    # the request gives (both 0 by default); the other numbers are unchanged.
    # 1.3.0 (F-6 of release 1.5) — the numbers are unchanged; the payload adds `held_cash_weight`, which the page derived.
    # 1.4.0 (F-6 of release 1.5) — the numbers are unchanged; the payload adds the portfolio's
    # `capital_market_line_slope`, the line the page drew through it.
    # 1.5.0 (F-6 of release 1.5) — the numbers are unchanged; each holding's point also carries the
    # `capital_market_line_slope` of the line through it, at the same rate.
    # 1.6.0 (release 1.5, Trajectory) — answers in historical mode too: on a portfolio the whole only, on its own
    # series. The current composition's numbers are unchanged.
    # 1.7.0 (release 1.5, Trajectory) — a portfolio's real history counts what moved its value after the last observation of the
    # period: the day it last moved is one too. Nothing changes where nothing moved.
    # 1.10.0 (release 1.5, short positions) — with a short open, the real history's cash weights count it: its sale brought
    # cash in, and it weighs below zero. Nothing changes without one.
    # 1.11.0 (release 1.5, Trajectory) — a day of a portfolio's real history on which nothing of a known value is above zero has an
    # unknown return, where it read as a loss of everything: the portfolio has no point for a period that holds one.
    algorithm_version = "1.11.0"
    name_i18n_key = "risk.analytics.assetRiskReturn.name"
    description_i18n_key = "risk.analytics.assetRiskReturn.description"
    output_kind = RiskOutputKind.RISK_RETURN
    # RN-17 (consultant, 17/11): the Asset Detail reads the same pair on one asset — its own risk and return, the
    # asset weighing 1, no new formula. The portfolio's numbers do not change, so no version bump.
    supported_scopes = (RiskScopeKind.ASSET, RiskScopeKind.PORTFOLIO)
    supported_modes = (RiskMode.CURRENT_COMPOSITION, RiskMode.HISTORICAL)
    params_model = AssetRiskReturnParams
    min_observations = RISK_MIN_OBSERVATIONS

    def compute(self, params, context):
        asset_ids = context.scope_asset_ids
        # A point per holding speaks of today's composition: a portfolio's historical answer is the whole only.
        if context.mode == RiskMode.HISTORICAL and context.scope_kind != RiskScopeKind.ASSET:
            asset_ids = ()
        # One asset is its own whole: weight 1, and the primary series is its own (the service prepares no weights for it).
        weights = {asset_ids[0]: 1.0} if context.scope_kind == RiskScopeKind.ASSET and asset_ids else context.weights
        if any(asset_id not in weights for asset_id in asset_ids):
            raise RiskUnavailableError(
                "Current target-currency weights are unavailable",
                code=RiskErrorCode.DATA_UNAVAILABLE,
            )
        _dates, primary_returns = require_primary_returns(context)
        annualization = require_annualization_factor(context)
        # The points are drawn on the prepared asset calendar, so they take its factor: on one asset in historical mode
        # the context's one is the primary series' own.
        asset_annualization = context.prepared_series.annualization_factor if context.prepared_series is not None else None

        items: list[RiskReturnItem] = []
        undefined_sharpe: list[int] = []
        undefined_sortino: list[int] = []
        for asset_id in asset_ids:
            _asset_dates, returns = prepared_asset_returns(context, asset_id)
            if len(returns) < 2:
                # Volatility needs two observations. Dropping the point is the honest
                # outcome: a zero would place the asset on the vertical axis as if it
                # were riskless, which is a measurement nobody made.
                continue
            # On the returns and the factor the point is drawn from, so the ratio and the point are
            # one measurement: a Sharpe from another request would sit on another calendar.
            sharpe = annualized_sharpe(returns, asset_annualization, annual_risk_free_rate=params.risk_free_annual_rate)
            sortino = annualized_sortino(returns, asset_annualization, annual_target_return=params.target_annual_return)
            if sharpe is None:
                undefined_sharpe.append(asset_id)
            if sortino is None:
                undefined_sortino.append(asset_id)
            volatility = annualized_volatility(returns, asset_annualization)
            expected_return = annualized_expected_return(returns, asset_annualization)
            items.append(
                RiskReturnItem(
                    asset_id=asset_id,
                    weight=weights[asset_id],
                    volatility=volatility,
                    expected_annual_return=expected_return,
                    sharpe=sharpe,
                    sortino=sortino,
                    capital_market_line_slope=capital_market_line_slope(expected_return, volatility, params.risk_free_annual_rate),
                )
            )

        # One warning per condition naming the holdings, as `asset_set_kpi` does: an undefined ratio
        # is None, never 0, and says why.
        warnings: list[RiskWarning] = []
        if undefined_sharpe:
            warnings.append(
                RiskWarning(
                    code="sharpe_undefined",
                    message_i18n_key="risk.warnings.sharpe_undefined_assets",
                    message="Sharpe is undefined for one or more assets because sample volatility is zero.",
                    details={"asset_ids": undefined_sharpe},
                )
            )
        if undefined_sortino:
            warnings.append(
                RiskWarning(
                    code="sortino_undefined",
                    message_i18n_key="risk.warnings.sortino_undefined_assets",
                    message="Sortino is undefined for one or more assets because downside deviation is zero.",
                    details={"asset_ids": undefined_sortino},
                )
            )

        portfolio_volatility = annualized_volatility(primary_returns, annualization)
        portfolio_return = annualized_expected_return(primary_returns, annualization)
        return RiskComputation(
            output=RiskReturnOutput(
                # Measured on the primary series rather than summed from the items: the
                # buy-and-hold series lets weights drift over the window, so a weighted
                # average of the parts lands about 1% away from the whole. Both are
                # right about their own question; only one of them is the portfolio.
                portfolio_volatility=portfolio_volatility,
                portfolio_expected_annual_return=portfolio_return,
                capital_market_line_slope=capital_market_line_slope(portfolio_return, portfolio_volatility, params.risk_free_annual_rate),
                cash_weight=context.cash_weight,
                excluded_weight=context.excluded_weight,
                held_cash_weight=held_cash_weight(context),
                items=items,
            ),
            method=f"asset_risk_return_{context.mode.value}",
            warnings=tuple(warnings),
            risk_free=RiskFreeReference(
                annual_rate=params.risk_free_annual_rate,
                source="analytic_param",
                currency=context.target_currency,
            ),
            annualization_factor=annualization,
            return_basis=context.primary_return_basis,
        )
