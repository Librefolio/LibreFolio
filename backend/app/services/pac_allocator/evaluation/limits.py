"""Limits on entries as the replay and the SCIP rows read them (V5, A3 of project 67): the entries, and every limit as an amount.

An entry is an Asset or a cash cell (Broker and currency). A limit is an amount in the valuation currency or a share of the
Tool's reference (decisioni M17); ``resolve_scenario_limits`` turns each into an amount against one reference, which in the
PAC is ``accounting.fixed_reference``. Leaf module: the checks before the calculation, which need the evaluator, are in
``pac_allocator/limits.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.app.services.financial_math.weights import share_of
from backend.app.services.pac_allocator.evaluation.scenario import ScenarioIndex, order_prices, to_valuation
from backend.app.services.pac_allocator.models import ExactAccountingEvaluation, ExactLimit, ExactOrderRoute, ExactPlannerScenario
from backend.app.services.pac_allocator.numeric import ExactDivisionByZeroError, ExactRatio


@dataclass(frozen=True, slots=True)
class LimitEntry:
    """One entry of the plan that can carry limits: an Asset, the cash of a Broker in a currency, or «all the cash»."""

    kind: Literal["asset", "cash", "other_cash"]
    asset_id: str | None = None
    broker_id: str | None = None
    currency: str | None = None

    @property
    def key(self) -> str:
        """``asset:<asset id>``, ``cash:<broker id>:<currency>`` or ``other_cash``: stable, and the order entries are listed in."""
        return self.kind if self.kind == "other_cash" else f"{self.kind}:{self.entity_id}"

    @property
    def entity_id(self) -> str:
        """The entry's id in an issue's path, beside its ``kind``."""
        if self.kind == "asset":
            return self.asset_id
        return f"{self.broker_id}:{self.currency}" if self.kind == "cash" else self.kind


@dataclass(frozen=True, slots=True)
class ResolvedBounds:
    """The minimum and the maximum of one entry as amounts in the valuation currency; ``None`` is no bound."""

    minimum: ExactRatio | None
    maximum: ExactRatio | None


@dataclass(frozen=True, slots=True)
class ResolvedLimits:
    """Every limit of a scenario as amounts, against one reference: what the replay and the SCIP rows apply."""

    reference: ExactRatio
    by_entry: dict[LimitEntry, ResolvedBounds]

    def assets(self) -> dict[str, ResolvedBounds]:
        return {entry.asset_id: bounds for entry, bounds in self.by_entry.items() if entry.kind == "asset"}

    def cash(self) -> dict[tuple[str, str], ResolvedBounds]:
        return {(entry.broker_id, entry.currency): bounds for entry, bounds in self.by_entry.items() if entry.kind == "cash"}

    def other_cash(self) -> ResolvedBounds:
        return self.by_entry.get(LimitEntry("other_cash"), ResolvedBounds(None, None))


def resolve_limit(limit: ExactLimit | None, reference: ExactRatio) -> ExactRatio | None:
    """A limit as an amount: an amount as it is, a share of ``reference``; ``None`` for no limit."""
    if limit is None:
        return None
    return limit.value if limit.kind == "amount" else limit.value * reference


def entries_with_limits(scenario: ExactPlannerScenario) -> list[tuple[LimitEntry, ExactLimit | None, ExactLimit | None]]:
    rows = [(LimitEntry("asset", asset_id=item.asset_id), item.minimum, item.maximum) for item in scenario.target_weights if item.minimum is not None or item.maximum is not None]
    rows += [(LimitEntry("cash", broker_id=item.broker_id, currency=item.currency), item.minimum, item.maximum) for item in scenario.cash_entries if item.minimum is not None or item.maximum is not None]
    if scenario.other_cash is not None and (scenario.other_cash.minimum is not None or scenario.other_cash.maximum is not None):
        rows.append((LimitEntry("other_cash"), scenario.other_cash.minimum, scenario.other_cash.maximum))
    return sorted(rows, key=lambda row: row[0].key)


def limited_entries(scenario: ExactPlannerScenario) -> tuple[LimitEntry, ...]:
    """Every entry that carries a minimum or a maximum, in key order: what a «no solution» names (M20)."""
    return tuple(entry for entry, _, _ in entries_with_limits(scenario))


def plan_reference(scenario: ExactPlannerScenario, accounting: ExactAccountingEvaluation) -> ExactRatio:
    """``R``, the plan's reference: ``fixed_reference`` in the PAC (the cash its routes can bring to a purchase), ``F`` in the
    Rebalancer. A share limit reads it (specifica §15 n. 17); so do the targets, the uninvested ``N`` and the scale of the
    distance (lot SLIP of project 67, SLIP-0 §6.2). The money lost ``C = F − W`` does not: trapped cash is in both terms."""
    return accounting.initial_wealth if scenario.product == "rebalancer" else accounting.fixed_reference


def uninvested_reference(scenario: ExactPlannerScenario, accounting: ExactAccountingEvaluation) -> ExactRatio:
    """What the Assets leave of the plan's reference: below zero, but for rounding, they were bought with money that is not
    the plan's. The PAC's ``shortfall``; in the Rebalancer, whose reference is all of ``F``, every cash can buy."""
    return plan_reference(scenario, accounting) - accounting.final_invested


def plan_costs(scenario: ExactPlannerScenario, accounting: ExactAccountingEvaluation) -> ExactRatio:
    """``C``, what the plan's own money lost: ``F − W`` in the Rebalancer, whose base is all of ``F``. In the PAC the cash
    outside the base pays its own losses (SLIP of project 67, the developer's decision (b) of 02/12/2026), so they are left
    out: ``F − W`` less ``trapped_loss``. The «costs» of the uninvested row, and what the distance never lets shorten it
    (``facts.rebalancer_score_of``)."""
    return accounting.wealth_loss if scenario.product == "rebalancer" else accounting.wealth_loss - accounting.trapped_loss


def zero_reference_share(value: ExactRatio, reference: ExactRatio) -> ExactRatio:
    """``value / reference``: the home's ``share_of``, with the planner's declared exception at a zero reference.

    A share needs a positive total (``financial_math.weights``). A weight field of the plan cannot be empty, though, and
    is read as ``weight × R = value`` (SLIP-0 §5.2.2; DEC-5, kept by the coordinator on 16/12/2026): at ``R = 0`` a zero
    value has the weight 0. Any other value has no weight there and fails, as a division by zero would. A reference below
    zero never gets here: the normalization refuses negative cash and a current portfolio at or below zero.
    """
    share = share_of(value, reference)
    if share is not None:
        return share
    if reference == ExactRatio(0) and value == ExactRatio(0):
        return ExactRatio(0)
    raise ExactDivisionByZeroError(f"no share of a reference at or below zero ({reference})")


def resolve_scenario_limits(scenario: ExactPlannerScenario, reference: ExactRatio) -> ResolvedLimits:
    """Every limit of ``scenario`` resolved to an amount against ``reference``."""
    return ResolvedLimits(
        reference=reference,
        by_entry={entry: ResolvedBounds(resolve_limit(minimum, reference), resolve_limit(maximum, reference)) for entry, minimum, maximum in entries_with_limits(scenario)},
    )


def order_value_per_quantum(index: ScenarioIndex, route: ExactOrderRoute) -> ExactRatio:
    """What one quantum of an order route moves its Asset's final value by, in the valuation currency, exactly: a purchase adds
    it, a sale takes it away.

    The replay values an order's ``mid_value`` as the economic quantity at the mid price (``economics._evaluate_orders``): a
    whole-quantity route moves ``step`` units per quantum, an amount route ``step`` of cash per quantum, which is
    ``step / execution price`` units. A limit that depends on one decision turns into an integer bound on it with this number.
    """
    capability = index.capabilities[(route.broker_id, route.capability_id)]
    prices = order_prices(index, route)
    quantity = capability.order_step if capability.kind == "whole_quantity" else capability.order_step / prices.execution_native
    return to_valuation(index, quantity * prices.mid_native, index.assets[route.asset_id].quote.price.currency)
