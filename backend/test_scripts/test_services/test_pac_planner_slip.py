"""The PAC on the common engine (SLIP of project 67): the PAC is the planner's «Invest only» problem with three differences —
no holdings, money moves only on the routes the user declares (each with its cap and priority), and the reference is
``R = fixed_reference``, the cash those routes can bring to a purchase. In the Rebalancer ``R = F``.

The requests are REB's probes of SLIP-0 §3 (``REB-SLIP/slip0/probes/``), at the rate of the note (EUR/USD 1.1553627626) and
at «Balanced»:

* ``slip-stranded`` (``strandedB``): 300 $ caps on both lanes of the bank's dollars, so 600 $ of the 1 200 $ selected cannot
  leave. Targets, the uninvested row and ``D`` stand on ``R``; the money lost and the initial wealth on ``F``
  (SLIP-0 §5.2.1, the table «Quale base per ogni conto»).
* ``slip-cap`` (``capA``): a 500 € cap on the lane broker 2 → broker 1.
* ``slip-chain`` (``chainD``): the bank also has 1 000 €, with one lane only, to broker 2, which then sends on to broker 1.
* ``slip-priority`` (``prioE``): priority 2 on the contribution's route to broker 1. A tie-break under the score and the
  operation count (SLIP-0 §4.3), so it never changes the plan.

Every plan here runs the three seeded searches of the common engine (seeds 1, 2, 3, the prototype's), each with the Tool's
30 s limit; each closes in about a second.
"""

import copy
import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from pyscipopt import SCIP_PARAMSETTING

from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER
from backend.app.schemas.pac_allocator.results import PAC_PLAN_INPUT_ADAPTER, PAC_PLAN_OUTPUT_ADAPTER, REBALANCER_PLAN_INPUT_ADAPTER, REBALANCER_PLAN_OUTPUT_ADAPTER
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id
from backend.app.services.pac_allocator.models import FIDELITY_LEVEL_WEIGHTS, CandidateActionVector, CandidateDecision
from backend.app.services.pac_allocator.normalize import normalize_pac_plan, normalize_rebalancer_plan
from backend.app.services.pac_allocator.planner import plan_pac_allocation, plan_rebalancing
from backend.test_scripts.test_services import _reb_small_requests as reb

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "pac_allocator"
_SEEDS = (1, 2, 3)
_RUN_LIMIT_SECONDS = 30.0
_RATE = Fraction("1.1553627626")  # USD per EUR, as the probes of SLIP-0 §3


def _request(name: str) -> dict:
    return json.loads((_FIXTURES / f"pac_plan_request.{name}.2-0-0.json").read_text(encoding="utf-8"))


def _plan(payload: dict) -> dict:
    """Plan a PAC request with the three seeded searches and return the wire result, revalidated through the output union."""
    result = plan_pac_allocation(PAC_PLAN_INPUT_ADAPTER.validate_python(payload), solver_time_budget_seconds=_RUN_LIMIT_SECONDS, seeds=_SEEDS)
    wire = result.model_dump(mode="json")
    PAC_PLAN_OUTPUT_ADAPTER.validate_python(wire)
    return wire


def _num(node: dict) -> Fraction:
    """An exact number of the wire (``ExactNumber`` or ``ExactMoney``), as a Fraction: either branch of the union."""
    number = node["value"] if "currency" in node else node
    if number["kind"] == "finite_decimal":
        return Fraction(Decimal(number["value"]))
    return Fraction(int(number["numerator"]), int(number["denominator"]))


def _eur(node: dict) -> Fraction:
    assert node["currency"] == "EUR", node
    return _num(node)


def _trapped_loss(wire: dict) -> Fraction:
    """What the cash that reaches no buy lost in a PAC plan: the money lost by the whole plan less what the base paid, the
    uninvested row's «costs». The engine keeps the figure for itself; the result publishes the two it is the difference of.
    In the Rebalancer the difference is zero whatever that cash lost: its base is all of ``F``."""
    solution = wire["primary_solution"]
    return _eur(solution["score"]["wealth_loss"]) - _eur(solution["uninvested_row"]["costs"]["final_value"])


def _squared_distance(solution: dict) -> Fraction:
    """``D``, recounted from the rows: the squared gap of every Asset from its target, and the uninvested value, squared (the
    PAC has no cash with a target)."""
    gaps = sum(((_eur(row["final_value"]) - _eur(row["target_value"])) ** 2 for row in solution["asset_rows"]), Fraction(0))
    return gaps + _eur(solution["uninvested_row"]["final_value"]) ** 2


def _funding(wire: dict) -> dict[str, Fraction]:
    """The amount each declared route carries, by route id, in its own currency (a decimal of the wire)."""
    return {row["funding_route_id"]: Fraction(row["amount"]["amount"]) for row in wire["primary_solution"]["funding_actions"]}


def _orders(wire: dict) -> list[tuple[str, str]]:
    rows = []
    for row in wire["primary_solution"]["order_rows"]:
        instruction = row["instruction"]
        rows.append((row["route_id"], instruction.get("quantity") or instruction["amount"]["amount"]))
    return sorted(rows)


# The stranded probe, read off the request: what the routes can bring (R) and what was selected (F), in EUR.
_CONTRIBUTION = Fraction(500)
_BROKER_TWO_EUR = Fraction(2000)
_BANK_USD_SELECTED = Fraction(1200)
_BANK_USD_REACHABLE = Fraction(600)  # two lanes, 300 $ each
_STRANDED_R = _CONTRIBUTION + _BROKER_TWO_EUR + _BANK_USD_REACHABLE / _RATE
_STRANDED_F = _CONTRIBUTION + _BROKER_TWO_EUR + _BANK_USD_SELECTED / _RATE


