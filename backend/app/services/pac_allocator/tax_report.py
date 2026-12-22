"""The tax parts of a published plan (PN-C2 of release 1.5; contract §6.3 and §6.4 of project 67).

Like ``planner_report``, this module computes no economics: the baskets, their taxes and each sale's part are on the exact
evaluation (``evaluation.taxes``). It says which scope and basket each amount belongs to, where the money set aside is, and
splits what the sales gained, lost and owe among the types of their Assets. Empty for a plan that sells nothing.
"""

from __future__ import annotations

from collections import defaultdict

from backend.app.schemas.pac_allocator.request import RebalancerBrokerLossScopeInput, RebalancerDeclaredLossScopeInput
from backend.app.schemas.pac_allocator.rows import RebalancerAssetTypeTaxRow, RebalancerTaxBasketRow, RebalancerTaxReserveRow, RebalancerTaxScopeRow
from backend.app.services.pac_allocator import planner_report as report
from backend.app.services.pac_allocator.models import ExactAsset, ExactEvaluation, ExactOrderEvaluation, ExactPlannerScenario, ExactTaxScopeEvaluation
from backend.app.services.pac_allocator.numeric import ExactRatio

__all__ = ["OFFSET_ACROSS_CURRENCIES_KEY", "build_tax_parts", "sale_explanation_keys", "sales_in_publication_order"]

_ZERO = ExactRatio(0)
_ONE = ExactRatio(1)

# The note K1: a Broker that withholds offset a loss against gains credited in several currencies. Which of them paid less is
# the plan's choice; the Broker follows its own order, and the tax it takes from each currency may differ.
OFFSET_ACROSS_CURRENCIES_KEY = "portfolio_rebalancer.tax_offset_across_currencies"


def _sales(evaluation: ExactEvaluation) -> list[ExactOrderEvaluation]:
    return [order for order in evaluation.orders if order.side == "sell"]


def sales_in_publication_order(evaluation: ExactEvaluation) -> tuple[ExactOrderEvaluation, ...]:
    """The orders of a plan as the report lists them: the purchases where they were, and the sales first by Broker, each
    Broker's losses before its gains. A Broker that withholds offsets only a loss it already knows."""
    sales = sorted(_sales(evaluation), key=lambda order: (order.broker_id, order.realized_gain >= _ZERO, order.route_id))
    return (*sales, *(order for order in evaluation.orders if order.side != "sell")) if sales else evaluation.orders


def sale_explanation_keys(scenario: ExactPlannerScenario, evaluation: ExactEvaluation, order: ExactOrderEvaluation) -> list[str]:
    """The note K1 on the sales it is about: a gain in a basket of a Broker that withholds, where a loss was used and the gains
    came in several currencies (decision U10 of project 67)."""
    if order.withholding_kind != "broker_withheld" or order.realized_gain <= _ZERO:
        return []
    (basket_id,) = [item.gain_basket_id for item in scenario.sell_context.asset_tax if item.asset_id == order.asset_id]
    offset = any(scope.broker_id == order.broker_id and basket.basket_id == basket_id and basket.offsets_across_currencies for scope in evaluation.tax_scopes for basket in scope.baskets)
    return [OFFSET_ACROSS_CURRENCIES_KEY] if offset else []


def _wire_scope(scope: ExactTaxScopeEvaluation) -> RebalancerBrokerLossScopeInput | RebalancerDeclaredLossScopeInput:
    return RebalancerDeclaredLossScopeInput(kind="declared") if scope.broker_id is None else RebalancerBrokerLossScopeInput(kind="broker", broker_id=scope.broker_id)


def _scopes_with_a_sale(scenario: ExactPlannerScenario, evaluation: ExactEvaluation) -> list[ExactTaxScopeEvaluation]:
    """The scopes a sale of the plan falls in: the Brokers that withhold, then the declared income. One where no sale can owe
    anything has no account of its own on the evaluation: it is empty."""
    withholding = {row.broker_id for row in scenario.sell_context.broker_tax if row.tax_regime == "administered"}
    known = {scope.broker_id: scope for scope in evaluation.tax_scopes}
    sold = {order.broker_id if order.broker_id in withholding else None for order in _sales(evaluation)}
    return [known.get(broker_id) or ExactTaxScopeEvaluation(broker_id=broker_id, baskets=(), loose_gains=_ZERO, loose_tax=_ZERO) for broker_id in sorted(sold, key=lambda item: (item is None, item or ""))]


