"""The idle cash of a PAC, and what the plan may spend beside it (release 1.5, plan §9.67; the developer, 24/12/2026).

Idle cash is the selected cash that reaches no target from where it is (``reachability.can_reach_target``) and that no route
takes to where it would; so is the part of a contribution no route takes there. It is outside the PAC's base ``R``. The rule:
**but for the cost of its own conversions, idle cash ends the plan as it started.** What is bought where it lies, fees
included, is paid by the plan's money that is there or gets there.

Idle cells that idle money can pass between answer together (``IdleGroup``), the others each for itself: money of the plan
left on one Broker never makes up for idle cash spent on another. Within a group a conversion moves money and spends none, so
the rule reads what crosses the group's border:

    the plan's money there at the start + what the plan brings in − purchases, fees and what leaves ≥ 0

Two simplifications, accepted because the plan's money still pays every purchase, so neither can buy what nobody asked for:

* a conversion inside a group is always the idle cash's, so it pays the spread of the one the plan makes for its own purchase;
* a contribution idle in part with routes into two idle Brokers joins them, so the plan can buy on one and park on the other.

This table is the one place that says which groups a scenario has: the replay's fact (``IDLE_CASH_KEPT``), its reference in
the view and the SCIP rows (``constraints.idle_cash``) all read it. The Rebalancer has none: its base is all the wealth.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from backend.app.services.pac_allocator.evaluation.reachability import FxDecisionSpec, can_reach_target, fx_decision_specs, source_reachability
from backend.app.services.pac_allocator.evaluation.scenario import ScenarioIndex
from backend.app.services.pac_allocator.models import Checkpoint, ExactFundingRoute, ExactOrderRoute, ExactPlannerScenario, check_budget
from backend.app.services.pac_allocator.numeric import ExactRatio

_EXACT_ZERO = ExactRatio(0)

type Cell = tuple[str, str]


@dataclass(frozen=True, slots=True)
class SplitContribution:
    """A contribution only a part of which is idle, and its routes into a group. What it sends there is idle money up to
    ``idle``, and the plan's beyond: that much can only be there or stay undeposited."""

    contribution_id: str
    currency: str
    idle: ExactRatio
    route_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class IdleGroup:
    """Cells of idle cash that answer together, and everything that crosses their border."""

    cells: frozenset[Cell]
    # The plan's money there at the start: what a route could take to a target. (currency, amount) by cell, in cell order.
    own: tuple[tuple[str, ExactRatio], ...]
    buys: tuple[ExactOrderRoute, ...]
    funding_in: tuple[ExactFundingRoute, ...]
    funding_out: tuple[ExactFundingRoute, ...]
    split: tuple[SplitContribution, ...]
    fx_in: tuple[FxDecisionSpec, ...]
    fx_out: tuple[FxDecisionSpec, ...]

    @property
    def first_cell(self) -> Cell:
        return min(self.cells)

    @property
    def key(self) -> str:
        """``len(broker):broker:CURRENCY`` of the first cell, as ``FxRelayGroup``'s."""
        broker_id, currency = self.first_cell
        return f"{len(broker_id)}:{broker_id}:{currency}"

    @property
    def holds_only_idle_cash(self) -> bool:
        """No money of the plan is there or can get there: nothing may be bought or leave at all."""
        return not (self.funding_in or self.split or self.fx_in or any(amount > _EXACT_ZERO for _, amount in self.own))