@pytest.fixture(scope="module")
def stranded() -> dict:
    return _plan(_request("slip-stranded"))


def test_stranded_request_reads_as_the_probe(stranded):
    """The request's own figures: 600 $ cannot leave the bank, so ``F − R`` is 600 $ at the rate (519.32 €)."""
    accounting = stranded["primary_solution"]["accounting"]
    assert stranded["result_state"] == "ready_incumbent"
    assert _eur(accounting["fixed_reference"]) == _STRANDED_R
    assert _eur(accounting["trapped_funding"]) == _STRANDED_F - _STRANDED_R
    assert _eur(accounting["current_invested"]) == 0


def test_stranded_cash_keeps_weights_and_distance_on_the_reference(stranded):
    """SLIP-0 §6.2: targets ``T_a = w_a · R``, the uninvested row before the plan worth ``R``, ``D / R``. With ``F`` in place
    of ``R`` every one of these is off by the 519.32 € that cannot leave."""
    solution = stranded["primary_solution"]
    for row in solution["asset_rows"]:
        assert _eur(row["target_value"]) == _num(row["target_weight"]) * _STRANDED_R, row["asset_id"]
        assert _eur(row["before_value"]) == 0, row["asset_id"]
    assert _eur(solution["uninvested_row"]["before_value"]) == _STRANDED_R
    assert _eur(solution["score"]["distance_per_wealth"]) == _squared_distance(solution) / _STRANDED_R


def test_stranded_cash_keeps_the_money_lost_on_the_initial_wealth(stranded):
    """``C = F − W`` and the initial wealth stay on ``F``, even in the PAC: the trapped cash is in both ``F`` and ``W`` and
    cancels (SLIP-0 §6.2)."""
    solution = stranded["primary_solution"]
    accounts = solution["plan_accounts"]
    assert _eur(stranded["scenario_basis"]["initial_wealth"]) == _STRANDED_F
    assert _eur(accounts["initial_wealth"]) == _STRANDED_F
    assert _eur(solution["score"]["wealth_loss"]) == _STRANDED_F - _eur(accounts["final_wealth"])


def test_stranded_cash_is_not_uninvested(stranded):
    """SLIP-0 §5.2.1: the uninvested value is ``R`` less the invested value, in the row as in the accounting; the cash with no
    target after the plan is the accounting's free cash. The trapped cash is in neither."""
    solution = stranded["primary_solution"]
    accounting = solution["accounting"]
    invested = sum((_eur(row["final_value"]) for row in solution["asset_rows"]), Fraction(0))
    assert _eur(accounting["final_invested"]) == invested
    assert _eur(solution["uninvested_row"]["final_value"]) == _STRANDED_R - invested
    assert _eur(solution["uninvested_row"]["untargeted_cash"]["final_value"]) == _eur(accounting["free_cash"])


def test_stranded_cash_respects_both_dollar_caps(stranded):
    funding = _funding(stranded)
    assert funding["funding:broker:2/funding:8"] <= 300
    assert funding["funding:broker:1/funding:13"] <= 300


@pytest.mark.parametrize("name", ["slip-stranded", "slip-cost", "slip-chain"])
def test_the_score_is_recounted_from_the_rows(name):
    """The oracle of ``J`` (SLIP-0 §6.2): ``λ · (Σ residual² + N²) / R + (F − W)``, recounted from the published rows; the PAC
    has no cash with a target, so ``N`` is the uninvested value."""
    wire = _plan(_request(name))
    solution = wire["primary_solution"]
    reference = _eur(solution["accounting"]["fixed_reference"])
    accounts = solution["plan_accounts"]
    distance = _squared_distance(solution)
    lost = _eur(accounts["initial_wealth"]) - _eur(accounts["final_wealth"])
    weight = Fraction(str(FIDELITY_LEVEL_WEIGHTS["balanced"]))
    assert _eur(solution["score"]["distance_per_wealth"]) == distance / reference
    assert _eur(solution["score"]["plan_score"]) == weight * distance / reference + lost


@pytest.mark.parametrize("name", ["min", "slip-cost"])
def test_the_pac_result_has_the_common_form(name):
    """SLIP-0 §5.2: the Rebalancer's form with the PAC's product rules — a score and an uninvested row, no transfer and no
    tax part, nothing held before the plan, the PAC's own exposure rows (no cash row), and a ready empty portfolio."""
    wire = _plan(_request(name))
    assert wire["result_state"] in {"ready_no_op", "ready_incumbent"}
    assert _eur(wire["scenario_basis"]["current_invested"]) == 0
    assert wire["scenario_basis"]["target_fidelity"] == {"kind": "level", "level": "balanced"}
    solution = wire["primary_solution"]
    assert "score" in solution and "uninvested_row" in solution
    for section in ("transfers", "tax_basket_rows", "tax_scope_rows", "tax_reserves", "asset_type_tax_rows"):
        assert solution[section] == [], section
    assert all(_eur(row["before_value"]) == 0 for row in solution["asset_rows"])
    assert all("kind" not in row and "before_weight" not in row for row in solution["exposure_rows"])
    codes = [stage["objective_code"] for stage in solution["objectives"]["stages"]]
    assert not {"fixed_l2", "shortfall", "explicit_cost", "active_order_rows"} & set(codes), codes


def test_a_route_cap_is_respected():
    """SLIP-0 §3, «Tetto che stringe»: the 500 € cap on the lane broker 2 → broker 1 holds, and the plan is proven. Among plans
    of the same score the split between the routes is not fixed (REB, 02/12/2026): the cap is checked, not the split."""
    wire = _plan(_request("slip-cap"))
    assert wire["proof"]["kind"] == "optimal_proven"
    assert _funding(wire)["funding:broker:1/funding:12"] <= 500


