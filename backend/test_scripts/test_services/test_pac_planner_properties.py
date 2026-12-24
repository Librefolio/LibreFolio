"""Properties of the Rebalancer's score, on every plan of a small scenario instead of on one example (specifica-REB, P1).

P1: between two plans that end with the same Assets and the same cash with a target, the one that loses less money has the
lower score. It is what makes money thrown away — a needless conversion, a fee — never pay: nothing in the distance hides it.
"""

from __future__ import annotations

from dataclasses import replace
from itertools import product

from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.facts import rebalancer_score
from backend.app.services.pac_allocator.evaluation.limits import plan_costs, plan_reference
from backend.app.services.pac_allocator.models import CandidateActionVector, CandidateDecision, ExactCashEntry, ExactEvaluation, ExactPlannerScenario, ExactTargetFidelity
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services._pac_exhaustive_oracle import estimate_oracle_domain_size

R = cases.R
A, USD_ASSET = "asset:a", "asset:usd"
EXCHANGE = f"fx:8:{cases.BROKER}:EUR:USD"


def _candidate(view, quanta: tuple[int, ...]) -> CandidateActionVector:
    return CandidateActionVector(view_id=view.view_id, candidate_id="candidate:properties", decisions=tuple(CandidateDecision(decision_id=access.decision_id, quanta=value) for access, value in zip(view.decisions, quanta, strict=True)))


def _score(scenario: ExactPlannerScenario, evaluation: ExactEvaluation) -> dict:
    return rebalancer_score(scenario.target_fidelity, evaluation.assets, evaluation.cash_targets, evaluation.accounting, costs=plan_costs(scenario, evaluation.accounting), reference=plan_reference(scenario, evaluation.accounting))


def test_p1_equal_final_entries_rank_by_money_lost() -> None:
    """Every plan of a scenario that sells A, buys it, exchanges euros for dollars and buys a dollar Asset, with a target on the
    dollars left. Money moves in tens, and the exchange loses a fifth before it rounds down: many plans end in the same
    place at a different cost. In each such group the order by score is the order by money lost, and so is every gap."""
    base = cases.scenario(
        "p1",
        holdings={A: R(300)},
        cash=R(100),
        weights={A: R(1, 2), USD_ASSET: R(1, 4)},
        prices={USD_ASSET: R(50)},
        usd_asset=USD_ASSET,
        amount_step=R(50),
        fixed_fee=R(10),
        sells=(A,),
        sell_caps={A: R(150)},
        caps={A: R(50)},
        cash_entries=(ExactCashEntry(broker_id=cases.BROKER, currency="USD", minimum=None, maximum=None, weight=R(1, 4)),),
    )
    scenario = replace(base, fx_spread_rate=R(1, 5), currency_specs=tuple(replace(item, minor_unit=R(10)) for item in base.currency_specs))
    view = build_exact_policy_view(scenario)
    assert estimate_oracle_domain_size(view) < 5_000

    groups: dict[tuple, list[ExactEvaluation]] = {}
    for quanta in product(*(range(access.lower_quanta, access.upper_quanta + 1) for access in view.decisions)):
        evaluation = evaluate_exact_candidate(scenario, view, _candidate(view, quanta))
        if evaluation.feasible:
            groups.setdefault((tuple(item.final_value for item in evaluation.assets), tuple(item.residual for item in evaluation.cash_targets)), []).append(evaluation)

    compared = 0
    for evaluations in groups.values():
        scores = [_score(scenario, evaluation) for evaluation in evaluations]
        for one, other in product(scores, repeat=2):
            if one["wealth_loss"] < other["wealth_loss"]:
                compared += 1
                assert one["plan_score"] < other["plan_score"]
    assert compared > 0, "PREMISE: some plans end in the same place at a different cost"
    assert any(order.side == "sell" for evaluations in groups.values() if len({_score(scenario, item)["wealth_loss"] for item in evaluations}) > 1 for evaluation in evaluations for order in evaluation.orders), "PREMISE: and some of them sell"


def test_p1_a_needless_conversion_keeps_distance_and_adds_its_loss() -> None:
    """T6 with a dollar Asset out of reach: buying the one unit, then turning idle euros into idle dollars, moves no item and
    hides nothing. The distance is the same, since what is lost stays inside the uninvested money, and the score rises by
    exactly the loss."""
    scenario = cases.t6(with_usd=True, sells=(A,), target_fidelity=ExactTargetFidelity(kind="weighted", distance_weight=R(4)))
    view = build_exact_policy_view(scenario)

    def replay(plan: dict[str, int]) -> ExactEvaluation:
        evaluation = evaluate_exact_candidate(scenario, view, _candidate(view, tuple(plan.get(access.decision_id, 0) for access in view.decisions)))
        assert evaluation.feasible, evaluation.conflict_codes
        return evaluation

    best = {cases.buy_decision(A): 1}
    plain, wasteful = (_score(scenario, replay(plan)) for plan in (best, best | {EXCHANGE: 100_000}))  # 1 000 EUR, 1 % lost
    assert wasteful["target_distance"] == plain["target_distance"]
    assert wasteful["wealth_loss"] - plain["wealth_loss"] == wasteful["plan_score"] - plain["plan_score"] == 10
