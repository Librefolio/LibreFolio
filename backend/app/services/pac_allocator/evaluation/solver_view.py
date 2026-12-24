"""A plan's objectives «as the solver sees it» (row 6 of lot CR, project 67; specification §16.6–16.7).

The model keeps money continuous (both Tools, the PAC since SLIP of project 67): a purchase's cost, a sale's
proceeds, their fees and a conversion's credit are their exact amounts, each less the reserve the posting keeps back for its rounding (``posting_reserve``). The exact replay posts every amount rounded
against the plan, and its objectives are the ones the result publishes. The two differ by a few cents by construction.

The solver's cascade compares SCIP's numbers with exact ones: the pins of the stages, D4's «no worse before a tie-break» and
the bound check (``solver._exact_stage_values``). Those comparisons read this value: the replay's own postings, each taken
at its exact amount less its reserve instead of its posted amount, through the same score formula
(``facts.rebalancer_score_of``), in exact arithmetic. On the same plan it equals SCIP's value, so every rule of the cascade
stays exact. Nothing here is published.

"""

from __future__ import annotations

from collections import defaultdict

from backend.app.services.pac_allocator.evaluation.facts import rebalancer_score_of
from backend.app.services.pac_allocator.evaluation.limits import plan_reference
from backend.app.services.pac_allocator.evaluation.reachability import can_reach_target
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index, to_valuation
from backend.app.services.pac_allocator.evaluation.tax_lines import tax_lines
from backend.app.services.pac_allocator.models import ExactEvaluation, ExactObjectiveCode, ExactPlannerScenario, ExactPolicyView
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.posting_reserve import RESERVED_FAMILIES, posting_reserves, tax_postings_at_stake

_EXACT_ZERO = ExactRatio(0)


def solver_view_objectives(scenario: ExactPlannerScenario, view: ExactPolicyView, evaluation: ExactEvaluation) -> dict[ExactObjectiveCode, ExactRatio]:
    """Every objective of ``view`` on the evaluated plan, the Rebalancer's money ones as the solver sees them.

    A posting that happens (its exact amount positive) is a debit taken out at ``exact + reserve`` or a credit coming in at
    ``exact − reserve``, instead of its posted amount; its reserve is ``posting_reserves``'s, zero where it cannot round.
    A tax posting keeps its reserve as soon as a sale that can owe it happens (``tax_postings_at_stake``).
    The difference moves its cell's final cash, and with it the cash items' residuals, the uninvested ``N``, the final
    wealth ``W`` and, in the PAC, what the cash with no road lost; the Assets do not move.
    """
    by_ref = {item.ref_id: item.value for item in evaluation.objectives}
    values = {ref.code: by_ref[ref.ref_id] for ref in view.objectives}
    if evaluation.accounting is None:
        return values
    index = build_scenario_index(scenario)
    reserves = posting_reserves(scenario)
    moved: dict[tuple[str, str], ExactRatio] = defaultdict(lambda: _EXACT_ZERO)
    lines = tax_lines(scenario, index)
    at_stake = tax_postings_at_stake(lines, {order.route_id for order in evaluation.orders if order.side == "sell"})
    happened = {posting.posting_id for posting in evaluation.postings}
    # A tax an offset brought to zero posts nothing, and the model kept its reserve all the same.
    for posting_id, cell in at_stake.items():
        if posting_id not in happened:
            moved[cell] -= to_valuation(index, reserves[posting_id], cell[1])
    for posting in evaluation.postings:
        if posting.family not in RESERVED_FAMILIES or posting.exact_amount <= _EXACT_ZERO:
            continue
        reserve = reserves.get(posting.posting_id, _EXACT_ZERO)
        if posting.direction == "credit":
            seen = posting.exact_amount - reserve - posting.posted_amount
        else:
            seen = posting.posted_amount - posting.exact_amount - reserve
        moved[(posting.broker_id, posting.currency)] += to_valuation(index, seen, posting.currency)
    accounting = evaluation.accounting
    targeted = sum((moved[(row.broker_id, row.currency)] for row in evaluation.cash_targets), _EXACT_ZERO)
    wealth_loss = accounting.wealth_loss - sum(moved.values(), _EXACT_ZERO)
    costs = wealth_loss
    if scenario.product == "pac":
        no_road = sum((value for (broker_id, currency), value in moved.items() if not can_reach_target(scenario, index, broker_id=broker_id, currency=currency, checkpoint=None)), _EXACT_ZERO)
        costs -= max(_EXACT_ZERO, accounting.trapped_funding - accounting.no_road_value - no_road)
    seen = rebalancer_score_of(
        scenario.target_fidelity,
        tuple(item.residual for item in evaluation.assets),
        tuple(row.residual + moved[(row.broker_id, row.currency)] for row in evaluation.cash_targets),
        uninvested=accounting.uninvested - targeted,
        costs=costs,
        wealth_loss=wealth_loss,
        reference=plan_reference(scenario, accounting),
        other_target=_EXACT_ZERO if evaluation.other_cash is None else evaluation.other_cash.target_value,
    )
    return values | {code: value for code, value in seen.items() if code in values}
