"""Hard-constraint builders for the PAC/Rebalancer SCIP compiler (Step 3).

Scope: the ``primary`` purpose of both Tools, the PAC ``proportional`` and
the Rebalancer (B2 of project 67), which sells only under «Invest and sell»
(PN-C1) and pays its taxes (``taxes``, PN-C2). The rows of a sale exist only
where there is a sale route, those of a tax only where one can be owed, so a
plan that only buys compiles to the model it had.

Every ``ExactConstraintCode`` that ``evaluator.py`` enforces at replay time
falls into exactly one of three buckets here:

1. Already a ``DecisionAccess`` box bound (``lower_quanta``/``upper_quanta``)
   — ``compiler.py`` sets it directly on the SCIP variable; nothing to add
   here (``ORDER_CAP``, most of ``ORDER_QUANTIZED``'s effect, ``SELECTED_
   WITHIN_AVAILABLE``'s upstream precondition, disabled/frozen decisions).
2. A scenario-level precondition or accounting tautology, true by
   construction of the linear expressions this module and ``objectives.py``
   build — never a live SCIP row (``FUNDING_SOURCE_CONSERVATION``,
   ``NO_SELF_TRANSFER``, ``NO_DOUBLE_COUNT``, ``ORDER_QUANTIZED``,
   ``ORDER_SIDE_ALLOWED``, ``NO_IMPLICIT_ROUTE``, ``FX_RATE_ORDER_SAFE``,
   ``FX_NATIVE_QUANTUM``, ``ROUTE_DECLARED``,
   ``COST_NOT_INVESTMENT``, ``SELL_POSTED_ONCE``, ``ROUNDING_BOUND``,
   ``ACCOUNTING_IDENTITY``, ``REBALANCER_NONEMPTY`` — this last one is also
   simply inapplicable, ``scenario.product == "pac"`` here).
3. A genuine cross-decision or semi-continuous constraint a plain box bound
   cannot express — one ``model.addCons(...)`` call per instance:
   ``FUNDING_WITHIN_SELECTED`` (funding-source pooling),
   ``NO_SHORT_OR_LEVERAGE`` (Broker×currency ledger balance, folding in
   ``FX_SOURCE_CASH``'s spendable-cash floor), ``FX_CREDIT_POSITIVE`` (an
   active conversion credits at least one minor unit: ``fx_credit_positive``
   in ``cells._add_fx_terms``), ``SELL_CREDIT_POSITIVE`` (the same for a
   sale: ``sell_credit_positive`` in ``cells._add_sell_terms``), ``ORDER_MIN_IF_ACTIVE`` (semi-continuous:
   measure is either exactly zero or at least the active floor),
   ``FUNDING_NO_OPPOSITE_LANES`` (at most one of two opposite funding routes,
   C3 of SLIP: an SOS1 constraint on their amounts, ``addConsSOS1``, not an
   ``addCons`` row; ``funding.add_opposite_lane_constraints``),
   ``IDLE_CASH_KEPT`` (a PAC's cash that reaches no target pays for no
   purchase: ``idle_cash``),
   ``NO_ASSET_BUY_AND_SELL`` and, for a holding several routes sell,
   ``SELL_WITHIN_INVENTORY`` (``inventory``), and the
   fee epigraph (linearizes ``financial_math.fees.calculate_fee``'s ``fixed +
   clamp(rate * notional, floor, cap)`` for the ``explicit_cost`` objective).

The Decimal-exact replay via ``evaluate_exact_candidate`` is the only source
of truth for feasibility and for every reported number; this module's job is
only to keep the solver's search space close enough to the truth that a
floating incumbent survives replay. Every Big-M coefficient below is derived
from a route's own known finite bounds (``order_step * upper_quanta``) —
never an arbitrary constant, per Step3 §4's "Nessun Big-M arbitrario" rule.

Fee (``add_fee_epigraph_constraints``): for a nonzero order
``financial_math.fees.calculate_fee`` is ``fixed + clamp(rate * notional, floor, cap)``, three
pieces of the notional: flat at the floor, linear, flat at the cap. Under a
minimization, plain lower-bound rows represent the convex floor+linear part
exactly. The cap makes the function concave, so where it can bind within
the route's range (``_fee_cap_excess``: ``rate * notional_upper > cap``) a
``fee_capped`` binary picks the branch: the linear one, where the fee's
upper bound implies ``rate * notional <= cap``, or the flat one, where the
fee is exactly ``fixed + cap``. The minimal fee the model admits is then
``financial_math.fees.calculate_fee`` at every notional. The posted fee is debited in the cash
ledger, so this is also what lets the model reach the plans the exact
replay accepts.

Fee bound (``_fee_clamp_upper``): the fee variable of an active order route is
bounded by ``fixed + max(floor, min(rate * notional_upper, cap))``, in the
epigraph's Big-M and in the posted-fee units alike. Two defects found on
2026-09-24 shaped it:

- X2: the minimum belongs in the bound. With ``rate * notional_upper``
  alone, a minimum above it (a flat minimum on a zero rate, or a small
  route) left the floor row unsatisfiable, order on or off, and the whole
  model infeasible.
- QX1-a: the cap used to be ignored. The linear row priced a capped order
  at the uncapped fee and excluded plans the exact replay accepts (EUR50 050
  at EUR100 a unit, 0.19% capped at EUR18: the replay buys 500 units, the
  model stopped at 499). The cap enters the bound only together with its
  binary: with the linear row always on, a capped bound would make every
  order past the cap infeasible (at most 94 units in that example).
"""

