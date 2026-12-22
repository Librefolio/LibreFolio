"""Decision-independent scenario facts for the constraint builders: the floating-point projection of the exact scenario
(``ScenarioFacts``), the FX and price lookups over it, and the variable container every builder shares.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from backend.app.services.financial_math.fx_rates import oriented_rate
from backend.app.services.financial_math.valuation import price_per_unit
from backend.app.services.pac_allocator.evaluation.bounds import current_value_by_asset
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id, fx_pair_key
from backend.app.services.pac_allocator.evaluation.reachability import FxDecisionSpec, fx_decision_specs
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index
from backend.app.services.pac_allocator.evaluation.tax_lines import TaxLines, tax_lines
from backend.app.services.pac_allocator.models import ExactFeeSchedule, ExactOrderCapability, ExactOrderRoute, ExactPlannerScenario
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.posting_reserve import shared_tax_steps

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Expr, Variable

    from backend.app.services.pac_allocator.constraints.pool import PoolVariables

    LinearTerm = float | Expr


def as_float(value: ExactRatio) -> float:
    """Project one exact rational to a float for the floating SCIP model.

    Only ever used to *search*; every candidate the solver proposes is
    replayed through ``evaluate_exact_candidate`` (pure ``ExactRatio``) before
    it is trusted, so this projection cannot leak into a reported number.
    """
    return value.numerator / value.denominator


@dataclass(frozen=True, slots=True)
class ScenarioFacts:
    """Pure, decision-independent scenario facts, projected to floats from public
    ``ExactPlannerScenario`` fields (Step3 §16.9). One exception, on purpose
    (A2, project 67): ``fx_decisions`` is the evaluator's own list,
    ``evaluation.reachability.fx_decision_specs``, so the model and the replay can
    never disagree on which FX decisions exist or how they are keyed. Building it
    builds the evaluator's ``ScenarioIndex``, which validates the scenario: the
    facts of a scenario the evaluator would refuse are refused too.
    """

    valuation_currency: str
    currency_quantum: dict[str, float]
    fx_rate_by_pair: dict[str, float]
    fx_spread_rate: float
    assets_by_id: dict[str, str]  # asset_id -> quote currency (all this module needs of an Asset)
    mid_native_by_asset: dict[str, float]
    capability_by_key: dict[tuple[str, str], ExactOrderCapability]
    fee_by_key: dict[tuple[str, str], ExactFeeSchedule]
    fx_decisions: tuple[FxDecisionSpec, ...]  # the evaluator's one list (``reachability.fx_decision_specs``), never re-derived here
    # What each held Asset is worth today, V⁰ (B2 of project 67): empty in the PAC, which holds nothing.
    current_value_by_asset: dict[str, float] = field(default_factory=dict)
    # Who may owe which tax and which cell pays it (PN-C2), exact: the evaluator's own structure, as ``fx_decisions`` is.
    tax_lines: TaxLines = TaxLines()
    # What the shares of a tax can miss it by at least (``posting_reserve.shared_tax_steps``).
    shared_tax_steps: dict[str, ExactRatio] = field(default_factory=dict)


def fx_rate(facts: ScenarioFacts, source_currency: str, destination_currency: str) -> float:
    """Return units of ``destination_currency`` per unit of ``source_currency``.

    Mirrors ``evaluation.scenario.fx_rate`` (same direct-pair lookup over the same alphabetically-ordered pair keys)
    but is re-derived here from the public ``ScenarioFacts.fx_rate_by_pair``, which holds rates as floats. The orientation of the stored rate is the house's ``oriented_rate``.
    """
    if source_currency == destination_currency:
        return 1.0
    rate = facts.fx_rate_by_pair.get(fx_pair_key(source_currency, destination_currency))
    if rate is None:
        raise KeyError(f"missing direct FX rate for {source_currency}/{destination_currency}")
    return oriented_rate(rate, source_currency, destination_currency)


def valuation_rate(facts: ScenarioFacts, currency: str) -> float:
    """Units of the scenario's valuation currency per unit of ``currency``."""
    return fx_rate(facts, currency, facts.valuation_currency)