def _basket_rows(scenario: ExactPlannerScenario, scopes: list[ExactTaxScopeEvaluation]) -> list[RebalancerTaxBasketRow]:
    """Scope by scope, one row per basket something is in (gains, losses or losses of earlier years), then one for the gains no
    basket takes. A loss outside every basket has no row: it offsets nothing and is left to no later year; its sale shows it."""
    currency = scenario.valuation_currency
    nothing = report._money(_ZERO, currency)
    rows = []
    for scope in scopes:
        rows += [
            RebalancerTaxBasketRow(
                scope=_wire_scope(scope),
                basket_id=basket.basket_id,
                weighted_gains=report._money(basket.result.gains, currency),
                weighted_losses=report._money(basket.result.losses, currency),
                carried_losses_used=report._money(basket.result.carried_used, currency),
                taxable=report._money(basket.result.taxable, currency),
                tax=report._money(basket.result.tax, currency),
                loss_left=report._money(basket.result.loss_left, currency),
            )
            for basket in scope.baskets
            if basket.result.gains + basket.result.losses + basket.result.loss_left > _ZERO
        ]
        if scope.loose_gains > _ZERO:
            gains = report._money(scope.loose_gains, currency)
            rows.append(RebalancerTaxBasketRow(scope=_wire_scope(scope), basket_id=None, weighted_gains=gains, weighted_losses=nothing, carried_losses_used=nothing, taxable=gains, tax=report._money(scope.loose_tax, currency), loss_left=nothing))
    return rows


def _reserve_rows(evaluation: ExactEvaluation) -> list[RebalancerTaxReserveRow]:
    return [RebalancerTaxReserveRow(broker_id=row.broker_id, amount=report._positive_money(row.self_reserved_tax, row.currency)) for row in evaluation.ledgers if row.self_reserved_tax > _ZERO]


def _types_of(asset: ExactAsset) -> list[tuple[str | None, ExactRatio]]:
    """The parts of an Asset by type; what its composition leaves out goes with the Assets without a type."""
    parts: list[tuple[str | None, ExactRatio]] = [(item.category, item.weight) for item in asset.exposures if item.dimension == "asset_type" and item.weight > _ZERO]
    left = _ONE - sum((weight for _category, weight in parts), _ZERO)
    return [*parts, (None, left)] if left > _ZERO else parts


def _asset_type_rows(scenario: ExactPlannerScenario, evaluation: ExactEvaluation) -> list[RebalancerAssetTypeTaxRow]:
    """What the sales gained, lost and owe the State, by type of Asset (decision U12 of project 67): each sale's amounts split
    by the composition of its Asset. The tax of a basket is already split among its gains by what each weighed. The foreign
    withholding is not here: it is not the State's tax."""
    assets = {asset.asset_id: asset for asset in scenario.assets}
    gains: dict[str | None, ExactRatio] = defaultdict(lambda: _ZERO)
    losses: dict[str | None, ExactRatio] = defaultdict(lambda: _ZERO)
    taxes: dict[str | None, ExactRatio] = defaultdict(lambda: _ZERO)
    types: set[str | None] = set()
    for order in _sales(evaluation):
        for category, weight in _types_of(assets[order.asset_id]):
            types.add(category)
            gains[category] += weight * max(order.realized_gain, _ZERO)
            losses[category] += weight * max(-order.realized_gain, _ZERO)
            taxes[category] += weight * order.exact_tax
    currency = scenario.valuation_currency
    return [RebalancerAssetTypeTaxRow(asset_class=category, realized_gain=report._money(gains[category], currency), realized_loss=report._money(losses[category], currency), tax=report._money(taxes[category], currency)) for category in sorted(types, key=lambda item: (item is None, item or ""))]


def build_tax_parts(scenario: ExactPlannerScenario, evaluation: ExactEvaluation) -> dict[str, list]:
    """The four tax sections of a solution."""
    if not _sales(evaluation):
        return {"tax_basket_rows": [], "tax_scope_rows": [], "tax_reserves": [], "asset_type_tax_rows": []}
    scopes = _scopes_with_a_sale(scenario, evaluation)
    return {
        "tax_basket_rows": _basket_rows(scenario, scopes),
        "tax_scope_rows": [RebalancerTaxScopeRow(scope=_wire_scope(scope), nets_across_currencies=any(basket.offsets_across_currencies for basket in scope.baskets)) for scope in scopes],
        "tax_reserves": _reserve_rows(evaluation),
        "asset_type_tax_rows": _asset_type_rows(scenario, evaluation),
    }