def test_a_chain_of_three_brokers_is_a_plan():
    """SLIP-0 §3, «Catena»: the bank's euros reach broker 2 on their one lane, and broker 2 sends euros on to broker 1 — a
    Broker that receives and sends the same currency, which a rule of one signed balance per cell would forbid (§4.2).
    Broker 2 sends on most of its 2 000 € and buys with the bank's money. How much each route carries is not fixed among plans
    of the same score (Broker 2 sends 2 000 € or 1 965.63 €, and the bank makes up the difference): only the chain is."""
    wire = _plan(_request("slip-chain"))
    funding = _funding(wire)
    assert funding["funding:broker:2/funding:20"] > 0
    assert 0 < funding["funding:broker:1/funding:12"] <= 2000
    assert any(route_id == "route:39" for route_id, _ in _orders(wire))  # broker 2 buys, with the money it received


@pytest.mark.parametrize("rate", ["1.1553627626", "1.1230"])
def test_a_route_priority_is_only_a_tie_break(rate):
    """SLIP-0 §3, «Priorità che costa»: at 1.1230 today's PAC sends the contribution to broker 2 and pays 1.31 € more; on the
    common engine the priority decides only between plans equal on the score and the operation count, so the plan with
    and without it is the same."""
    with_priority = _request("slip-priority")
    with_priority["fx_rates"] = {"EUR/USD": rate}
    without = copy.deepcopy(with_priority)
    for route in without["funding_routes"]:
        route.pop("priority", None)
    first, second = _plan(with_priority), _plan(without)
    assert _orders(first) == _orders(second)
    assert _funding(first) == _funding(second)
    assert first["primary_solution"]["score"]["plan_score"] == second["primary_solution"]["score"]["plan_score"]


# R = 0 (SLIP-0 §5.2.2): nothing the routes can bring to a purchase. ``slip-trapped-only`` is the stranded probe with every
# selected cash trapped: broker 2's 2 000 € may go only to the bank, which buys nothing, and broker 2 buys nothing. Today's PAC
# (before SLIP) answered a proven no-op, and so does the common engine; a weight is read by ``weight × R = value``, so every
# value of an Asset and of the uninvested row is 0, every weight 0, D/R 0, and J = C.


def _assert_nothing_on_the_reference(wire: dict) -> None:
    solution = wire["primary_solution"]
    assert _eur(solution["accounting"]["fixed_reference"]) == 0
    for row in [*solution["asset_rows"], solution["uninvested_row"]]:
        for side in ("before", "final"):
            assert (_eur(row[f"{side}_value"]), _num(row[f"{side}_weight"])) == (0, 0), row
    score = solution["score"]
    assert _eur(score["distance_per_wealth"]) == 0
    assert _eur(score["plan_score"]) == _eur(score["wealth_loss"])


def test_all_cash_trapped_is_today_s_proven_no_op():
    wire = _plan(_request("slip-trapped-only"))
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_no_op", "optimal_proven")
    assert _eur(wire["primary_solution"]["accounting"]["trapped_funding"]) == 2000
    assert _eur(wire["scenario_basis"]["initial_wealth"]) == 2000
    _assert_nothing_on_the_reference(wire)


def test_a_maximum_on_the_trapped_cell_moves_its_cash_at_a_zero_reference():
    """R = 0 is not always «no operation»: a maximum of 1 000 € on broker 2's cash sends the excess to the bank on its one
    route, as today's PAC does (a proven plan, one deposit, nothing bought, nothing lost)."""
    payload = _request("slip-trapped-only")
    payload["target_weights"].append({"kind": "cash", "broker_id": "broker:2", "currency": "EUR", "weight": "0", "minimum": None, "maximum": {"kind": "amount", "amount": {"amount": "1000", "currency": "EUR"}}})
    wire = _plan(payload)
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert _funding(wire) == {"funding:manual-broker:6/funding:99": 1000}
    assert [(row["broker_id"], _eur(row["final_value"])) for row in wire["primary_solution"]["cash_rows"]] == [("broker:2", 1000)]
    _assert_nothing_on_the_reference(wire)


def test_nothing_selected_is_today_s_proven_no_op():
    """``min`` with no cash selected: R = F = 0. Today's PAC answered a proven no-op with no issue, and so does the common
    engine (before SLIP-0 §5.2.2 its report divided by R)."""
    payload = _request("min")
    for cash in payload["existing_cash"]:
        cash["selected"]["amount"] = "0"
    wire = _plan(payload)
    assert (wire["result_state"], wire["proof"]["kind"], wire["issues"]) == ("ready_no_op", "optimal_proven", [])
    assert _eur(wire["scenario_basis"]["initial_wealth"]) == 0
    _assert_nothing_on_the_reference(wire)


# ---------------------------------------------------------------------------
# A3 of SLIP: C3, «no back and forth» (SLIP-0 §4.5)
# ---------------------------------------------------------------------------
#
# ``slip-opposite`` is REB's probe ``oppositeF``: broker 1 holds 300 € and broker 2 2 000 €, and each may send its cash to
# the other (``funding:broker:2/funding:21``, broker 1 → broker 2, and ``funding:broker:1/funding:12``, broker 2 → broker
# 1). Two opposite lanes in one currency are never used together: taking the smaller amount off both ends the cells the
# same with one move less, so the rule loses no plan.

_LANE_TO_TWO = "funding:broker:2/funding:21"  # broker 1's EUR cash → broker 2
_LANE_TO_ONE = "funding:broker:1/funding:12"  # broker 2's EUR cash → broker 1