def planning_fx_rate(facts: ScenarioFacts, source_currency: str, destination_currency: str) -> float:
    """Mirror ``numeric.calculate_planning_fx_rate``: the spread rate, capped
    at the triangle through the valuation currency.
    """
    effective_rate = fx_rate(facts, source_currency, destination_currency) * (1.0 - facts.fx_spread_rate)
    return min(effective_rate, valuation_rate(facts, source_currency) / valuation_rate(facts, destination_currency))


def order_prices(facts: ScenarioFacts, route: ExactOrderRoute) -> tuple[float, float]:
    """Return ``(mid_native, execution_native)`` for one order route.

    Mirrors ``evaluation.scenario.order_prices``: the execution side applies the
    route's own margin against the Asset's scenario-constant mid price.
    """
    mid_native = facts.mid_native_by_asset[route.asset_id]
    margin = as_float(route.execution_margin_rate)
    execution_native = mid_native * (1.0 + margin) if route.side == "buy" else mid_native * (1.0 - margin)
    return mid_native, execution_native


def order_notional(facts: ScenarioFacts, route: ExactOrderRoute, capability: ExactOrderCapability, measure: LinearTerm) -> LinearTerm:
    """Return the fee-schedule ``notional`` (always quote-currency cash) for
    ``measure = order_step * decision_quanta``, mirroring the ``exact_cash``
    branch evaluator.py's ``_evaluate_orders`` computes per capability kind.
    """
    if capability.kind == "whole_quantity":
        _, execution_native = order_prices(facts, route)
        return measure * execution_native
    return measure


def build_scenario_facts(scenario: ExactPlannerScenario) -> ScenarioFacts:
    fx_rate_by_pair = {item.pair_key: as_float(item.rate) for item in scenario.fx_rates}
    currency_quantum = {item.currency: as_float(item.minor_unit) for item in scenario.currency_specs}
    assets_by_id = {asset.asset_id: asset.quote.price.currency for asset in scenario.assets}
    mid_native_by_asset = {asset.asset_id: price_per_unit(as_float(asset.quote.price.amount), as_float(asset.quote.quote_base_quantity)) for asset in scenario.assets}
    capability_by_key: dict[tuple[str, str], ExactOrderCapability] = {}
    fee_by_key: dict[tuple[str, str], ExactFeeSchedule] = {}
    for broker in scenario.brokers:
        for capability in broker.capabilities:
            capability_by_key[(broker.broker_id, capability.capability_id)] = capability
        for fee in broker.fee_schedules:
            fee_by_key[(broker.broker_id, fee.fee_schedule_id)] = fee
    scenario_index = build_scenario_index(scenario)
    return ScenarioFacts(
        valuation_currency=scenario.valuation_currency,
        currency_quantum=currency_quantum,
        fx_rate_by_pair=fx_rate_by_pair,
        fx_spread_rate=as_float(scenario.fx_spread_rate),
        assets_by_id=assets_by_id,
        mid_native_by_asset=mid_native_by_asset,
        capability_by_key=capability_by_key,
        fee_by_key=fee_by_key,
        fx_decisions=fx_decision_specs(scenario, scenario_index, None),
        current_value_by_asset={asset_id: as_float(value) for asset_id, value in current_value_by_asset(scenario, scenario_index).items()},
        tax_lines=tax_lines(scenario, scenario_index),
        shared_tax_steps=shared_tax_steps(scenario),
    )


