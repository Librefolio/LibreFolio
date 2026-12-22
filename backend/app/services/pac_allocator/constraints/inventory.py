"""What a plan may sell (PN-C1 of release 1.5): never more than a Broker holds, and never an Asset it also buys.

Both rules exist only where there is a sale route, so a plan that only buys has no row of this module.
"""

from __future__ import annotations

from collections import defaultdict
from math import gcd, lcm
from typing import TYPE_CHECKING

from backend.app.services.pac_allocator.constraints.facts import CompiledVariables, as_float, order_active, order_quanta
from backend.app.services.pac_allocator.constraints.limits import _FLOAT_TIGHTENING, _UNITS_WITH_RELATIVE_SLACK
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index, order_prices
from backend.app.services.pac_allocator.models import ExactOrderRoute, ExactPlannerScenario
from backend.app.services.pac_allocator.numeric import ExactRatio

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Model


def assets_with_both_sides(scenario: ExactPlannerScenario) -> tuple[str, ...]:
    """The Assets a plan could both buy and sell, on any Broker, sorted."""
    bought = {route.asset_id for route in scenario.order_routes if route.side == "buy"}
    return tuple(sorted(bought & {route.asset_id for route in scenario.order_routes if route.side == "sell"}))


def add_side_constraints(model: Model, scenario: ExactPlannerScenario, variables: CompiledVariables) -> None:
    """``NO_ASSET_BUY_AND_SELL``: one binary per Asset that can go both ways says which way it goes, on every Broker at once."""
    for route in scenario.order_routes:
        side = variables.asset_side.get(route.asset_id)
        if side is None:
            continue
        active = order_active(variables, route)
        model.addCons(active <= (side if route.side == "sell" else 1 - side), name=f"asset_side_{route.side}:{route.route_id}")


def add_inventory_constraints(model: Model, scenario: ExactPlannerScenario, variables: CompiledVariables, *, outer: bool = False) -> None:
    """``SELL_WITHIN_INVENTORY`` where several routes sell the same holding (Asset × Broker): together, in quantity, at most what
    the plan may use of it. One route alone needs no row, its variable's bound is the holding (``evaluation.bounds``).

    A quantum sells ``step`` units on a whole-quantity route and ``step / execution price`` on one by amount: exact ratios, so
    the row is written on their common measure, in whole numbers with an exact bound, and selling everything stays possible.
    Where those numbers pass the size SCIP compares exactly (10^6, as for the limits), the row is a share of the holding,
    tightened inward unless ``outer``.
    """
    sales: dict[tuple[str, str], list[ExactOrderRoute]] = defaultdict(list)
    for route in scenario.order_routes:
        if route.side == "sell":
            sales[(route.asset_id, route.broker_id)].append(route)
    if all(len(routes) < 2 for routes in sales.values()):
        return
    index = build_scenario_index(scenario)
    for (asset_id, broker_id), routes in sales.items():
        if len(routes) < 2:
            continue
        held = index.holdings[(asset_id, broker_id)].planning_quantity
        quantities = []
        for route in routes:
            capability = index.capabilities[(route.broker_id, route.capability_id)]
            quantities.append(capability.order_step if capability.kind == "whole_quantity" else capability.order_step / order_prices(index, route).execution_native)
        measure = _common_measure(quantities)
        whole = held / measure
        bound = whole.numerator // whole.denominator
        name = f"inventory:{len(asset_id)}:{asset_id}{len(broker_id)}:{broker_id}"
        if bound <= _UNITS_WITH_RELATIVE_SLACK:
            terms = [(quantity / measure).numerator * order_quanta(variables, route) for quantity, route in zip(quantities, routes, strict=True)]
            model.addCons(sum(terms, 0.0) <= bound, name=name)
        else:
            shares = [as_float(quantity / held) * order_quanta(variables, route) for quantity, route in zip(quantities, routes, strict=True)]
            model.addCons(sum(shares, 0.0) <= 1.0 - (0.0 if outer else _FLOAT_TIGHTENING), name=name)


def _common_measure(values: list[ExactRatio]) -> ExactRatio:
    """The largest quantity every one of ``values`` is a whole multiple of."""
    return ExactRatio(gcd(*(value.numerator for value in values)), lcm(*(value.denominator for value in values)))