from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

from backend.app.services.pac_allocator.constraints.cells import (
    _MODELLED_ROUNDED_FAMILIES,  # noqa: F401 -- private, but the policy tests import it from this path
    _ROUNDED_FAMILY_DETECTORS,  # noqa: F401 -- same
    LedgerPostingScopeError,
    _require_modelled_rounded_families,  # noqa: F401 -- same
    add_ledger_balance_constraints,
)
from backend.app.services.pac_allocator.constraints.facts import (
    CompiledVariables,
    ScenarioFacts,
    as_float,  # noqa: F401 -- private use by the policy tests, from this path
    build_scenario_facts,
    fx_rate,
    order_notional,
    order_prices,
    planning_fx_rate,
    valuation_rate,
)
from backend.app.services.pac_allocator.constraints.fees import add_fee_epigraph_constraints
from backend.app.services.pac_allocator.constraints.funding import add_funding_activation_constraints, add_funding_pool_constraints, add_opposite_lane_constraints
from backend.app.services.pac_allocator.constraints.fx import add_fx_no_relay_constraints
from backend.app.services.pac_allocator.constraints.idle_cash import add_idle_cash_constraints
from backend.app.services.pac_allocator.constraints.inventory import add_inventory_constraints, add_side_constraints
from backend.app.services.pac_allocator.constraints.limits import add_limit_constraints
from backend.app.services.pac_allocator.constraints.orders import add_order_activation_constraints
from backend.app.services.pac_allocator.evaluation.limits import ResolvedLimits
from backend.app.services.pac_allocator.models import ExactPlannerScenario

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Model

__all__ = [
    "CompiledVariables",
    "LedgerPostingScopeError",
    "ScenarioFacts",
    "add_fee_epigraph_constraints",
    "add_funding_activation_constraints",
    "add_funding_pool_constraints",
    "add_ledger_balance_constraints",
    "add_order_activation_constraints",
    "build_scenario_facts",
    "compile_hard_constraints",
    "fx_rate",
    "order_notional",
    "order_prices",
    "planning_fx_rate",
    "valuation_rate",
]


def compile_hard_constraints(
    model: Model,
    scenario: ExactPlannerScenario,
    facts: ScenarioFacts,
    variables: CompiledVariables,
    limits: ResolvedLimits | None = None,
    *,
    outer: bool = False,
) -> dict[tuple[str, str], list]:
    """Add every real cross-decision / semi-continuous constraint for one
    PAC ``proportional`` ``primary`` scenario. Box bounds are set on the
    variables themselves by ``compiler.py`` before this is called.

    ``limits`` are the scenario's V5 limits resolved to amounts (``evaluation.limits.resolve_scenario_limits``): without
    them, or without any limit, the model has no limit row (A3). Returns the posted terms of every cash cell, which the
    Rebalancer's objectives read (B2 of project 67).

    The model is prudent: every plan it holds the replay accepts, not the other way round (row 6's reserves, the margins of
    the limit rows). ``outer`` writes the wide model, which holds every plan the replay could accept: the one whose
    «infeasible» is a proof (lot ZB of project 67, specification §16.16).
    """
    add_funding_pool_constraints(model, scenario, facts, variables)
    # The reserves each Rebalancer cell keeps back (row 6): the rows choose which end of the cell they read (``add_limit_constraints``).
    reserves_by_cell: dict[tuple[str, str], list] = defaultdict(list)
    cells = add_ledger_balance_constraints(model, scenario, facts, variables, reserves_by_cell, outer=outer)
    add_order_activation_constraints(model, scenario, facts, variables)
    add_funding_activation_constraints(model, scenario, facts, variables)
    add_opposite_lane_constraints(model, scenario, variables)
    add_fee_epigraph_constraints(model, scenario, facts, variables)
    add_fx_no_relay_constraints(model, scenario, facts, variables)
    held = add_idle_cash_constraints(model, scenario, facts, variables, outer=outer)
    add_limit_constraints(model, scenario, facts, variables, cells, limits, reserves_by_cell, outer=outer, held=held)
    add_move_activity_constraints(model, variables)
    add_side_constraints(model, scenario, variables)
    add_inventory_constraints(model, scenario, variables, outer=outer)
    return cells


def add_move_activity_constraints(model: Model, variables: CompiledVariables) -> None:
    """Both Tools (B2 of project 67; the PAC since SLIP): a conversion that moves money switches its activity binary on,
    for ``operation_count`` and the cash rule's R1 (``constraints.pool``, lot CR, where a transfer is a cell balance).
    ``decision <= upper * active``, the upper read off the variable (P5); minimizing the count keeps a binary off when its
    decision is zero. Every conversion has one (``compiler.py``, ``fx_active``)."""
    for decision_id, active in variables.fx_active.items():
        decision = variables.quanta[decision_id]
        model.addCons(decision <= decision.getUbOriginal() * active, name=f"move_active:{decision_id}")
