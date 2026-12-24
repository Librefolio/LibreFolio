"""V5 in the SCIP model (A3, project 67): limits on the final value of Assets and of cash cells.

Every row reads what the replay reads, resolved to amounts against the same reference (``evaluation.limits``):

* ``entry_limit_min/max:<entry>``: the final value of an Asset, of a cash cell or of «all the cash» (the sums ``add_ledger_balance_constraints``
  returns, valued in the valuation currency) between its resolved bounds. They are written on integers with exact bounds
  wherever the entry allows it, so SCIP's relative tolerance cannot accept a plan the replay refuses (see ``add_limit_constraints``).

Without limits nothing is added, so the model is the one of a scenario without them. A cell that carries a limit but no flow has
the constant value zero; a zero variable stands for it so a violated bound stays an infeasible row, not a Python boolean.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import TYPE_CHECKING

from backend.app.services.pac_allocator.constraints.facts import CompiledVariables, ScenarioFacts, as_float, asset_final_value_exprs, order_quanta
from backend.app.services.pac_allocator.evaluation.bounds import current_value_by_asset
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id
from backend.app.services.pac_allocator.evaluation.limits import LimitEntry, ResolvedBounds, ResolvedLimits, order_value_per_quantum
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index, to_valuation
from backend.app.services.pac_allocator.models import ExactOrderRoute, ExactPlannerScenario
from backend.app.services.pac_allocator.numeric import ExactRatio

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Model

    from backend.app.services.pac_allocator.constraints.facts import LinearTerm


# SCIP checks a linear row with a tolerance relative to its bound (~1e-6): on a row near EUR1000 a value a thousandth over is
# accepted, and the exact replay then refuses the plan. So a limit is written, where it can be, on integers with an exact bound.
_FLOAT_TIGHTENING = 2e-6
_UNITS_WITH_RELATIVE_SLACK = 10**6


def _floor(value: ExactRatio) -> int:
    return value.numerator // value.denominator


def _ceil(value: ExactRatio) -> int:
    return -((-value.numerator) // value.denominator)


def add_limit_constraints(
    model: Model,
    scenario: ExactPlannerScenario,
    facts: ScenarioFacts,
    variables: CompiledVariables,
    cells: dict[tuple[str, str], list[LinearTerm]],
    limits: ResolvedLimits | None,
    reserves_by_cell: dict[tuple[str, str], list[LinearTerm]] | None = None,
    *,
    outer: bool = False,
    held: frozenset[str] = frozenset(),
) -> None:
    """``ENTRY_VALUE_WITHIN_LIMITS`` for every limited entry, written so that SCIP cannot accept what the replay refuses.

    That model is prudent: sufficient, not necessary, so its «infeasible» says nothing about the request (lot ZB of project
    67, specification §16.16). ``outer`` writes the wide model's rows, the ones every plan the replay could accept
    satisfies: no margin, no inward tightening, and a cash cell's reserves on the side that admits.

    * An Asset with at most one route to buy it and one to sell it moves by one decision at a time (``constraints.inventory``:
      never both in one plan): its limits become integer bounds on those variables, computed exactly (floor of the maximum,
      ceil of the minimum). No float, and a plan exactly on the limit stays allowed. A route ``held`` at zero
      (``constraints.idle_cash``) does not count beside another one.
    * A cash cell is a sum of integer quanta of its currency: its row is written in those units with an exact floor or ceil
      bound; above 10^6 units a margin of ``ceil(1e-6 * N)`` units covers SCIP's relative tolerance.
    * An Asset on several routes of one side stays a float row, tightened inward by ``2e-6 * max(1, |limit|)``. This has a cost: a plan
      closer to the limit than that, which the replay would accept, is excluded. It is the price of never accepting one the
      replay refuses, and it only touches Assets with several routes.
    * «All the cash» is a cash cell's row where it is all in one currency; see ``_other_cash_rows`` for several.
    """
    if limits is None or not limits.by_entry:
        return
    index = build_scenario_index(scenario)
    zero = model.addVar(vtype="C", lb=0.0, ub=0.0, name="limit_zero")
    routes_by_asset: dict[str, list[ExactOrderRoute]] = defaultdict(list)
    for route in scenario.order_routes:
        routes_by_asset[route.asset_id].append(route)
    final_value = asset_final_value_exprs(scenario, facts, variables)
    current = current_value_by_asset(scenario, index)
    for entry, bounds in limits.by_entry.items():
        if entry.kind == "cash":
            _cash_rows(model, index, facts, cells, zero, entry, bounds, (reserves_by_cell or {}).get((entry.broker_id, entry.currency), []), outer=outer)
            continue
        if entry.kind == "other_cash":
            _other_cash_rows(model, scenario, index, facts, variables, cells, zero, entry, bounds, reserves_by_cell or {}, outer=outer)
            continue
        routes = routes_by_asset[entry.asset_id]
        routes = [route for route in routes if route.route_id not in held] or routes
        if _one_route_a_side(routes):
            _single_route_bounds(model, index, variables, zero, entry, bounds, routes, current.get(entry.asset_id, ExactRatio(0)))
        else:
            _float_rows(model, final_value[entry.asset_id], entry, bounds, outer=outer)


def _one_route_a_side(routes: list[ExactOrderRoute]) -> bool:
    sides = [route.side for route in routes]
    return bool(sides) and len(set(sides)) == len(sides)


def _single_route_bounds(model: Model, index, variables: CompiledVariables, zero, entry: LimitEntry, bounds: ResolvedBounds, routes: list[ExactOrderRoute], current: ExactRatio) -> None:
    """One route a side, one decision at a time: the limits, less what the Asset is already worth (``current``, zero in the PAC),
    as integer bounds on the quanta of its purchase and of its sale.

    Each side's range holds the quanta that, alone, end the Asset within its limits. Today's value within them: both ranges
    start at zero. Above its maximum only the sale has a range, and it starts above zero; below its minimum, only the
    purchase. A side without a range stays at zero and leaves the work to the other; no range at all is an infeasible row."""
    ranges = [(order_quanta(variables, route), _quanta_range(index, order_quanta(variables, route), route, bounds, current)) for route in routes]
    if all(lower > upper for _variable, (lower, upper) in ranges):
        model.addCons(zero >= 1, name=f"entry_limit_empty:{entry.key}")
        return
    for variable, (lower, upper) in ranges:
        model.chgVarUb(variable, upper if lower <= upper else 0)
        model.chgVarLb(variable, lower if lower <= upper else 0)


def _quanta_range(index, variable, route: ExactOrderRoute, bounds: ResolvedBounds, current: ExactRatio) -> tuple[int, int]:
    """The quanta of ``route`` that, alone, take an Asset worth ``current`` within ``bounds``, inside the variable's own box."""
    unit = order_value_per_quantum(index, route)
    # A purchase climbs towards the maximum, a sale goes down towards the minimum.
    if route.side == "buy":
        least = None if bounds.minimum is None else bounds.minimum - current
        most = None if bounds.maximum is None else bounds.maximum - current
    else:
        least = None if bounds.maximum is None else current - bounds.maximum
        most = None if bounds.minimum is None else current - bounds.minimum
    lower = max(int(variable.getLbOriginal()), 0 if least is None else _ceil(least / unit))
    upper = int(variable.getUbOriginal()) if most is None else min(int(variable.getUbOriginal()), _floor(most / unit))
    return lower, upper


