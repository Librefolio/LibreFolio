"""
F-6 (lane K8 of release 1.5): the figures the risk pages derived in the browser, published by the analytics.

The risk pages wait for the backend's result anyway: nothing the user types moves these numbers while they type, so they
belong to the backend (DEC-4 of release 1.5). Each figure is the browser's formula on the same published fields, so the
page shows the same number.

Part 1 — ``risk_contribution`` (L2) and ``asset_risk_return`` (L3):

* ``RiskContributionItem.divergence`` = ``percentage_contribution − weight``: how much more of the risk a holding
  produces than its share of the money (``levelHelpers.ts`` ``buildDivergenceRows``); None when the contribution is
  unknown;
* ``held_cash_weight`` on both outputs = ``cash_weight − excluded_weight``: what the zero-return residual holds besides
  the holdings left without a series, cash and value in transit; below ``1e-9`` (float noise, and a negative true cash)
  it is 0 (``levelHelpers.ts`` ``uncoveredWeight``).

Part 2 — the concentration of ``risk_contribution`` (L2), the two numbers the card's caption illustrates the
diversification ratio with (``levelHelpers.ts`` ``diversificationReading``):

* ``volatility_reduction`` = ``1 − 1 / diversification_ratio``: how far the portfolio's volatility stands below the
  weighted mean of its holdings' (a ratio of 1.25: 20 % below); 0 at a ratio of 1 or below; None without a ratio;
* ``diversification_ceiling`` = ``√N``, N the positions measured (the items with a known contribution, the rows the
  page shows): the most the ratio can reach with them; None below two.

Part 3 — ``stress`` (L4, the scenarios):

* ``RiskStressConfiguredBucketImpact.weight`` = Σ wᵢ·eᵢ_b: each holding's weight times the part of it the bucket's shock
  applied to, summed (``scenarioHelpers.ts`` ``bucketShares``, the Weight column of the tornado); None on a scope
  without weights (an asset or an asset set); 0 for a bucket nobody holds;
* on a replay with nothing left, the error's ``details["excluded_weight_total"]``: the sum of the weights it lists, as
  the audit's ``excluded_weight_total`` when the replay runs (``replayExclusions``); None when it lists none.

Part 4a — ``simulation`` (L4): the drift's own uncertainty applied to the cone's median (``driftUncertainty.ts``):

* ``drift_uncertainty_low`` = (1 + p50) / factor − 1 and ``drift_uncertainty_high`` = (1 + p50) × factor − 1, on the
  terminal band point;
* ``drift_uncertainty_exceeds_band``: whether the factor alone spans more than the band, factor > (1 + p95) / (1 + p05);
* all three None without a factor.

Part 4b — the Capital Market Line (L3 and the asset-set lab, ``scatterChartHelpers.ts`` ``capitalMarketLine``): the
line from ``(0, rf)`` through its anchor, slope ``(expected return − rf) / volatility``, published on each output an
anchor can come from as ``capital_market_line_slope``, charged the result's own ``risk_free_annual_rate`` (the rate its
``metadata.risk_free`` echoes, so the intercept comes from the same result); None at a volatility ≤ 0. It is not the
published Sharpe, which charges the rate per observation and crosses the axis at ``f × expm1(log1p(rf) / f)``.

Red before the change: the fields do not exist (AttributeError), and the versions are the old ones.

Pure: the analytics run on an in-memory context; no database, no server, no network.
"""

from __future__ import annotations