@dataclass(frozen=True, slots=True)
class CompiledVariables:
    """All SCIP decision variables, keyed for both constraint and objective builders."""

    quanta: dict[str, Variable]  # decision_id -> integer var, every DecisionAccess row
    buy_active: dict[str, Variable]  # buy order_route_id -> binary var
    funding_active: dict[str, Variable]  # funding route_id -> binary var
    buy_fee: dict[str, Variable]  # buy order_route_id -> continuous fee var (quote currency), every buy route
    # The Rebalancer only (B2 of project 67): one activity binary per conversion, for ``operation_count`` and R1. Its transfers
    # are the cash rule's balances (``pool``, lot CR): one per cell, the lanes held at zero. The PAC has neither, so its model
    # stays the one of A3; a lane a PAC test sets by hand stays a plain decision.
    fx_active: dict[str, Variable] = field(default_factory=dict)  # fx decision_id -> binary var
    pool: PoolVariables | None = None
    # «Invest and sell» only (PN-C1): a sale has what a purchase has, and an Asset that can go both ways says which one it goes.
    sell_active: dict[str, Variable] = field(default_factory=dict)  # sell order_route_id -> binary var
    sell_fee: dict[str, Variable] = field(default_factory=dict)  # sell order_route_id -> continuous fee var (quote currency)
    asset_side: dict[str, Variable] = field(default_factory=dict)  # asset_id with both sides -> binary var, 1 = it may sell
    # Filled by the tax rows (``constraints.taxes``): declared tax-share decision_id -> the minor units it sets aside beyond what
    # the sales of its cell owe, for ``reserve_outside_sales``. The share itself where no sale of the cell can owe any.
    reserve_outside: dict[str, Variable] = field(default_factory=dict)


def orders_by_side(scenario: ExactPlannerScenario) -> tuple[ExactOrderRoute, ...]:
    """Every order route, the purchases first and then the sales, each in the scenario's order: a scenario without sales writes
    its rows as it did before sales existed."""
    return (*(route for route in scenario.order_routes if route.side == "buy"), *(route for route in scenario.order_routes if route.side == "sell"))


def order_quanta(variables: CompiledVariables, route: ExactOrderRoute) -> Variable:
    return variables.quanta[exact_decision_id("buy_quantum" if route.side == "buy" else "sell_quantum", route.route_id)]


def order_active(variables: CompiledVariables, route: ExactOrderRoute) -> Variable:
    return (variables.buy_active if route.side == "buy" else variables.sell_active)[route.route_id]


def order_fee(variables: CompiledVariables, route: ExactOrderRoute) -> Variable:
    return (variables.buy_fee if route.side == "buy" else variables.sell_fee)[route.route_id]


def _minimum_value(route: ExactOrderRoute, field: str) -> float:
    # ``ExactOrderMinimum.__post_init__`` already forces ``value == 0`` when
    # ``kind == "none"``, so the raw value is always the right magnitude to
    # compare against ``measure`` directly, exactly as evaluator.py does.
    return as_float(getattr(route, field).value)


def order_measure_expr(facts: ScenarioFacts, variables: CompiledVariables, route: ExactOrderRoute) -> LinearTerm:
    capability = facts.capability_by_key[(route.broker_id, route.capability_id)]
    return as_float(capability.order_step) * order_quanta(variables, route)


def order_mid_value_expr(facts: ScenarioFacts, route: ExactOrderRoute, measure: LinearTerm) -> LinearTerm:
    """Mirrors evaluator.py's ``native_mid_value`` -> ``mid_value`` (valuation
    currency) chain for one order route, as a function of its own ``measure``.
    """
    capability = facts.capability_by_key[(route.broker_id, route.capability_id)]
    mid_native, execution_native = order_prices(facts, route)
    if capability.kind == "whole_quantity":
        native_mid_value = measure * mid_native
    else:
        native_mid_value = measure * (mid_native / execution_native)
    quote_currency = facts.assets_by_id[route.asset_id]
    return native_mid_value * valuation_rate(facts, quote_currency)


def asset_final_value_exprs(scenario: ExactPlannerScenario, facts: ScenarioFacts, variables: CompiledVariables) -> dict[str, LinearTerm]:
    """The final value of every Asset in the valuation currency, as a linear expression of the decisions.

    What the Asset is worth today (``V⁰``, zero in the PAC, which holds nothing) plus the mid values of its purchases, less
    those of its sales. It lived in ``objectives.py``; V5 reads it too (A3, project 67), and the Rebalancer's distance (B2),
    so it is here, shared.
    """
    values: dict[str, LinearTerm] = {asset_id: facts.current_value_by_asset.get(asset_id, 0.0) for asset_id in facts.assets_by_id}
    for route in orders_by_side(scenario):
        mid_value = order_mid_value_expr(facts, route, order_measure_expr(facts, variables, route))
        values[route.asset_id] = values[route.asset_id] + mid_value if route.side == "buy" else values[route.asset_id] - mid_value
    return values