def _cash_rows(model: Model, index, facts: ScenarioFacts, cells, zero, entry: LimitEntry, bounds: ResolvedBounds, reserves: list | None = None, *, outer: bool = False) -> None:
    """A cash cell in whole quanta of its currency, bounds floored or ceiled exactly in those units.

    SCIP accepts a row within a tolerance relative to the side it sees, and the cell's constant (its own cash) moves to that
    side: a cell holding 17 350 € with a maximum of 2 000 € is the row «decisions ≤ −1 535 000 units», and a violation of
    1.5 units passes (the consultant's «cashmax», lot CR of project 67: a cell a cent above its maximum in the replay). So
    the margin of ``ceil(1e-6 · N)`` units is taken on the side SCIP holds once the row is written, not on the bound alone.

    The Rebalancer's cell is continuous, each posting less the reserve it keeps for its rounding (row 6): its value is the
    lowest cash the replay can post, and with its ``reserves`` back in, the highest. The prudent model holds both ends in
    the band: a minimum reads the lowest, a maximum the highest. The replay's cash is a whole number of quanta, so a row
    held within SCIP's tolerance of a whole bound still holds the bound. The wide model (``outer``, lot ZB) asks only what
    every plan the replay could accept satisfies: a minimum reads the highest, a maximum the lowest, and no margin. Its
    plan may end the cell beyond the limit by its rounding, at most one minor unit per rounded posting
    (``evaluator.cash_limit_overshoots``)."""
    quantum = facts.currency_quantum[entry.currency]
    units = sum(cells.get((entry.broker_id, entry.currency), []), zero) / quantum
    kept = sum(reserves, 0.0) / quantum if reserves else 0.0
    per_unit = to_valuation(index, index.currency_quantum[entry.currency], entry.currency)  # valuation currency of one quantum
    _quanta_rows(model, entry, units, kept, bounds, per_unit, outer=outer)