def _opposite_scenario(broker_two_cash: str | None = None):
    payload = _request("slip-opposite")
    if broker_two_cash is not None:
        for cash in payload["existing_cash"]:
            if cash["cash_id"] == "cash:broker:2:EUR":
                cash["available"]["amount"] = cash["selected"]["amount"] = broker_two_cash
    scenario = normalize_pac_plan(PAC_PLAN_INPUT_ADAPTER.validate_python(payload)).normalized
    assert scenario is not None
    return scenario


def _both_lanes_one_quantum(scenario, view) -> CandidateActionVector:
    """The do-nothing plan with one cent on each of the two opposite lanes."""
    lanes = {exact_decision_id("funding_transfer", route_id) for route_id in (_LANE_TO_TWO, _LANE_TO_ONE)}
    decisions = tuple(CandidateDecision(decision_id=access.decision_id, quanta=1 if access.decision_id in lanes else access.baseline_quanta) for access in view.decisions)
    assert {decision.decision_id for decision in decisions} >= lanes
    return CandidateActionVector(view_id=view.view_id, candidate_id="plan:both-lanes", decisions=decisions)


def test_the_replay_refuses_two_opposite_lanes_used_together():
    """The exact replay's twin of the model row: a plan that moves one cent each way is not a valid plan."""
    scenario = _opposite_scenario()
    view = build_exact_policy_view(scenario)
    evaluation = evaluate_exact_candidate(scenario, view, _both_lanes_one_quantum(scenario, view))
    assert "FUNDING_NO_OPPOSITE_LANES" in evaluation.conflict_codes, evaluation.conflict_codes
    assert not evaluation.feasible


@pytest.mark.parametrize(
    "broker_two_cash",
    [
        pytest.param(None, id="2000-eur"),
        pytest.param("20000", id="20000-eur"),
        # 2·10^10 cents on the lane broker 2 → broker 1: one cent of it is 5·10^-11 of the lane's upper bound, below SCIP's
        # integrality tolerance (1e-9). A rule written on the routes' switches (``amount <= upper * active``) let both lanes
        # through here, with presolve, propagation, heuristics and cuts off; the SOS1 constraint on the amounts does not.
        pytest.param("200000000", id="200-million-eur"),
    ],
)
def test_the_model_holds_no_plan_with_two_opposite_lanes(broker_two_cash):
    """Both lanes pinned at one cent each, every other decision free, presolve, propagation, heuristics and cuts off (so the
    answer is the rule's, not a deduction made around it): the model has no such plan."""
    scenario = _opposite_scenario(broker_two_cash)
    view = build_exact_policy_view(scenario)
    program = compile_policy_program(scenario, view)
    model = program.model
    model.setPresolve(SCIP_PARAMSETTING.OFF)
    model.setHeuristics(SCIP_PARAMSETTING.OFF)
    model.setSeparating(SCIP_PARAMSETTING.OFF)
    model.setIntParam("propagating/maxrounds", 0)
    model.setIntParam("propagating/maxroundsroot", 0)
    for route_id in (_LANE_TO_TWO, _LANE_TO_ONE):
        variable = program.variables.quanta[exact_decision_id("funding_transfer", route_id)]
        model.chgVarLb(variable, 1)
        model.chgVarUb(variable, 1)
    model.setObjective(0)
    model.optimize()
    assert model.getStatus() == "infeasible"


def test_the_rule_on_opposite_lanes_loses_no_plan():
    """``slip-opposite`` publishes the plan it published before the rule (recorded on bcfe51665): the same score to the
    last digit, the same deposits and orders, proven. The plan uses one lane only."""
    wire = _plan(_request("slip-opposite"))
    solution = wire["primary_solution"]
    assert wire["proof"]["kind"] == "optimal_proven"
    assert _eur(solution["score"]["plan_score"]) == Fraction(156294141905610479850333737, 25620260160437855422640000)
    assert _funding(wire) == {_LANE_TO_ONE: Fraction("1992.91"), "funding:broker:1/funding:13": 1200, "funding:broker:1/funding:14": 500}
    assert _orders(wire) == [("route:16", "5"), ("route:18", "3"), ("route:40", "29")]


@pytest.mark.parametrize("size", ["20000", "2000000"])
def test_opposite_lanes_on_large_cells_publish_a_proven_plan_on_one_lane(size):
    """Both brokers' cash raised to ``size`` €, through the product and its three searches: a proven plan, never both
    routes of the pair (the replay would refuse it, and the planner would fail)."""
    payload = _request("slip-opposite")
    for cash in payload["existing_cash"]:
        if cash["cash_id"] in ("cash:broker:1:EUR", "cash:broker:2:EUR"):
            cash["available"]["amount"] = cash["selected"]["amount"] = size
    wire = _plan(payload)
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert not {_LANE_TO_TWO, _LANE_TO_ONE} <= set(_funding(wire)), _funding(wire)


# Cash that reaches no buy (SLIP of project 67, the developer's decision (b) of 02/12/2026; REB's form of the same day,
# ``REB-forma-cassa-senza-strada-67-20261202.md``). The base of the targets keeps only the money with a road to a buy; the
# cash with no road is counted at its final value, and what it loses on the way (``trapped_loss``, the spread and rounding of
# its conversions) is a cost of the plan, never taken from the contribution. REB's drafts, as fixtures:
#
# * ``slip-noroad-max``: 2 000 € on broker 2, which buys nothing and has no route; a maximum of 1 000 € on those euros and a
#   minimum of 0 € on broker 2's dollars, so the plan converts the excess there. No spread: the loss is the rounding alone.
# * ``slip-noroad-min``: the same 2 000 €, a minimum of 40 € in dollars on broker 2, a route to a bank that buys nothing, a
#   spread of 0.5 %.
#
# A contribution reaches broker 1, the one that buys, on its own route. Before the repair a selected cash no decision touches
# stopped the model (a row with no variable), and the accounts took that cash's spread from the contribution.