import math
from dataclasses import replace
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from backend.app.schemas.risk.outputs import RiskSimulationOutput
from backend.app.schemas.risk.scenarios import RiskScenarioDimension
from backend.app.schemas.risk.series import RiskFreeReference
from backend.app.schemas.risk.vocabulary import RiskHistoricalReplayExclusionReason as Reason
from backend.app.schemas.risk.vocabulary import RiskMode, RiskScopeKind, RiskStressMethod
from backend.app.services.risk import acquired, metrics
from backend.app.services.risk.base import RiskAssetClassification, RiskUnavailableError
from backend.app.services.risk.metrics import annualized_sharpe
from backend.app.services.risk.quant import estimation
from backend.app.services.risk_plugins.asset_risk_return.plugin import AssetRiskReturnAnalytic, AssetRiskReturnParams
from backend.app.services.risk_plugins.asset_set_comparison.plugin import AssetSetComparisonAnalytic, AssetSetComparisonParams
from backend.app.services.risk_plugins.asset_set_risk_return.plugin import AssetSetRiskReturnAnalytic, AssetSetRiskReturnParams
from backend.app.services.risk_plugins.comparison.plugin import ComparisonAnalytic
from backend.app.services.risk_plugins.risk_contribution.plugin import RiskContributionAnalytic, RiskContributionParams
from backend.app.services.risk_plugins.simulation import plugin as simulation_plugin
from backend.app.services.risk_plugins.stress.plugin import StressAnalytic, StressParams
from backend.test_scripts.test_services.test_risk_analytics import (
    NOTHING_LEFT_REASONS,
    NOTHING_LEFT_WEIGHTS,
    _contribution_returns,
    _risk_return_context,
    compare_holdings,
    holdings_context,
    make_context,
    replay,
    replay_context,
)
from backend.test_scripts.test_services.test_risk_asset_set import CHOPPY, CHOPPY_ASSET_ID, REFERENCE, REFERENCE_ASSET_ID, STEADY, STEADY_ASSET_ID, asset_set_context


def _contribution(**changes):
    context = replace(make_context(_contribution_returns(), mode=RiskMode.CURRENT_COMPOSITION), **changes)
    return RiskContributionAnalytic().compute(RiskContributionParams(), context).output


class TestRiskContributionDivergence:
    def test_each_item_carries_its_divergence(self):
        """The browser's ``contribution − weight``, on the same two published fields, exactly."""
        output = _contribution()
        assert output.items, "precondition: the fixture has holdings"
        for item in output.items:
            assert item.percentage_contribution is not None, "precondition: a known contribution"
            assert item.divergence == item.percentage_contribution - item.weight

    def test_the_divergences_sum_to_the_cash_share(self):
        """The contributions sum to 1, the weights to 1 − cash: the divergences sum to the cash weight."""
        output = _contribution()
        assert math.fsum(item.divergence for item in output.items) == pytest.approx(output.cash_weight, abs=1e-12)

    def test_it_is_on_the_wire(self):
        """Unlike the marginal and component contributions, the divergence is sent to the client."""
        dumped = _contribution().model_dump(mode="json")
        assert all("divergence" in item for item in dumped["items"])


class TestHeldCashWeight:
    @pytest.mark.parametrize(
        ("cash_weight", "excluded_weight", "held"),
        [
            (0.25, 0.0, 0.25),  # all cash
            (0.25, 0.1, 0.15),  # an unpriced holding inside the residual
            (0.1, 0.1 + 1e-12, 0.0),  # float noise either side of zero
            (0.1, 0.1 - 1e-12, 0.0),
            (0.0, 0.2, 0.0),  # a negative true cash (weights above 1): never a negative cash
        ],
    )
    def test_contribution(self, cash_weight, excluded_weight, held):
        output = _contribution(cash_weight=cash_weight, excluded_weight=excluded_weight)
        assert output.held_cash_weight == pytest.approx(held, abs=1e-15)
        assert (output.cash_weight, output.excluded_weight) == (cash_weight, excluded_weight), "the published two stay as published"

    def test_risk_return(self):
        context = replace(_risk_return_context(), cash_weight=0.25, excluded_weight=0.05)
        output = AssetRiskReturnAnalytic().compute(AssetRiskReturnParams(), context).output
        assert output.held_cash_weight == pytest.approx(0.2, abs=1e-15)


class TestConcentrationReading:
    def test_the_reduction_is_one_less_the_inverse_of_the_ratio(self):
        output = _contribution()
        assert output.diversification_ratio is not None and output.diversification_ratio > 1, "precondition: a ratio above 1"
        assert output.volatility_reduction == 1 - 1 / output.diversification_ratio

    @pytest.mark.parametrize(("ratio", "reduction"), [(None, None), (0.9, 0.0), (1.0, 0.0), (1.25, 0.2), (2.0, 0.5)])
    def test_the_reduction_rule(self, ratio, reduction):
        """No ratio, no reduction; at 1 or below (no benefit, and below 1 a fault), 0."""
        assert acquired.diversification_volatility_reduction(ratio) == (None if reduction is None else pytest.approx(reduction, abs=1e-15))

    def test_the_ceiling_is_the_root_of_the_positions_measured(self):
        output = _contribution()
        measured = sum(1 for item in output.items if item.percentage_contribution is not None)
        assert measured == 2, "precondition: two holdings measured"
        assert output.diversification_ceiling == math.sqrt(2)

    @pytest.mark.parametrize(("positions", "ceiling"), [(0, None), (1, None), (2, math.sqrt(2)), (9, 3.0)])
    def test_the_ceiling_rule(self, positions, ceiling):
        """One position has nowhere to go: no ceiling below two."""
        assert acquired.diversification_ratio_ceiling(positions) == ceiling