def _quanta_rows(model: Model, entry: LimitEntry, units: LinearTerm, kept: LinearTerm, bounds: ResolvedBounds, per_unit: ExactRatio, *, outer: bool, part: str = "") -> None:
    """The band of a cash counted in whole quanta, each worth ``per_unit`` (``_cash_rows``); ``part`` tells its rows apart."""
    if bounds.maximum is not None:
        top = _floor(bounds.maximum / per_unit)
        if outer:
            model.addCons(units <= top, name=f"entry_limit_max:{entry.key}{part}")
        else:
            row = model.addCons(units + kept <= top, name=f"entry_limit_max:{entry.key}{part}")
            side = model.getRhs(row)
            model.chgRhs(row, side - _tolerance_margin(side))
    if bounds.minimum is not None:
        bottom = _ceil(bounds.minimum / per_unit)
        if outer:
            model.addCons(units + kept >= bottom, name=f"entry_limit_min:{entry.key}")
        else:
            row = model.addCons(units >= bottom, name=f"entry_limit_min:{entry.key}")
            side = model.getLhs(row)
            model.chgLhs(row, side + _tolerance_margin(side))


def _other_cash_rows(model: Model, scenario: ExactPlannerScenario, index, facts: ScenarioFacts, variables: CompiledVariables, cells, zero, entry: LimitEntry, bounds: ResolvedBounds, reserves_by_cell: dict, *, outer: bool) -> None:
    """The limits of «all the cash» (release 1.5): the cells with no target of their own and the contributions not deposited.

    In one currency it is a cash like a cell's, in whole quanta (``_quanta_rows``). In several it is a sum of amounts at their
    rates, on no common step: a float row in the valuation currency's quanta, held inward by twice SCIP's tolerance on the
    side it sees. Only a maximum below every quantum, zero first of all, is exact in several currencies too: no cash is below
    zero, so none may hold a quantum, and each currency has its own row in whole quanta."""
    parts, kept = _other_cash_terms(scenario, facts, variables, cells, reserves_by_cell)
    worth = {currency: to_valuation(index, index.currency_quantum[currency], currency) for currency in parts}
    whole = {currency: (sum(terms, zero) / facts.currency_quantum[currency], sum(kept[currency], 0.0) / facts.currency_quantum[currency]) for currency, terms in sorted(parts.items())}
    if len(whole) == 1:
        ((currency, (units, reserved)),) = whole.items()
        _quanta_rows(model, entry, units, reserved, bounds, worth[currency], outer=outer)
        return
    if bounds.maximum is not None and bounds.maximum < min(worth.values()):
        for currency, (units, reserved) in whole.items():
            _quanta_rows(model, entry, units, reserved, ResolvedBounds(None, bounds.maximum), worth[currency], outer=outer, part=f":{currency}")
        bounds = ResolvedBounds(bounds.minimum, None)
    unit = index.currency_quantum[scenario.valuation_currency]
    shares = {currency: as_float(value / unit) for currency, value in worth.items()}

    lowest = sum((units * shares[currency] for currency, (units, _reserved) in whole.items()), zero)
    highest = lowest + sum((reserved * shares[currency] for currency, (_units, reserved) in whole.items()), 0.0)
    if bounds.maximum is not None:
        row = model.addCons((lowest if outer else highest) <= as_float(bounds.maximum / unit), name=f"entry_limit_max:{entry.key}")
        if not outer:
            side = model.getRhs(row)
            model.chgRhs(row, side - _FLOAT_TIGHTENING * max(1.0, abs(side)))
    if bounds.minimum is not None:
        row = model.addCons((highest if outer else lowest) >= as_float(bounds.minimum / unit), name=f"entry_limit_min:{entry.key}")
        if not outer:
            side = model.getLhs(row)
            model.chgLhs(row, side + _FLOAT_TIGHTENING * max(1.0, abs(side)))