_NOROAD_RATE = {"slip-noroad-max": _RATE, "slip-noroad-min": Fraction("1.1184947647")}
_SPREAD = "0.005"


def _noroad(name: str, *, contribution: str | None = None, spread: str | None = None, cash_entries: str = "all") -> dict:
    """A no-road draft, with a contribution routed to broker 1 (``contribution``), a spread, and its cash entries kept whole,
    reduced to the euros' maximum (``"maximum"``) or dropped (``"none"``)."""
    payload = _request(name)
    if spread is not None:
        payload["fx_spread_rate"] = spread
    if cash_entries != "all":
        keep = cash_entries == "maximum"
        payload["target_weights"] = [item for item in payload["target_weights"] if item.get("kind") != "cash" or (keep and item["currency"] == "EUR")]
    if contribution is not None:
        payload["contributions"] = [{"contribution_id": "contribution:4", "label": "PAC", "amount": {"amount": contribution, "currency": "EUR"}, "provenance_id": "manual:contribution:4"}]
        route = {"funding_route_id": "funding:broker:1/funding:14", "source": {"kind": "contribution", "contribution_id": "contribution:4"}, "broker_id": "broker:1", "currency": "EUR", "provenance_id": "manual:funding:14"}
        payload["funding_routes"] = [route, *payload["funding_routes"]]
    return payload


def _conversions(wire: dict) -> list[tuple[str, Fraction, Fraction]]:
    return [(row["broker_id"], Fraction(row["source_debit"]["amount"]), Fraction(row["destination_credit"]["amount"])) for row in wire["primary_solution"]["conversions"]]


def _noroad_loss(wire: dict, rate: Fraction) -> Fraction:
    """What broker 2's conversion lost, read off its own row: the euros it took less the dollars it gave, at the rate."""
    return sum((debit - credit / rate for broker_id, debit, credit in _conversions(wire) if broker_id == "broker:2"), Fraction(0))


def _assert_noroad_accounts(wire: dict, *, rebalancer: bool = False) -> None:
    """The accounts of a plan with cash that reaches no buy: in the PAC its loss lies between zero and that cash,
    the uninvested row's «costs» is the money the base lost, and what is left of the row is the free cash. In the Rebalancer,
    whose base is all of ``F``, «costs» is the whole money lost."""
    solution = wire["primary_solution"]
    accounting = solution["accounting"]
    costs = _eur(solution["uninvested_row"]["costs"]["final_value"])
    assert costs >= 0
    if rebalancer:
        assert costs == _eur(solution["score"]["wealth_loss"])
    else:
        assert 0 <= _trapped_loss(wire) <= _eur(accounting["trapped_funding"])
        assert _eur(solution["uninvested_row"]["untargeted_cash"]["final_value"]) == _eur(accounting["free_cash"])
        # The PAC's «Not invested» in two parts (the coordinator's form A, 02/12): the free cash and what the base lost.
        assert _eur(accounting["fixed_reference"]) - _eur(accounting["final_invested"]) == _eur(accounting["free_cash"]) + costs


# The nine drafts by hand of REB's note: (fixture, spread, contribution) → orders, broker 2's conversion debit, free cash. In
# all nine the base pays nothing: every euro lost is broker 2's conversion.
_NINE = [
    pytest.param("slip-noroad-max", None, None, [], Fraction(1000), Fraction(0), id="max-nothing-rounding"),
    pytest.param("slip-noroad-max", _SPREAD, None, [], Fraction(1000), Fraction(0), id="max-nothing-spread"),
    pytest.param("slip-noroad-max", _SPREAD, "3", [], Fraction(1000), Fraction(3), id="max-3-spread"),
    pytest.param("slip-noroad-max", _SPREAD, "55", [("route:40", "1")], Fraction(1000), Fraction("2.6"), id="max-55-spread"),
    pytest.param("slip-noroad-max", _SPREAD, "100", [("route:40", "1")], Fraction(1000), Fraction("47.6"), id="max-100-spread"),
    pytest.param("slip-noroad-max", None, "100", [("route:40", "1")], Fraction(1000), Fraction("47.6"), id="max-100-rounding"),
    pytest.param("slip-noroad-min", None, "100", [("route:40", "1")], Fraction("40.22"), Fraction("47.6"), id="min-100"),
    pytest.param("slip-noroad-min", None, "52.5", [("route:40", "1")], Fraction("40.22"), Fraction("0.1"), id="min-52.50"),
    pytest.param("slip-noroad-min", None, "30", [], Fraction("40.22"), Fraction(30), id="min-30"),
]


@pytest.mark.parametrize(("name", "spread", "contribution", "orders", "debit", "free"), _NINE)
def test_cash_with_no_road_pays_its_own_conversion(name, spread, contribution, orders, debit, free):
    """Each draft publishes the plan the engine already held (REB's table): proven, the same orders and conversion, and the
    contribution keeps its euros: free cash is the contribution less what it bought, the base loses nothing, and the loss
    of the cash with no road is exactly broker 2's conversion. «min-30» used to be refused before the calculation, the
    minimum of 40 € being above the base of 30 €: the cash with no road can convert into that cell."""
    wire = _plan(_noroad(name, contribution=contribution, spread=spread))
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert _orders(wire) == orders
    assert [(broker_id, source) for broker_id, source, _credit in _conversions(wire)] == [("broker:2", debit)]
    accounting = wire["primary_solution"]["accounting"]
    assert _eur(accounting["free_cash"]) == free
    assert _trapped_loss(wire) == _noroad_loss(wire, _NOROAD_RATE[name]) > 0
    assert _eur(wire["primary_solution"]["uninvested_row"]["costs"]["final_value"]) == 0
    _assert_noroad_accounts(wire)