def _shock(scope_kind: RiskScopeKind, classifications: dict, bucket_shocks: dict, dimension=RiskScenarioDimension.ASSET_CLASS):
    context = make_context({asset_id: [0.0] * 20 for asset_id in classifications}, scope_kind=scope_kind, mode=RiskMode.CURRENT_COMPOSITION, scope_asset_ids=tuple(classifications), asset_classifications=classifications)
    output = StressAnalytic().compute(StressParams(method=RiskStressMethod.HYPOTHETICAL, dimension=dimension, bucket_shocks=bucket_shocks), context).output
    return context, output


class TestBucketWeight:
    def test_a_portfolio_bucket_weighs_its_holdings_times_their_exposure(self):
        """Σ wᵢ·eᵢ_b over the impacts, the browser's loop on the same published fields; a bucket nobody holds weighs 0."""
        sectors = {
            1: RiskAssetClassification(asset_class="ETF", sector_exposures={"Technology": 0.6, "Financials": 0.4}),
            2: RiskAssetClassification(asset_class="ETF", sector_exposures={"Technology": 0.25, "Energy": 0.75}),
        }
        context, output = _shock(RiskScopeKind.PORTFOLIO, sectors, {"Technology": -0.2, "Energy": -0.1, "Utilities": 0.05, "Other": 0.0}, RiskScenarioDimension.SECTOR)
        assert context.weights == {1: 0.5, 2: 0.25}, "precondition: the fixture's weights"
        by_bucket = {item.bucket_id: item.weight for item in output.configured_buckets}
        expected = dict.fromkeys(by_bucket, 0.0)
        for impact in output.impacts:
            for audit in impact.bucket_audit:
                if audit.applied_bucket_id is not None:
                    expected[audit.applied_bucket_id] += impact.weight * audit.exposure
        assert by_bucket == pytest.approx(expected, abs=1e-15)
        assert by_bucket == pytest.approx({"Energy": 0.1875, "Other": 0.2, "Technology": 0.3625, "Utilities": 0.0}, abs=1e-15)
        assert by_bucket["Utilities"] == 0.0, "a bucket nobody holds weighs exactly 0: the page drops its row"

    @pytest.mark.parametrize("scope_kind", [RiskScopeKind.ASSET_SET, RiskScopeKind.ASSET])
    def test_a_scope_without_weights_gives_no_bucket_weight(self, scope_kind):
        classes = {1: RiskAssetClassification(asset_class="STOCK")}
        _, output = _shock(scope_kind, classes, {"STOCK": -0.2})
        assert [item.weight for item in output.configured_buckets] == [None]

    def test_the_bucket_weight_is_on_the_wire(self):
        _, output = _shock(RiskScopeKind.PORTFOLIO, {1: RiskAssetClassification(asset_class="STOCK")}, {"STOCK": -0.2})
        assert "weight" in output.model_dump(mode="json")["configured_buckets"][0]


class TestNothingLeftExcludedWeight:
    @pytest.mark.parametrize(("scope_kind", "total"), [(RiskScopeKind.PORTFOLIO, sum(NOTHING_LEFT_WEIGHTS[asset_id] for asset_id in sorted(NOTHING_LEFT_WEIGHTS))), (RiskScopeKind.ASSET_SET, None)])
    def test_the_error_sums_the_weights_it_lists(self, scope_kind, total):
        """The browser's sum of the listed weights, in the listed order; None on a scope without weights."""
        context = replay_context(
            {1: [0.1] + [0.0] * 19},
            scope_kind=scope_kind,
            scope_asset_ids=tuple(NOTHING_LEFT_REASONS),
            weights=NOTHING_LEFT_WEIGHTS,
            cash_weight=0.06,
            manual=(7,),
            auto={asset_id: reason for asset_id, reason in NOTHING_LEFT_REASONS.items() if reason != Reason.MANUAL_EXCLUSION},
        )
        with pytest.raises(RiskUnavailableError) as exc_info:
            replay(context, excluded_assets=[7])
        details = exc_info.value.details
        listed = [item["weight"] for item in details["excluded_assets"] if item["weight"] is not None]
        assert details["excluded_weight_total"] == (sum(listed) if listed else None)
        assert details["excluded_weight_total"] == total