def _other_cash_terms(scenario: ExactPlannerScenario, facts: ScenarioFacts, variables: CompiledVariables, cells, reserves_by_cell: dict) -> tuple[dict[str, list], dict[str, list]]:
    """By currency, what makes up «all the cash»: the postings of its cells and the contributions not deposited; and the
    reserves of those postings. Never empty: a scenario has a Broker with a cell, or the valuation currency."""
    own = scenario.own_cash_cells
    parts: dict[str, list] = defaultdict(list)
    kept: dict[str, list] = defaultdict(list)
    for cell, terms in cells.items():
        if cell not in own:
            parts[cell[1]] += terms
            kept[cell[1]] += reserves_by_cell.get(cell, [])
    for item in scenario.contributions:
        parts[item.amount.currency].append(as_float(item.amount.amount))
    for route in scenario.funding_routes:
        if route.source_kind == "contribution":
            parts[route.currency].append(-1.0 * facts.currency_quantum[route.currency] * variables.quanta[exact_decision_id("funding_transfer", route.route_id)])
    return parts or {scenario.valuation_currency: []}, kept


def _tolerance_margin(side: float) -> int:
    """The whole units SCIP's relative tolerance can let through on a row whose side is ``side`` units: none up to 10^6,
    ``ceil(|side| / 10^6)`` above."""
    magnitude = abs(side)
    return -(-math.ceil(magnitude) // _UNITS_WITH_RELATIVE_SLACK) if magnitude > _UNITS_WITH_RELATIVE_SLACK else 0


def _float_rows(model: Model, value: LinearTerm, entry: LimitEntry, bounds: ResolvedBounds, *, outer: bool = False) -> None:
    """An Asset on several routes of one side: a float row tightened inward, see ``add_limit_constraints``; the outer model's is not."""
    tightening = 0.0 if outer else _FLOAT_TIGHTENING
    if bounds.maximum is not None:
        limit = as_float(bounds.maximum)
        model.addCons(value <= limit - tightening * max(1.0, abs(limit)), name=f"entry_limit_max:{entry.key}")
    if bounds.minimum is not None:
        limit = as_float(bounds.minimum)
        model.addCons(value >= limit + tightening * max(1.0, abs(limit)), name=f"entry_limit_min:{entry.key}")