def _cents(amount: Fraction) -> Fraction:
    """An exact amount rounded to the cent, half to even: the figure REB's form writes in euros."""
    return round(amount, 2)


@pytest.mark.parametrize(
    ("name", "contribution", "orders", "free", "costs"),
    [
        pytest.param("slip-noroad-max", "1000", [("route:16", "1"), ("route:18", "1"), ("route:40", "7")], "24.43", "4.79", id="max-1000"),
        pytest.param("slip-noroad-min", "1000", [("route:16", "1"), ("route:18", "1"), ("route:40", "7")], "4.36", "4.95", id="min-1000"),
        pytest.param("slip-noroad-max", "3000", [("route:16", "4"), ("route:18", "2"), ("route:40", "24")], "25.87", "10.32", id="max-3000"),
    ],
)
def test_a_large_contribution_buys_as_before_and_pays_only_its_own_costs(name, contribution, orders, free, costs):
    """With a contribution large enough to split among the Assets the plan does not change (the quantities of today, REB's
    table), and both pay: the base its own conversion on broker 1, the cash with no road its own on broker 2. The free cash
    and the base's «costs» are REB's figures in euros (the form of 02/12, «fatto quando» 2), to the cent."""
    wire = _plan(_noroad(name, contribution=contribution, spread=_SPREAD))
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert _orders(wire) == orders
    loss = _trapped_loss(wire)
    assert loss == _noroad_loss(wire, _NOROAD_RATE[name]) > 0
    assert _cents(_eur(wire["primary_solution"]["accounting"]["free_cash"])) == Fraction(free)
    assert _cents(_eur(wire["primary_solution"]["uninvested_row"]["costs"]["final_value"])) == Fraction(costs)
    _assert_noroad_accounts(wire)


_BANK = "manual-broker:6"
_BANK_ROUTE = "funding:manual-broker:6/funding:99"


def _minimum_at_bank(currency: str) -> dict:
    """``slip-noroad-min`` with a contribution of 100 € to broker 1 and its minimum of 40 € moved to the bank's cell in
    ``currency``: the bank buys nothing, so the cash with no road must travel its route there (REB's probe of 02/12,
    ``min40-at-bank-*``)."""
    payload = _noroad("slip-noroad-min", contribution="100", spread=_SPREAD)
    for item in payload["target_weights"]:
        if item.get("kind") == "cash":
            item["broker_id"], item["currency"] = _BANK, currency
    return payload


@pytest.mark.parametrize(
    ("currency", "conversions", "moved"),
    [
        pytest.param("USD", [(_BANK, Fraction("40.22"))], Fraction("40.22"), id="bank-dollars"),
        pytest.param("EUR", [], Fraction(40), id="bank-euros"),
    ],
)
def test_cash_with_no_road_travels_its_route_and_pays_only_its_own_conversion(currency, conversions, moved):
    """The minimum sits on the bank, which buys nothing: broker 2's cash travels its route to the bank and, for dollars,
    converts there. The cash with no road pays that conversion alone (its loss is the bank's conversion, the base's
    «costs» are zero); in euros it converts nothing and loses nothing. The contribution buys as before and keeps its 47.60 €
    (REB's form of 02/12, «fatto quando» 4)."""
    wire = _plan(_minimum_at_bank(currency))
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert _orders(wire) == [("route:40", "1")]
    assert _funding(wire) == {"funding:broker:1/funding:14": Fraction("52.4"), _BANK_ROUTE: moved}
    assert [(broker_id, debit) for broker_id, debit, _credit in _conversions(wire)] == conversions
    accounting = wire["primary_solution"]["accounting"]
    rate = _NOROAD_RATE["slip-noroad-min"]
    lost_at_bank = sum((debit - credit / rate for broker_id, debit, credit in _conversions(wire) if broker_id == _BANK), Fraction(0))
    assert _trapped_loss(wire) == lost_at_bank
    assert (lost_at_bank > 0) == (currency == "USD")
    assert _eur(accounting["free_cash"]) == Fraction("47.6")
    assert _eur(wire["primary_solution"]["uninvested_row"]["costs"]["final_value"]) == 0
    _assert_noroad_accounts(wire)


def _capped_route(contribution: str | None) -> dict:
    """``slip-noroad-min`` whose cash reaches the buying Broker on a route with a 500 € cap, in place of its route to the
    bank: a cell with a road for a part only, 500 € of its 2 000 € (REB's probe of 02/12, ``capped500-min40-*``). The route
    keeps the draft's own provenance."""
    payload = _request("slip-noroad-min")
    payload["funding_routes"] = [
        {
            "funding_route_id": "funding:broker:1/funding:77",
            "source": {"kind": "existing_cash", "cash_id": "cash:broker:2:EUR"},
            "broker_id": "broker:1",
            "currency": "EUR",
            "transfer_cap": {"amount": "500", "currency": "EUR"},
            "provenance_id": "manual:funding:12",
        }
    ]
    if contribution is not None:
        payload["contributions"] = [{"contribution_id": "contribution:4", "label": "PAC", "amount": {"amount": contribution, "currency": "EUR"}, "provenance_id": "manual:contribution:4"}]
        route = {"funding_route_id": "funding:broker:1/funding:14", "source": {"kind": "contribution", "contribution_id": "contribution:4"}, "broker_id": "broker:1", "currency": "EUR", "provenance_id": "manual:funding:14"}
        payload["funding_routes"] = [route, *payload["funding_routes"]]
    return payload