def _simulation_payload() -> dict:
    """The smallest simulation output the schema accepts: a two-day block bootstrap."""
    return {
        "process": "block_bootstrap",
        "sampling_method": "mc",
        "horizon_days": 1,
        "path_count": 1024,
        "block_length_days": 1,
        "drift_estimator": "empirical_resampled",
        "covariance_estimator": "not_estimated_joint_resampling",
        "aggregation_policy": "current_buy_and_hold",
        "percentile_bands": [{"day": 0, "p05": 0.0, "p50": 0.0, "p95": 0.0}, {"day": 1, "p05": -0.2, "p50": 0.1, "p95": 0.6}],
        "terminal_mean_return": 0.1,
        "terminal_volatility": 0.2,
        "probability_of_loss": 0.3,
    }


class TestDriftUncertaintyInterval:
    def test_the_interval_is_the_median_divided_and_multiplied_by_the_factor(self):
        low, high, exceeds = estimation.drift_uncertainty_interval(1.25, p05=-0.2, p50=0.0, p95=0.6)
        assert (low, high) == (1.0 / 1.25 - 1, 1.0 * 1.25 - 1)
        assert exceeds is False, "1.25 < 1.6 / 0.8 = 2: the band is wider"

    def test_a_huge_factor_takes_the_low_end_to_minus_one_and_the_output_holds_it(self):
        """(1 + p50) / 1e20 − 1 rounds to exactly −1: the page reads −100 %, the schema must not refuse the simulation."""
        low, _, exceeds = estimation.drift_uncertainty_interval(1e20, p05=-0.2, p50=0.1, p95=0.6)
        assert (low, exceeds) == (-1.0, True)
        output = RiskSimulationOutput.model_validate({**_simulation_payload(), "drift_uncertainty_factor": 1e20, "drift_uncertainty_observations": 5, "drift_uncertainty_low": low})
        assert output.drift_uncertainty_low == -1.0

    def test_the_interval_needs_its_factor(self):
        with pytest.raises(ValidationError, match="without its factor"):
            RiskSimulationOutput.model_validate({**_simulation_payload(), "drift_uncertainty_exceeds_band": False})

    @pytest.mark.parametrize(("factor", "exceeds"), [(1.0, False), (1.99, False), (2.0, False), (2.01, True)])
    def test_the_factor_exceeds_the_band_only_above_its_span(self, factor, exceeds):
        """Strictly above (1 + p95) / (1 + p05): the browser's comparison, no threshold of its own."""
        assert estimation.drift_uncertainty_interval(factor, p05=-0.2, p50=0.1, p95=0.6)[2] is exceeds

    @pytest.mark.asyncio
    @pytest.mark.parametrize("factor", [1.3, None])
    async def test_the_simulation_publishes_the_interval_on_its_terminal_point(self, monkeypatch, factor):
        """The plugin applies the interval to the last band point; without a factor, nothing."""
        bands = ([0.0, -0.1, -0.2], [0.0, 0.05, 0.1], [0.0, 0.2, 0.4])

        async def fake_run(request, *, algorithm_version):
            result = SimpleNamespace(percentile_paths=bands, block_length_days=1, regime_declared_days=None, regime_applied_days=None, terminal_mean_return=0.1, terminal_volatility=0.2, probability_of_loss=0.3)
            return result, False, None

        monkeypatch.setattr(simulation_plugin, "run_simulation", fake_run)
        monkeypatch.setattr(simulation_plugin.SimulationAnalytic, "_drift_uncertainty", staticmethod(lambda *args: (factor, 19) if factor else None))
        context = make_context({1: [0.01, -0.005] * 10}, scope_kind=RiskScopeKind.ASSET, scope_asset_ids=(1,), mode=RiskMode.CURRENT_COMPOSITION)
        params = simulation_plugin.SimulationParams(horizon_days=2, path_count=1024, block_length_days=1)
        output = (await simulation_plugin.SimulationAnalytic().execute(params, context)).output
        if factor is None:
            assert (output.drift_uncertainty_low, output.drift_uncertainty_high, output.drift_uncertainty_exceeds_band) == (None, None, None)
            return
        assert (output.drift_uncertainty_low, output.drift_uncertainty_high) == (1.1 / 1.3 - 1, 1.1 * 1.3 - 1)
        assert output.drift_uncertainty_exceeds_band is False, "1.3 < 1.4 / 0.8 = 1.75"
        assert {"drift_uncertainty_low", "drift_uncertainty_high", "drift_uncertainty_exceeds_band"} <= set(output.model_dump(mode="json"))


