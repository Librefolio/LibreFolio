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

Red before the change: the fields do not exist (AttributeError), and the versions are the old ones.

Pure: the analytics run on an in-memory context; no database, no server, no network.
"""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from backend.app.schemas.risk.vocabulary import RiskMode
from backend.app.services.risk import acquired
from backend.app.services.risk_plugins.asset_risk_return.plugin import AssetRiskReturnAnalytic, AssetRiskReturnParams
from backend.app.services.risk_plugins.risk_contribution.plugin import RiskContributionAnalytic, RiskContributionParams
from backend.test_scripts.test_services.test_risk_analytics import _contribution_returns, _risk_return_context, make_context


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


def test_the_versions_move_with_the_payload():
    """A cached result without the new fields is not served again: results and worker caches key on the version."""
    assert RiskContributionAnalytic.algorithm_version == "1.5.0"
    assert AssetRiskReturnAnalytic.algorithm_version == "1.3.0"
