"""Building blocks of an exact-phase policy view: decision access, canonical tie breaks and the default view id."""

from __future__ import annotations

from collections.abc import Mapping

from backend.app.services.pac_allocator.evaluation.bounds import transfer_decision_id
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id
from backend.app.services.pac_allocator.evaluation.reachability import fx_decision_specs
from backend.app.services.pac_allocator.evaluation.scenario import ScenarioIndex
from backend.app.services.pac_allocator.models import (
    Checkpoint,
    DecisionAccess,
    DecisionFamily,
    EntityRef,
    ExactPlannerScenario,
    ExactPolicyPurpose,
    ExactUnit,
    PlannerPolicy,
    TieBreakRef,
    check_budget,
)
from backend.app.services.pac_allocator.numeric import (
    ExactRatio,
)

_EXACT_ZERO = ExactRatio(0)


def build_decision_accesses(
    *,
    policy: PlannerPolicy,
    rows: tuple[
        tuple[str, DecisionFamily, tuple[EntityRef, ...]],
        ...,
    ],
    upper_bounds: Mapping[str, int],
    checkpoint: Checkpoint | None,
) -> tuple[DecisionAccess, ...]:
    """Every decision open from zero to its bound; a sell only for ``invest_and_sell``, closed at zero otherwise."""
    decisions = []
    for decision_id, family, entity_refs in rows:
        check_budget(checkpoint)
        closed = family == "sell_quantum" and policy != "invest_and_sell"
        decisions.append(
            DecisionAccess(
                decision_id=decision_id,
                family=family,
                mode="disabled" if closed else "mutable",
                entity_refs=entity_refs,
                lower_quanta=0,
                upper_quanta=0 if closed else upper_bounds[decision_id],
                baseline_quanta=0,
                frozen_quanta=None,
            )
        )
    return tuple(sorted(decisions, key=lambda item: item.decision_id))


def _canonical_tie_decision_ids(
    *,
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    checkpoint: Checkpoint | None,
) -> tuple[str, ...]:
    rows: list[tuple[tuple[str, ...], str]] = []
    for route in scenario.funding_routes:
        check_budget(checkpoint)
        decision_id = exact_decision_id("funding_transfer", route.route_id)
        rows.append(
            (
                (
                    "",
                    route.broker_id,
                    route.currency,
                    "funding",
                    "",
                    route.route_id,
                    decision_id,
                ),
                decision_id,
            )
        )
    for spec in fx_decision_specs(scenario, index, checkpoint):
        check_budget(checkpoint)
        rows.append((spec.tie_break, spec.decision_id))
    for lane in scenario.transfer_lanes:
        check_budget(checkpoint)
        decision_id = transfer_decision_id(lane)
        rows.append((("", lane.source_broker_id, lane.currency, "transfer", lane.destination_broker_id, "", decision_id), decision_id))
    for route in scenario.order_routes:
        check_budget(checkpoint)
        quote_currency = index.assets[route.asset_id].quote.price.currency
        family: DecisionFamily = "buy_quantum" if route.side == "buy" else "sell_quantum"
        decision_id = exact_decision_id(family, route.route_id)
        rows.append(
            (
                (
                    route.asset_id,
                    route.broker_id,
                    quote_currency,
                    route.side,
                    "",
                    route.route_id,
                    decision_id,
                ),
                decision_id,
            )
        )
    return tuple(decision_id for _, decision_id in sorted(rows))


def canonical_tie_breaks(
    *,
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    checkpoint: Checkpoint | None,
) -> tuple[TieBreakRef, ...]:
    return (
        TieBreakRef(
            ref_id="tie:canonical-decision-vector",
            code="canonical_key",
            ordinal=1,
            unit=ExactUnit(kind="canonical_key"),
            decision_ids=_canonical_tie_decision_ids(
                scenario=scenario,
                index=index,
                checkpoint=checkpoint,
            ),
        ),
    )


def default_exact_view_id(*, scenario: ExactPlannerScenario, purpose: ExactPolicyPurpose) -> str:
    return f"exact:{scenario.snapshot.snapshot_id}:{scenario.snapshot.draft_revision}:{purpose}"