def idle_groups(scenario: ExactPlannerScenario, index: ScenarioIndex, checkpoint: Checkpoint | None) -> tuple[IdleGroup, ...]:
    """The groups that need the rule, in cell order: they hold idle cash, or can receive some, and a purchase or a conversion
    can take it out. Where nothing can, the rule holds by itself and the scenario is what it was without it."""
    if scenario.product != "pac":
        return ()
    cell_of_cash = {cash.cash_id: (cash.broker_id, cash.selected.currency) for cash in scenario.existing_cash}
    specs = fx_decision_specs(scenario, index, checkpoint)
    buys = [route for route in scenario.order_routes if route.side == "buy" and (route.cap is None or route.cap.value > _EXACT_ZERO)]
    roads = [route for route in scenario.funding_routes if route.transfer_cap.amount > _EXACT_ZERO]
    cells = {*cell_of_cash.values(), *((route.broker_id, route.currency) for route in roads), *(cell for spec in specs for cell in _ends(spec)), *(_paid_from(index, route) for route in buys)}
    lost = {cell for cell in cells if not can_reach_target(scenario, index, broker_id=cell[0], currency=cell[1], checkpoint=checkpoint)}

    idle_of_cash = {cash.cash_id: _idle_part(scenario, index, "existing_cash", cash.cash_id, cash.broker_id, cash.selected.currency, cash.selected.amount, checkpoint) for cash in scenario.existing_cash}
    idle_of_contribution = {item.contribution_id: _idle_part(scenario, index, "contribution", item.contribution_id, None, item.amount.currency, item.amount.amount, checkpoint) for item in scenario.contributions}
    whole = {item.contribution_id: item.amount.amount for item in scenario.contributions}
    into: dict[str, list[ExactFundingRoute]] = defaultdict(list)
    for road in roads:
        if road.source_kind == "contribution" and (road.broker_id, road.currency) in lost and idle_of_contribution[road.source_id] > _EXACT_ZERO:
            into[road.source_id].append(road)

    links = [_ends(spec) for spec in specs]
    links += [(cell_of_cash[road.source_id], (road.broker_id, road.currency)) for road in roads if road.source_kind == "existing_cash" and idle_of_cash[road.source_id] > _EXACT_ZERO]
    # A contribution idle in part lends its cells one share of the plan's money: they share one account.
    links += [((routes[0].broker_id, routes[0].currency), (road.broker_id, road.currency)) for source_id, routes in into.items() if idle_of_contribution[source_id] < whole[source_id] for road in routes[1:]]
    groups = []
    for group in _joined(lost, links):
        check_budget(checkpoint)
        holds = any(idle_of_cash[cash_id] > _EXACT_ZERO for cash_id, cell in cell_of_cash.items() if cell in group) or any((road.broker_id, road.currency) in group for routes in into.values() for road in routes)
        inside = tuple(route for route in buys if _paid_from(index, route) in group)
        fx_out = tuple(spec for spec in specs if _ends(spec)[0] in group and _ends(spec)[1] not in group)
        if not holds or not (inside or fx_out):
            continue
        arrivals = [road for road in roads if (road.broker_id, road.currency) in group and not (road.source_kind == "existing_cash" and cell_of_cash[road.source_id] in group)]
        split = []
        for source_id, routes in sorted(into.items()):
            here = tuple(road.route_id for road in routes if (road.broker_id, road.currency) in group)
            if here and idle_of_contribution[source_id] < whole[source_id]:
                split.append(SplitContribution(source_id, routes[0].currency, idle_of_contribution[source_id], here))
        groups.append(
            IdleGroup(
                cells=group,
                own=tuple((cash.selected.currency, cash.selected.amount - idle_of_cash[cash.cash_id]) for cash in scenario.existing_cash if cell_of_cash[cash.cash_id] in group),
                buys=inside,
                funding_in=tuple(road for road in arrivals if road.source_id not in into or road.source_kind == "existing_cash"),
                funding_out=tuple(road for road in roads if road.source_kind == "existing_cash" and cell_of_cash[road.source_id] in group and (road.broker_id, road.currency) not in group),
                split=tuple(split),
                fx_in=tuple(spec for spec in specs if _ends(spec)[1] in group and _ends(spec)[0] not in group),
                fx_out=fx_out,
            )
        )
    return tuple(sorted(groups, key=lambda item: item.first_cell))


def _ends(spec: FxDecisionSpec) -> tuple[Cell, Cell]:
    return (spec.broker_id, spec.source_currency), (spec.broker_id, spec.destination_currency)


def _paid_from(index: ScenarioIndex, route: ExactOrderRoute) -> Cell:
    return route.broker_id, index.assets[route.asset_id].quote.price.currency


def _idle_part(scenario: ExactPlannerScenario, index: ScenarioIndex, kind: str, source_id: str, broker_id: str | None, currency: str, amount: ExactRatio, checkpoint: Checkpoint | None) -> ExactRatio:
    """What of a source is idle with no decision taken: the same split as the base's (``economics.evaluate_economic_state``)."""
    return source_reachability(scenario, index, {}, source_kind=kind, source_id=source_id, source_broker_id=broker_id, source_currency=currency, remaining=amount, checkpoint=checkpoint)[1]


def _joined(cells: set[Cell], links: Iterable[tuple[Cell, Cell]]) -> list[frozenset[Cell]]:
    """``cells`` in groups, two of them together where a chain of ``links`` between cells of the set joins them."""
    group_of = {cell: frozenset({cell}) for cell in cells}
    for first, second in links:
        if first in group_of and second in group_of and group_of[first] != group_of[second]:
            merged = group_of[first] | group_of[second]
            group_of |= dict.fromkeys(merged, merged)
    return list(set(group_of.values()))