class TestCapitalMarketLineSlope:
    @pytest.mark.parametrize(
        ("expected", "volatility", "rate", "slope"),
        [(0.08, 0.2, 0.03, (0.08 - 0.03) / 0.2), (0.02, 0.1, 0.03, (0.02 - 0.03) / 0.1), (0.08, 0.2, 0.0, 0.08 / 0.2), (0.08, 0.0, 0.03, None), (0.08, -0.0, 0.0, None)],
    )
    def test_the_rule(self, expected, volatility, rate, slope):
        """The browser's ``(annualReturn − rf) / volatility``; no line through a point without risk (strictly > 0)."""
        assert metrics.capital_market_line_slope(expected, volatility, rate) == slope

    def test_the_portfolio_point_carries_the_slope_of_the_line_through_it(self):
        """Charged its own rate: the line from (0, rf) passes through the portfolio's dot. Not the Sharpe ratio."""
        rate = 0.03
        result = AssetRiskReturnAnalytic().compute(AssetRiskReturnParams(risk_free_annual_rate=rate), _risk_return_context())
        output = result.output
        assert result.risk_free.annual_rate == rate, "precondition: the result echoes the rate it was charged"
        assert output.portfolio_volatility > 0, "precondition: a portfolio with risk"
        assert output.capital_market_line_slope == (output.portfolio_expected_annual_return - rate) / output.portfolio_volatility
        assert rate + output.capital_market_line_slope * output.portfolio_volatility == pytest.approx(output.portfolio_expected_annual_return, abs=1e-15)
        sharpe = annualized_sharpe(_risk_return_context().primary_returns, result.annualization_factor, annual_risk_free_rate=rate)
        assert output.capital_market_line_slope != pytest.approx(sharpe, abs=1e-12), "the Sharpe line crosses the axis elsewhere"
        assert "capital_market_line_slope" in output.model_dump(mode="json")

    def test_each_holding_point_carries_the_slope_of_the_line_through_it(self):
        """A held benchmark's dot in L3 is one of these items: its line, at the result's own rate, passes through it."""
        rate = 0.03
        result = AssetRiskReturnAnalytic().compute(AssetRiskReturnParams(risk_free_annual_rate=rate), _risk_return_context())
        items = result.output.items
        assert result.risk_free.annual_rate == rate, "precondition: the result echoes the rate it was charged"
        assert items and all(item.volatility > 0 for item in items), "precondition: holdings with risk"
        for item in items:
            assert item.capital_market_line_slope == (item.expected_annual_return - rate) / item.volatility
            assert rate + item.capital_market_line_slope * item.volatility == pytest.approx(item.expected_annual_return, abs=1e-15)
            assert item.capital_market_line_slope != pytest.approx(item.sharpe, abs=1e-12), "not the Sharpe ratio"
        assert all("capital_market_line_slope" in item for item in result.output.model_dump(mode="json")["items"])

    def test_the_benchmark_of_l3_carries_the_slope_of_the_line_through_it(self):
        """``comparison``: the line from (0, rf) at its own rate passes through the reference's dot."""
        rate = 0.03
        result = compare_holdings(holdings_context(), risk_free_annual_rate=rate, target_annual_return=0.05)
        output = result.output
        assert result.risk_free.annual_rate == rate, "precondition: the result echoes the rate it was charged"
        assert output.comparison_volatility > 0, "precondition: a reference with risk"
        assert output.capital_market_line_slope == (output.comparison_expected_annual_return - rate) / output.comparison_volatility
        assert rate + output.capital_market_line_slope * output.comparison_volatility == pytest.approx(output.comparison_expected_annual_return, abs=1e-15)
        assert output.capital_market_line_slope != pytest.approx(output.comparison_sharpe, abs=1e-12), "not the Sharpe ratio"
        assert "capital_market_line_slope" in output.model_dump(mode="json")

    def test_the_benchmark_of_the_lab_carries_the_slope_of_the_line_through_it(self):
        """``asset_set_comparison``: the reference beside a selection, the line at its own rate through its dot."""
        rate = 0.03
        context = asset_set_context({CHOPPY_ASSET_ID: CHOPPY, STEADY_ASSET_ID: STEADY, REFERENCE_ASSET_ID: REFERENCE}, scope_asset_ids=(CHOPPY_ASSET_ID, STEADY_ASSET_ID))
        result = AssetSetComparisonAnalytic().compute(AssetSetComparisonParams(comparison_asset_id=REFERENCE_ASSET_ID, risk_free_annual_rate=rate), context)
        output = result.output
        assert result.risk_free.annual_rate == rate, "precondition: the result echoes the rate it was charged"
        assert output.comparison_volatility > 0, "precondition: a reference with risk"
        assert output.capital_market_line_slope == (output.comparison_expected_annual_return - rate) / output.comparison_volatility
        assert rate + output.capital_market_line_slope * output.comparison_volatility == pytest.approx(output.comparison_expected_annual_return, abs=1e-15)
        assert output.capital_market_line_slope != pytest.approx(output.comparison_sharpe, abs=1e-12), "not the Sharpe ratio"
        assert "capital_market_line_slope" in output.model_dump(mode="json")

    @pytest.mark.parametrize("rate", [0.03, None])
    def test_each_point_of_the_lab_carries_the_slope_of_the_line_through_it(self, rate):
        """``asset_set_risk_return``: a selected benchmark's dot is one of these items, so each carries its line, charged
        the rate the result now takes and echoes; without one, 0, the rate the page fell back to."""
        context = asset_set_context({CHOPPY_ASSET_ID: CHOPPY, STEADY_ASSET_ID: STEADY, REFERENCE_ASSET_ID: REFERENCE}, scope_asset_ids=(CHOPPY_ASSET_ID, STEADY_ASSET_ID, REFERENCE_ASSET_ID))
        params = AssetSetRiskReturnParams() if rate is None else AssetSetRiskReturnAnalytic.validate_params({"risk_free_annual_rate": rate})
        result = AssetSetRiskReturnAnalytic().compute(params, context)
        charged = 0.0 if rate is None else rate
        assert result.risk_free == RiskFreeReference(annual_rate=charged, source="analytic_param", currency=context.target_currency)
        assert {item.asset_id for item in result.output.items} == {CHOPPY_ASSET_ID, STEADY_ASSET_ID, REFERENCE_ASSET_ID}
        for item in result.output.items:
            assert item.volatility > 0, "precondition: every point has risk"
            assert item.capital_market_line_slope == (item.expected_annual_return - charged) / item.volatility
            assert charged + item.capital_market_line_slope * item.volatility == pytest.approx(item.expected_annual_return, abs=1e-15)
        assert all("capital_market_line_slope" in item for item in result.output.model_dump(mode="json")["items"])

    def test_the_lab_takes_the_rate_alone(self):
        """One parameter: the target return is not this analytic's (no Sortino here), so it is refused, not ignored."""
        with pytest.raises(ValidationError):
            AssetSetRiskReturnAnalytic.validate_params({"risk_free_annual_rate": 0.03, "target_annual_return": 0.05})


def test_the_versions_move_with_the_payload():
    """A cached result without the new fields is not served again: results and worker caches key on the version."""
    assert AssetRiskReturnAnalytic.algorithm_version == "1.10.0"
    assert ComparisonAnalytic.algorithm_version == "1.10.0"
    assert AssetSetComparisonAnalytic.algorithm_version == "1.3.0"
    assert AssetSetRiskReturnAnalytic.algorithm_version == "1.1.0"
    assert simulation_plugin.SimulationAnalytic.algorithm_version == "5.1.0-bootstrap-quantlib-1.43"
    assert StressAnalytic.algorithm_version == "3.1.0"
    assert RiskContributionAnalytic.algorithm_version == "1.5.0"