@pytest.mark.parametrize(
    ("contribution", "orders", "funding", "trapped_pays", "free", "costs"),
    [
        pytest.param(None, [("route:16", "1"), ("route:40", "4")], {"funding:broker:1/funding:77": Fraction("469.14")}, False, "30.67", "2.40", id="cap-only"),
        pytest.param(
            "100",
            [("route:16", "1"), ("route:40", "6")],
            {"funding:broker:1/funding:14": Fraction("73.94"), "funding:broker:1/funding:77": Fraction(500)},
            True,
            "26.07",
            "2.20",
            id="cap-and-100",
        ),
    ],
)
def test_a_capped_route_leaves_the_rest_of_the_cell_with_no_road_last_to_lose(contribution, orders, funding, trapped_pays, free, costs):
    """Broker 2's 2 000 € have a road for 500 € only, so 1 500 € are trapped. The rule of a mixed cell
    (``evaluation/economics.py``, ``trapped_loss = max(0, trapped − V)``): the part with no road is the last to lose. While
    the route has room (no contribution, 469.14 € of 500) broker 2's conversion for the minimum is paid by the base, and
    the cash with no road loses nothing; once the cap is full (a contribution of 100 €), the same conversion comes out of
    the trapped part, which pays it alone. Figures to the cent are REB's (form of 02/12, «fatto quando» 4)."""
    wire = _plan(_capped_route(contribution))
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert _orders(wire) == orders
    assert _funding(wire) == funding
    assert [(broker_id, debit) for broker_id, debit, _credit in _conversions(wire)] == [("broker:1", Fraction("259.54")), ("broker:2", Fraction("40.22"))]
    accounting = wire["primary_solution"]["accounting"]
    assert _eur(accounting["trapped_funding"]) == 1500
    loss = _trapped_loss(wire)
    assert loss == (_noroad_loss(wire, _NOROAD_RATE["slip-noroad-min"]) if trapped_pays else 0)
    assert _cents(_eur(accounting["free_cash"])) == Fraction(free)
    assert _cents(_eur(wire["primary_solution"]["uninvested_row"]["costs"]["final_value"])) == Fraction(costs)
    _assert_noroad_accounts(wire)


@pytest.mark.parametrize("contribution", [pytest.param("100", id="100"), pytest.param(None, id="nothing")])
def test_a_maximum_alone_on_cash_with_no_road_is_proven_unsatisfiable(contribution):
    """The euros' maximum without the dollars' minimum: no decision can move broker 2's cash (no route, and no conversion,
    which opens towards a cash cell only with a weight or a minimum), so its ledger row has no variable. It used to stop the
    model; it is decided as a constant now, and the maximum is a named outcome."""
    wire = _plan(_noroad("slip-noroad-max", contribution=contribution, spread=_SPREAD, cash_entries="maximum"))
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_infeasible", "infeasibility_proven")
    assert "allocation.bounds_unsatisfiable" in [issue["code"] for issue in wire["issues"]]


@pytest.mark.parametrize(("contribution", "state", "orders"), [pytest.param("100", "ready_incumbent", [("route:40", "1")], id="100"), pytest.param(None, "ready_no_op", [], id="nothing")])
def test_cash_with_no_road_and_no_limit_is_left_alone(contribution, state, orders):
    """No cash entry at all: broker 2's 2 000 € are selected and nothing touches them (the same row with no variable). The
    plan buys with the contribution, or does nothing, and that cash loses nothing."""
    wire = _plan(_noroad("slip-noroad-max", contribution=contribution, spread=_SPREAD, cash_entries="none"))
    assert (wire["result_state"], wire["proof"]["kind"]) == (state, "optimal_proven")
    assert _orders(wire) == orders
    assert _conversions(wire) == []
    assert _trapped_loss(wire) == 0
    _assert_noroad_accounts(wire)


def test_a_contribution_with_no_route_is_not_a_loss():
    """A contribution with no route stays undeposited and reaches no buy: it is trapped, and it is still all there at the end,
    so it counts in ``V`` and nothing is lost. Counted only as cells, it would read as 100 € lost."""
    payload = _noroad("slip-noroad-max", contribution="100", spread=_SPREAD, cash_entries="none")
    payload["funding_routes"] = [route for route in payload["funding_routes"] if route["source"]["kind"] != "contribution"]
    wire = _plan(payload)
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_no_op", "optimal_proven")
    accounting = wire["primary_solution"]["accounting"]
    assert _eur(accounting["trapped_funding"]) == 2100
    assert _trapped_loss(wire) == 0
    _assert_noroad_accounts(wire)


def _noroad_top_up(spread: str) -> dict:
    """The consultant's case Y (lot ZB-b) inside ``slip-noroad-max`` (SLIP-C/D of project 67): 19.99 € of cash on broker 1,
    the one that buys, with a maximum of 0 on its euros and on its dollars, so that cash can neither stay nor leave for a
    cell with no cap; two Assets in whole units at 9.995 €, no fee. One unit of each costs 19.99 € exact and posts 20.00 €:
    a top-up of 0.01 €. Broker 2's cash still converts its excess, with its own loss."""
    payload = _noroad("slip-noroad-max", spread=spread)
    first = next(asset for asset in payload["assets"] if asset["asset_id"] == "manual-asset:38")
    first["quote"]["amount"] = "9.995"
    second = copy.deepcopy(first)
    second["asset_id"] = "manual-asset:39"
    second["identity"] = {**first["identity"], "name": "Global Equity ETF"}
    payload["assets"].append(second)
    route = next(route for route in payload["order_routes"] if route["route_id"] == "route:40")
    payload["order_routes"].append({**route, "route_id": "route:41", "asset_id": "manual-asset:39"})
    for item in payload["target_weights"]:
        if item.get("kind") == "asset":
            item["weight"] = "0.5" if item["asset_id"] == "manual-asset:38" else "0"
    payload["target_weights"].append({"asset_id": "manual-asset:39", "weight": "0.5", "kind": "asset"})
    zero = {"kind": "amount", "amount": {"amount": "0", "currency": "EUR"}}
    payload["target_weights"] += [{"kind": "cash", "broker_id": "broker:1", "currency": currency, "weight": "0", "minimum": None, "maximum": zero} for currency in ("EUR", "USD")]
    cash = {"amount": "19.99", "currency": "EUR"}
    payload["existing_cash"].append({"cash_id": "cash:broker:1:EUR", "broker_id": "broker:1", "available": cash, "selected": dict(cash), "provenance_id": payload["existing_cash"][0]["provenance_id"]})
    return payload


@pytest.mark.parametrize("spread", [pytest.param(_SPREAD, id="spread"), pytest.param("0", id="no-spread")])
def test_a_top_up_and_the_loss_of_cash_with_no_road_in_one_plan(spread):
    """Both at once (the case left over from the lot «cassa senza strada»): the plan buys one unit of each Asset with the
    0.01 € top-up, as case Y, not proven for the rounding room; broker 2's conversion loses its own spread and rounding; and
    the accounts close to the cent. The free cash is −0.01 €, the cent the top-up brings, the base's «costs» are that
    cent, and «Not invested» is zero: the reference is all invested."""
    wire = _plan(_noroad_top_up(spread))
    assert (wire["result_state"], wire["proof"]["kind"], wire["proof"]["reason_code"]) == ("ready_incumbent", "not_proven", "allocation.limits_leave_no_rounding_room")
    assert _orders(wire) == [("route:40", "1"), ("route:41", "1")]
    solution = wire["primary_solution"]
    assert [(row["broker_id"], row["currency"], row["amount"]) for row in solution["rounding_top_ups"]] == [("broker:1", "EUR", "0.01")]
    assert [(broker_id, debit) for broker_id, debit, _credit in _conversions(wire)] == [("broker:2", Fraction(1000))]
    accounting = solution["accounting"]
    assert _trapped_loss(wire) == _noroad_loss(wire, _RATE) > 0
    assert _eur(accounting["free_cash"]) == Fraction("-0.01")
    assert _eur(solution["uninvested_row"]["costs"]["final_value"]) == Fraction("0.01")
    assert _eur(accounting["fixed_reference"]) == _eur(accounting["final_invested"])
    _assert_noroad_accounts(wire)


@pytest.mark.parametrize("spread", [pytest.param("0.005", id="spread"), pytest.param("0", id="no-spread")])
def test_a_rebalancer_with_nothing_to_buy_and_two_cash_targets_publishes(spread):
    """REB's ``r3_reb_cash_only``: one Broker, an Asset held with no buy route, 1 000 € of cash, targets of 25 % on the euros
    and 25 % on dollars. With no route the score's priority stage has no variable, and its pin used to stop the model; then
    all of the cash reaches no buy, and the accounts took its spread from the free cash (below zero, refused). Now it
    converts about half into dollars, proven, and the uninvested row's «costs» stays ``F − W``: in the Rebalancer the base is
    the whole of ``F``."""
    payload = reb.request("cash-only", holdings={"asset-a": "1000"}, cash="1000", weights={"asset-a": "0.5"})
    payload["order_routes"] = []
    payload["target_weights"] += [{"kind": "cash", "broker_id": reb.BROKER, "currency": currency, "weight": "0.25", "minimum": None, "maximum": None} for currency in ("EUR", "USD")]
    payload["fx_rates"] = {"EUR/USD": "1.10"}
    payload["fx_spread_rate"] = spread
    result = plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload), solver_time_budget_seconds=_RUN_LIMIT_SECONDS, seeds=_SEEDS)
    wire = result.model_dump(mode="json")
    REBALANCER_PLAN_OUTPUT_ADAPTER.validate_python(wire)
    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert [broker_id for broker_id, _debit, _credit in _conversions(wire)] == [reb.BROKER]
    _assert_noroad_accounts(wire, rebalancer=True)


@pytest.mark.parametrize("path", sorted(_FIXTURES.glob("*_plan_request.*.json")), ids=lambda path: path.name.split(".")[1] + ("-reb" if path.name.startswith("rebalancer") else ""))
def test_doing_nothing_loses_nothing_of_the_cash_with_no_road(path):
    """The loss of the cash that reaches no buy is zero on the do-nothing plan of every request fixture: ``V`` reads the same
    predicate that splits a source into reachable and trapped, so the trapped cash, untouched, is all still there."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if path.name.startswith("rebalancer"):
        normalized = normalize_rebalancer_plan(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(payload))
    else:
        payload.setdefault("target_fidelity", {"kind": "level", "level": "balanced"})
        normalized = normalize_pac_plan(PAC_PLAN_INPUT_ADAPTER.validate_python(payload))
    if normalized.normalized is None:
        pytest.skip(f"{path.name} is refused before the calculation")
    scenario = normalized.normalized
    view = build_exact_policy_view(scenario)
    decisions = tuple(CandidateDecision(decision_id=access.decision_id, quanta=access.baseline_quanta) for access in view.decisions)
    evaluation = evaluate_exact_candidate(scenario, view, CandidateActionVector(view_id=view.view_id, candidate_id="nothing", decisions=decisions))
    assert evaluation.accounting is not None
    assert evaluation.accounting.trapped_loss == 0
